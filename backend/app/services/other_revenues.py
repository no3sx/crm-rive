"""Revenus hors revente (prestations de services) : nécessaires au suivi des seuils."""

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import OtherRevenue
from app.schemas.other_revenues import OtherRevenueIn
from app.services.errors import NotFoundError


def add_other_revenue(db: Session, user_id: int, data: OtherRevenueIn) -> OtherRevenue:
    revenue = OtherRevenue(user_id=user_id, **data.model_dump())
    db.add(revenue)
    db.commit()
    return revenue


def list_other_revenues(
    db: Session, user_id: int, *, date_from: date | None = None, date_to: date | None = None
) -> list[OtherRevenue]:
    """Les plus récents d'abord. Les bornes de dates sont incluses."""
    query = select(OtherRevenue).where(OtherRevenue.user_id == user_id)
    if date_from is not None:
        query = query.where(OtherRevenue.date >= date_from)
    if date_to is not None:
        query = query.where(OtherRevenue.date <= date_to)
    return list(db.scalars(query.order_by(OtherRevenue.date.desc(), OtherRevenue.id.desc())))


def delete_other_revenue(db: Session, user_id: int, revenue_id: int) -> None:
    revenue = db.scalar(
        select(OtherRevenue).where(OtherRevenue.id == revenue_id, OtherRevenue.user_id == user_id)
    )
    if revenue is None:
        raise NotFoundError("Ce revenu n'existe pas.")
    db.delete(revenue)
    db.commit()
