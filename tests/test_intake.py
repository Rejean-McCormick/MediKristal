from __future__ import annotations

import json
from pathlib import Path
from uuid import uuid4

from jsonschema import Draft202012Validator, FormatChecker

from medikristal.util import digest
from tests.conftest import signed_token

BASE = "/api/v2/intake"
ITEMS = BASE + "/episodes"


def bearer(tenant, principal, *permissions):
    return {"Authorization": "Bearer " + signed_token(tenant, principal, [f"episode:{p}" for p in permissions])}


def write(client, method, path, headers, *, revision=None, data=None, key=None):
    outgoing = {**headers, "Idempotency-Key": key or uuid4().hex}
    if revision is not None:
        outgoing["If-Match"] = f'"{revision}"'
    return client.request(method, path, headers=outgoing, json=data)


def test_intake_catalogue_and_workshop(client):
    assert "intake.js" in client.get("/episodes").text
    assert "/episodes.js" in client.get("/episodes?atelier=1").text
    catalog = client.get(BASE + "/catalog").json()
    assert len(catalog["families"]) == 20
    assert len(catalog["motifs"]) == 146
    assert sum(group["shortcut"] for group in catalog["families"]) == 8
    assert {item for group in catalog["families"] for item in group["motifs"]} == set(catalog["motifs"])
    assert f"{ITEMS}/{{identifier}}/casefile" in client.get(BASE + "/openapi.json").json()["paths"]


def test_structured_intake_replay_isolation_and_uncertainty(client, tenant_one, tenant_two):
    owner = bearer(tenant_one, "patient", "read", "collect")
    peer = bearer(tenant_one, "peer", "read", "collect")
    external = bearer(tenant_two, "patient", "read", "collect")
    body = {"motifs": ["abdpain", "abdpain", "cough"], "unspecified": True}
    first = write(client, "POST", ITEMS, owner, data=body, key="stable")
    assert first.status_code == 201, first.text
    assert first.headers["ETag"] == '"1"'
    intake = first.json()
    endpoint = f"{ITEMS}/{intake['id']}"
    assert [item["id"] for item in intake["motifs"]] == ["abdpain", "cough"]
    assert intake["unspecified"] and intake["protocol_status"] == "unavailable"
    assert write(client, "POST", ITEMS, owner, data=body, key="stable").json() == intake
    assert len(client.get(ITEMS, headers=owner).json()) == 1
    for stranger in (peer, external):
        assert client.get(endpoint, headers=stranger).status_code == 404
        assert client.get(ITEMS, headers=stranger).json() == []
    for invalid in ({"motifs": []}, {"motifs": ["invente"]}, {"motifs": ["fever"], "priority": "immediate"}):
        assert write(client, "POST", ITEMS, owner, data=invalid).status_code == 422
    corrected = write(client, "PUT", endpoint, owner, revision=1, data={"motifs": [], "unspecified": True})
    assert corrected.status_code == 200, corrected.text
    assert corrected.json()["motifs"] == [] and corrected.headers["ETag"] == '"2"'
    assert write(client, "PUT", endpoint, owner, revision=1, data=body).status_code == 412


def test_reviewer_acknowledges_revision_then_claims(client, tenant_one, tenant_two):
    author = bearer(tenant_one, "patient", "read", "collect", "intake-submit")
    reviewer = bearer(tenant_one, "team-1", "read", "intake-review")
    stranger = bearer(tenant_two, "team-1", "read", "intake-review")
    item = write(client, "POST", ITEMS, author, data={"motifs": ["fever"]}).json()
    endpoint = f"{ITEMS}/{item['id']}"
    assert client.get(endpoint, headers=reviewer).status_code == 404
    submitted = write(client, "POST", endpoint + "/submit", author, revision=1).json()
    assert submitted["status"] == "submitted" and submitted["received_at"] is None
    assert [i["id"] for i in client.get(ITEMS + "?queue=true", headers=reviewer).json()] == [item["id"]]
    assert client.get(endpoint, headers=stranger).status_code == 404
    assert write(client, "POST", endpoint + "/review/claim", reviewer, revision=2).status_code == 409
    received = write(client, "POST", endpoint + "/review/receive", reviewer, revision=2).json()
    assert received["status"] == "received" and received["received_at"]
    claimed = write(client, "POST", endpoint + "/review/claim", reviewer, revision=3).json()
    assert claimed["status"] == "claimed" and claimed["claimed_at"]
    correction = write(client, "PUT", endpoint, author, revision=4, data={"motifs": ["fever", "cough"]}).json()
    assert correction["status"] == "submitted" and correction["received_at"] is None
    assert write(client, "POST", endpoint + "/review/receive", reviewer, revision=4).status_code == 412


def test_private_casefile_schema_history_and_access(client, tenant_one, tenant_two):
    owner = bearer(tenant_one, "auteur", "collect", "read", "export")
    readonly = bearer(tenant_one, "auteur", "read")
    peer = bearer(tenant_one, "tiers", "read", "export")
    outsider = bearer(tenant_two, "auteur", "read", "export")
    first = write(client, "POST", ITEMS, owner, data={"motifs": ["itch", "cough"], "unspecified": True})
    assert first.status_code == 201, first.text
    endpoint = f"{ITEMS}/{first.json()['id']}"
    original = client.get(endpoint + "/casefile", headers=owner).json()
    assert write(client, "PUT", endpoint, owner, revision=1, data={"motifs": ["cough", "fever"]}).status_code == 200
    response = client.get(endpoint + "/casefile", headers=owner)
    assert response.status_code == 200 and response.headers["cache-control"] == "no-store"
    latest = response.json()
    contract = Path(__file__).resolve().parents[1] / "contracts" / "episode-de-soins.schema.json"
    validator = Draft202012Validator(json.loads(contract.read_text(encoding="utf-8")), format_checker=FormatChecker())
    validator.validate(latest)
    assert latest["episode"]["revision"] == 2
    assert [(o["id"], o["from_revision"]) for o in latest["observations"]] == [("cough", 1), ("fever", 2)]
    assert latest["timeline"][1]["motifs_removed"] == ["itch", None]
    assert latest["assessment"]["status"] == "not_assessed"
    assert latest["digest"] == digest({key: value for key, value in latest.items() if key != "digest"})
    assert client.get(endpoint + "/casefile?revision=1", headers=owner).json() == original
    assert client.get(endpoint + "/casefile?revision=3", headers=owner).status_code == 404
    assert client.get(endpoint + "/casefile", headers=readonly).status_code == 403
    for stranger in (peer, outsider):
        assert client.get(endpoint + "/casefile", headers=stranger).status_code == 404
