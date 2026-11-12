from fastapi import APIRouter

from app.core.deps import CurrentUser, DbSession
from app.schemas.simulate import SimulateIn, SimulateOut
from app.services.simulate import simulate

router = APIRouter(tags=["simulateur"])


@router.post("/simulate", response_model=SimulateOut)
def post_simulate(payload: SimulateIn, user: CurrentUser, db: DbSession) -> SimulateOut:
    """Calcul sans enregistrement : appelé à chaque saisie par le simulateur « en direct »."""
    return simulate(db, user.id, payload)
