from fastapi import APIRouter

from app.api.schemas import FormationOut
from app.core.lineup import FORMATIONS


router = APIRouter(prefix="/formations", tags=["formations"])


@router.get("", response_model=list[FormationOut])
def list_formations():
    return [
        FormationOut(name=name, requirements={"GK": 1, **requirements})
        for name, requirements in FORMATIONS.items()
    ]
