from collections import defaultdict
from datetime import datetime

from app.models.job import Job


PRIORITY_LEVELS = {
    "high": 0,
    "normal": 1,
    "low": 2
}

# Promote a waiting job one priority level every 10 minutes.
AGING_INTERVAL_MINUTES = 10


def effective_priority(job: Job, now: datetime) -> int:
    base_priority = PRIORITY_LEVELS.get(job.priority, 2)

    waiting_seconds = max(
        0,
        (now - job.submitted_at).total_seconds()
    )

    aging_steps = int(
        waiting_seconds // (AGING_INTERVAL_MINUTES * 60)
    )

    return max(0, base_priority - aging_steps)


def round_robin_jobs(
    jobs: list[Job],
    now: datetime,
    last_scheduled_team: str | None = None
) -> list[Job]:

    teams = defaultdict(list)

    for job in jobs:
        teams[job.team].append(job)

    team_names = sorted(teams)

    if not team_names:
        return []

    # Start after the last scheduled team.
    if last_scheduled_team in team_names:
        index = team_names.index(last_scheduled_team)
        team_names = team_names[index + 1:] + team_names[:index + 1]

    # Apply priority and FIFO ordering inside each team.
    for team in team_names:
        teams[team].sort(
            key=lambda job: (
                effective_priority(job, now),
                job.submitted_at
            )
        )

    result = []

    # Take one job from each team per round.
    while any(teams[team] for team in team_names):

        for team in team_names:
            if teams[team]:
                result.append(teams[team].pop(0))

    return result