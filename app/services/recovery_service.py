from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.job import Job
from app.models.node import Node
from app.services.simulation_service import get_simulation_time


def recover_state(db: Session):

    # Load all nodes that are still active.
    nodes = db.scalars(
        select(Node).where(
            Node.status.in_(["launching", "ready"])
        )
    ).all()

    # Reset GPU allocations.
    for node in nodes:
        node.used_gpus = 0

    # Rebuild allocations from running jobs.
    running_jobs = db.scalars(
        select(Job).where(Job.status == "running")
    ).all()

    for job in running_jobs:

        if not job.node_id:
            raise RuntimeError(
                f"Running job {job.id} has no assigned node"
            )

        node = next(
            (n for n in nodes if n.id == job.node_id),
            None
        )

        if node is None:
            raise RuntimeError(
                f"Node {job.node_id} for running job {job.id} "
                "is not active"
            )

        node.used_gpus += job.gpus

        if node.used_gpus > node.total_gpus:
            raise RuntimeError(
                f"GPU over-allocation detected on node {node.id}"
            )

        node.idle_since = None

    # Restore the simulated clock.
    simulated_time = get_simulation_time(db)

    db.commit()

    return {
        "recovered_nodes": len(nodes),
        "recovered_running_jobs": len(running_jobs),
        "simulated_time": simulated_time
    }