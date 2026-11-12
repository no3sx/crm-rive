from datetime import date

from sqlalchemy.orm import Session

from app.models import User
from app.models.enums import ItemStatus
from app.services.dashboard import build_dashboard
from app.services.margin import Rates
from app.services.projection import StockPiece, project_stock
from app.tests.factories import make_item, make_sale

RATES = Rates(social_bp=930, income_tax_bp=0, training_bp=10)  # 9,4 %


def test_projection_at_listed_and_target_prices() -> None:
    pieces = [
        StockPiece(1_400_00, 200_00, listed_price=2_400_00, target_price=2_200_00),
        StockPiece(300_00, 0, listed_price=None, target_price=600_00),
        StockPiece(90_00, 0, listed_price=None, target_price=None),
    ]

    listed, target = project_stock(pieces, RATES)

    assert (listed.count, listed.missing, listed.revenue) == (1, 2, 2_400_00)
    assert listed.net == 2_400_00 - 225_60 - 1_600_00
    assert (target.count, target.missing, target.revenue) == (2, 1, 2_800_00)
    assert target.cost_price == 1_900_00
    assert target.net == (2_200_00 - 206_80 - 1_600_00) + (600_00 - 56_40 - 300_00)


def test_empty_stock() -> None:
    listed, target = project_stock([], RATES)
    assert (listed.count, listed.revenue, listed.net, target.missing) == (0, 0, 0, 0)


def test_dashboard_projects_unsold_items_only(db: Session, user: User) -> None:
    make_item(db, user.id, register_number=1, listed_price=2_400_00, target_price=2_000_00)
    sold = make_item(db, user.id, register_number=2, status=ItemStatus.VENDU, listed_price=9_999_00)
    make_sale(db, sold, sale_date=date(2026, 11, 10))
    make_item(db, user.id, register_number=3, purchase_price=100_00, target_price=300_00)
    db.commit()

    dashboard = build_dashboard(db, user.id, date(2026, 11, 12))

    assert (dashboard.projection_listed.count, dashboard.projection_listed.missing) == (1, 1)
    assert dashboard.projection_listed.revenue == 2_400_00
    assert dashboard.projection_listed.net == 2_400_00 - 225_60 - 1_400_00
    assert (dashboard.projection_target.count, dashboard.projection_target.revenue) == (2, 2_300_00)
