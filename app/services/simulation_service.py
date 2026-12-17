from datetime import datetime

from sqlalchemy.orm import Session

from app.models.simulation_state import SimulationState


def get_simulation_state(db: Session):
    return db.get(SimulationState, 1)


def get_simulation_time(db: Session) -> datetime | None:
    state = get_simulation_state(db)

    if state is None:
        return None

    return state.current_time


def set_simulation_time(db: Session, now: datetime):

    state = get_simulation_state(db)

    if state is None:
        state = SimulationState(
            id=1,
            current_time=now,
            last_scheduled_team=None
        )

        db.add(state)

    else:
        state.current_time = now

    db.flush()