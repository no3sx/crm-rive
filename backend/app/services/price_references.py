"""Prix de référence : relevés de prix du marché, par modèle."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import PriceReference
from app.schemas.price_references import PriceReferenceIn
from app.services.errors import NotFoundError
from app.services.price_stats import ModelStats, Observation, model_key, stats_by_model


def add_reference(db: Session, user_id: int, data: PriceReferenceIn) -> PriceReference:
    reference = PriceReference(user_id=user_id, **data.model_dump())
    db.add(reference)
    db.commit()
    return reference


def list_references(
    db: Session, user_id: int, *, brand: str | None = None, model: str | None = None
) -> list[PriceReference]:
    """Relevés les plus récents d'abord ; filtre exact (sans casse) sur la marque et le modèle."""
    query = select(PriceReference).where(PriceReference.user_id == user_id)
    references = db.scalars(
        query.order_by(PriceReference.observed_at.desc(), PriceReference.id.desc())
    )
    wanted_brand = model_key(brand, "")[0] if brand else None
    wanted_model = model_key("", model)[1] if model else None
    return [
        reference
        for reference in references
        if (wanted_brand is None or model_key(reference.brand, "")[0] == wanted_brand)
        and (wanted_model is None or model_key("", reference.model)[1] == wanted_model)
    ]


def model_stats(db: Session, user_id: int) -> list[ModelStats]:
    return stats_by_model(
        Observation(
            brand=reference.brand,
            model=reference.model,
            price=reference.price,
            observed_at=reference.observed_at,
            is_sold_price=reference.is_sold_price,
        )
        for reference in list_references(db, user_id)
    )


def stats_for(db: Session, user_id: int, brand: str, model: str) -> ModelStats | None:
    key = model_key(brand, model)
    return next(
        (entry for entry in model_stats(db, user_id) if model_key(entry.brand, entry.model) == key),
        None,
    )


def delete_reference(db: Session, user_id: int, reference_id: int) -> None:
    reference = db.scalar(
        select(PriceReference).where(
            PriceReference.id == reference_id, PriceReference.user_id == user_id
        )
    )
    if reference is None:
        raise NotFoundError("Ce relevé n'existe pas.")
    db.delete(reference)
    db.commit()
