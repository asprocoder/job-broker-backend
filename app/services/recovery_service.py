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

    by_id = {node.id: node for node in nodes}
    # Reset GPU allocations.
    for node in nodes:
        node.used_gpus = 0

    # Rebuild allocations from running jobs.
    running_jobs = db.scalars(
        select(Job).where(Job.status == "running")
    ).all()

    for job in running_jobs:
        node = by_id.get(job.node_id)
        if node is None:
            raise RuntimeError(f"Running job {job.id} references a non-active node")
        if node.team != job.team:
            raise RuntimeError(f"Team isolation violation for job {job.id}")
        node.used_gpus += job.gpus
        if node.used_gpus > node.total_gpus:
            raise RuntimeError(f"GPU over-allocation on node {node.id}")
        node.idle_since = None
    # Restore the simulated clock.
    simulated_time = get_simulation_time(db)

    db.commit()

    return {
        "recovered_nodes": len(nodes),
        "recovered_running_jobs": len(running_jobs),
        "simulated_time": simulated_time
    }