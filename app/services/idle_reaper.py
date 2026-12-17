import os
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.node import Node
from app.providers.fake_provider import provider
from app.services.cost_tracker import finish_node_billing


IDLE_TIMEOUT_MINUTES = int(
    os.getenv("IDLE_TIMEOUT_MINUTES", "10")
)


def reap_idle_nodes(
    db: Session,
    now: datetime
) -> int:

    idle_nodes = db.scalars(
        select(Node).where(
            Node.status == "ready",
            Node.used_gpus == 0
        )
    ).all()

    terminated_count = 0

    for node in idle_nodes:

        # Start tracking idle time if not already set.
        if node.idle_since is None:
            node.idle_since = now
            continue

        idle_duration = now - node.idle_since

        if idle_duration >= timedelta(
            minutes=IDLE_TIMEOUT_MINUTES
        ):
            provider.terminate_node(node.id)
            finish_node_billing(
                db,
                node,
                now
            )

            node.status = "terminated"
            node.terminated_at = now

            terminated_count += 1

    db.flush()

    return terminated_count