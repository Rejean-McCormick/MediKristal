"""Local task double. No real partner operation is reachable from this module."""
from __future__ import annotations

from sqlalchemy import select

from .db import Entity, OutboxEvent
from .store import update_row
from .util import now_iso


REQUESTED = "medikristal.episode.task.requested.v1"


def acknowledge_simulated_task(db, event: OutboxEvent) -> None:
    """Consume an authorized intent under the episode lock; safe to replay."""
    episode = db.scalar(select(Entity).where(
        Entity.tenant_id == event.tenant_id, Entity.kind == "EpisodeIntake",
        Entity.id == event.aggregate_id,
    ).with_for_update())
    if episode is None or not episode.data.get("unified_simulation"):
        return
    order = episode.data.get("order")
    if not order or order["id"] != event.payload.get("order_id") or order.get("task_status") != "queued":
        return
    lab = db.scalar(select(Entity).where(
        Entity.tenant_id == event.tenant_id, Entity.kind == "EpisodeLab",
        Entity.parent_id == episode.id, Entity.id == order["id"],
    ).with_for_update())
    if lab is None or lab.status != "waiting":
        return
    receipt = {"provider": "simulation", "task_ref": f"simulated:{lab.id}",
               "status": "accepted", "recorded_at": now_iso(), "correlation_id": event.correlation_id}
    update_row(lab, task_status="accepted", task_receipt=receipt)
    update_row(episode, order={**order, "task_status": "accepted", "task_receipt": receipt})
