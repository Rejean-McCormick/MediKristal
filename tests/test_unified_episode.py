import json
from pathlib import Path
from uuid import uuid4

import pytest

from jsonschema import Draft202012Validator, FormatChecker

from medikristal.db import Entity, OutboxEvent, SessionLocal
from medikristal.episode_tasks import REQUESTED
from medikristal import worker
from medikristal.worker import drain_once
from sqlalchemy import select

from tests.conftest import signed_token

ROOT = "/api/v2"
INTAKE = ROOT + "/intake/episodes"


def write(client, path, auth, revision=None, body=None, key=None):
    headers = {**auth, "Idempotency-Key": key or uuid4().hex}
    if revision is not None:
        headers["If-Match"] = f'"{revision}"'
    return client.post(path, headers=headers, json=body)


def accepted(response, expected=200):
    assert response.status_code == expected, response.text
    return response.json()


def create_simulation(client, auth):
    draft = accepted(write(client, INTAKE, auth, body={"motifs": ["abdpain", "abdpain", "cough"]}), 201)
    intake = f"{INTAKE}/{draft['id']}"
    workflow = f"{ROOT}/episodes/{draft['id']}"
    assert [item["id"] for item in draft["motifs"]] == ["abdpain", "cough"]
    assert client.get(workflow, headers=auth).status_code == 404
    started = accepted(write(client, intake + "/simulate", auth, draft["revision"]))
    assert started["id"] == draft["id"]
    return intake, workflow, draft


def get_state(client, auth, uri):
    return accepted(client.get(uri, headers=auth))


def test_unified_episode_two_results_decision_and_correction(client, all_headers, monkeypatch):
    auth = all_headers
    intake, workflow, draft = create_simulation(client, auth)
    state = get_state(client, auth, workflow)
    for code, value in (("alarm", "absent"), ("discomfort", "present"), ("itch", "absent")):
        assert state["assessment"]["observation"] == code
        state = accepted(write(client, workflow + "/observations", auth, state["revision"], {"values": {code: value}}))
    assert state["assessment"]["phase"] == "investigate"
    paths = []
    for test in ("screen", "confirm"):
        assert test in {choice["test"] for choice in state["choices"] if choice["available"]}
        rev = state["revision"]
        key = uuid4().hex
        state = accepted(write(client, workflow + "/orders", auth, rev, {"test": test}, key))
        assert state["order"]["task_status"] == "queued"
        assert accepted(write(client, workflow + "/orders", auth, rev, {"test": test}, key)) == state
        order = workflow + "/orders/" + state["order"]["id"]
        paths.append(order)
        assert write(client, order + "/result", auth, state["revision"], {"value": "positive", "version": 1}).status_code == 409
        if test == "screen":
            original = worker._handle_local_event

            def interrupted(session, event):
                original(session, event)
                if event.event_type == REQUESTED:
                    raise RuntimeError("Interrupted transaction")

            with monkeypatch.context() as interrupted_worker:
                interrupted_worker.setattr(worker, "_handle_local_event", interrupted)
                with pytest.raises(RuntimeError, match="Interrupted transaction"):
                    drain_once()
            assert get_state(client, auth, workflow)["order"]["task_status"] == "queued"
        drain_once()
        state = get_state(client, auth, workflow)
        assert state["order"]["task_status"] == "accepted"
        task_revision = state["revision"]
        drain_once()
        assert get_state(client, auth, workflow)["revision"] == task_revision
        state = accepted(write(client, order + "/task-completed", auth, state["revision"]))
        assert state["order"]["task_status"] == "completed"
        assert test not in state["results"]
        state = accepted(write(client, order + "/result", auth, state["revision"], {"value": "positive", "version": 1}))
    assert state["assessment"]["review_kind"] == "confirmed"
    state = accepted(write(client, workflow + "/decision", auth, state["revision"], {"disposition": "accept"}))
    assert state["status"] == "closed"
    correction = {"value": "negative", "version": 2}
    state = accepted(write(client, paths[-1] + "/result", auth, state["revision"], correction))
    assert state["status"] == "open" and state["decision_needs_review"]
    assert state["assessment"]["review_kind"] == "excluded"
    assert accepted(write(client, paths[-1] + "/result", auth, state["revision"], correction))["revision"] == state["revision"]
    projection = get_state(client, auth, intake + "/casefile")
    schema = Path(__file__).resolve().parents[1] / "contracts" / "episode-de-soins-v2.schema.json"
    Draft202012Validator(json.loads(schema.read_text(encoding="utf-8")), format_checker=FormatChecker()).validate(projection)
    assert projection["episode"]["id"] == draft["id"]
    assert projection["workflow"]["review_required"]
    assert projection["workflow"]["answers"]["alarm"] == "absent"
    assert get_state(client, auth, intake + "/casefile?revision=1")["workflow"]["status"] == "not_assessed"
    with SessionLocal() as session:
        row = session.get(Entity, draft["id"])
        assert row.kind == "EpisodeIntake"
        intents = session.scalars(select(OutboxEvent).where(
            OutboxEvent.aggregate_id == row.id, OutboxEvent.event_type == REQUESTED)).all()
        assert len(intents) == 2 and all(event.delivered for event in intents)
        assert all(set(event.payload) == {"order_id"} for event in intents)


def role(tenant, person, *permissions):
    return {"Authorization": "Bearer " + signed_token(tenant, person, [f"episode:{p}" for p in permissions])}


def test_real_intake_has_no_simulation_and_review_scope(client, tenant_one, tenant_two):
    patient = role(tenant_one, "auteur", "collect", "read", "intake-submit")
    reviewer = role(tenant_one, "reviseur", "read", "intake-review")
    outsider = role(tenant_two, "reviseur", "read", "export", "intake-review")
    draft = accepted(write(client, INTAKE, patient, body={"motifs": [], "unspecified": True}), 201)
    url = f"{INTAKE}/{draft['id']}"
    assert not draft["can_simulate"]
    assert write(client, url + "/simulate", patient, draft["revision"]).status_code == 409
    assert client.get(url, headers=reviewer).status_code == 404
    submitted = accepted(write(client, url + "/submit", patient, draft["revision"]))
    received = accepted(write(client, url + "/review/receive", reviewer, submitted["revision"]))
    assert received["status"] == "received"
    assert client.get(url + "/casefile", headers=reviewer).status_code == 403
    assert client.get(url + "/casefile", headers=outsider).status_code == 404
    owner_export = role(tenant_one, "auteur", "read", "export")
    assert get_state(client, owner_export, url + "/casefile")["format"].endswith("/1.0")


def test_uncertain_response_stops_questions_without_order(client, all_headers):
    _, url, _ = create_simulation(client, all_headers)
    state = get_state(client, all_headers, url)
    response = {"values": {"alarm": "unknown"}}
    updated = accepted(write(client, url + "/observations", all_headers, state["revision"], response))
    assert updated["assessment"]["review_kind"] == "unresolved"
    assert updated["choices"] == []
