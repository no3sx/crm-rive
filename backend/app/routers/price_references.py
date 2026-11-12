from fastapi import APIRouter, status

from app.core.deps import CurrentUser, DbSession
from app.schemas.price_references import ModelStatsOut, PriceReferenceIn, PriceReferenceOut
from app.services import price_references

router = APIRouter(prefix="/price-references", tags=["prix de référence"])


@router.get("", response_model=list[PriceReferenceOut])
def list_references(
    user: CurrentUser, db: DbSession, brand: str | None = None, model: str | None = None
) -> list[PriceReferenceOut]:
    found = price_references.list_references(db, user.id, brand=brand, model=model)
    return [PriceReferenceOut.model_validate(reference) for reference in found]


@router.get("/stats", response_model=list[ModelStatsOut])
def model_stats(user: CurrentUser, db: DbSession) -> list[ModelStatsOut]:
    return [
        ModelStatsOut.model_validate(entry) for entry in price_references.model_stats(db, user.id)
    ]


@router.post("", response_model=PriceReferenceOut, status_code=status.HTTP_201_CREATED)
def add_reference(payload: PriceReferenceIn, user: CurrentUser, db: DbSession) -> PriceReferenceOut:
    return PriceReferenceOut.model_validate(price_references.add_reference(db, user.id, payload))


@router.delete("/{reference_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_reference(reference_id: int, user: CurrentUser, db: DbSession) -> None:
    price_references.delete_reference(db, user.id, reference_id)
