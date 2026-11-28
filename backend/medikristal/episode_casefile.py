"""Deterministic private projection of an episode revision, without a second record."""
from __future__ import annotations

from collections.abc import Sequence

from .db import EntityRevision
from .util import digest


def casefile(snapshots: Sequence[EntityRevision]) -> dict:
    current = snapshots[-1].data
    prior: dict = {}
    timeline = []
    active = {}
    for snapshot in snapshots:
        state = snapshot.data
        reported = {item["id"]: item for item in state["motifs"]}
        if state["unspecified"]:
            reported[None] = {"id": None, "label": "Motif non précisé"}
        added = [code for code in reported if code not in active]
        removed = [code for code in active if code not in reported]
        for code in added:
            item = reported[code]
            active[code] = {
                **item,
                "kind": "unspecified" if code is None else "reported_motif",
                "recorded_at": state["updated_at"],
                "from_revision": snapshot.revision,
                "source": "intake_report",
                "reporter_role": "intake_author",
                "catalog_version": item.get("catalog_version", state["catalog_version"]),
            }
        for code in removed:
            del active[code]
        timeline.append({
            "revision": snapshot.revision,
            "recorded_at": state["updated_at"],
            "motifs_added": added,
            "motifs_removed": removed,
            "handoff_changed": prior.get("status") != state["status"],
            "handoff_status": state["status"],
        })
        prior = state

    payload = {
        "format": "medikristal.episode-de-soins/1.0",
        "visibility": "restricted",
        "recipe": "dossier-medical",
        "primary_arketype": "ARK-19",
        "supporting_arketypes": ["ARK-11", "ARK-08"],
        "representation": "private_projection",
        "episode": {"id": current["id"], "revision": current["revision"], "catalog_version": current["catalog_version"]},
        "observations": list(active.values()),
        "timeline": timeline,
        "assessment": {
            "status": "not_assessed",
            "protocol_ref": None,
            "hypotheses": [],
            "results": [],
            "decision": None,
        },
        "handoff": {
            "status": current["status"],
            "submitted_at": current.get("submitted_at"),
            "received_at": current.get("received_at"),
            "claimed_at": current.get("claimed_at"),
        },
    }
    return {**payload, "digest": digest(payload)}
