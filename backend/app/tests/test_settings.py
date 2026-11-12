from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Settings, User
from app.models.enums import UrssafFrequency
from app.services.accounts import sync_admin_user
from app.services.settings import ensure_settings, get_settings
from app.tests.conftest import TEST_EMAIL, TEST_PASSWORD


def test_new_account_gets_default_settings(db: Session, user: User) -> None:
    settings = get_settings(db, user.id)

    assert settings is not None
    assert settings.rate_social_goods_bp == 1230
    assert settings.rate_income_tax_goods_bp == 100
    assert settings.rate_training_goods_bp == 10
    assert settings.rate_social_bnc_bp == 2560
    assert settings.rate_income_tax_bnc_bp == 220
    assert settings.vat_threshold_goods == 8_500_000
    assert settings.vat_threshold_goods_upper == 9_350_000
    assert settings.vat_threshold_services == 3_750_000
    assert settings.vat_threshold_services_upper == 4_125_000
    assert settings.micro_ceiling_goods == 20_310_000
    assert settings.micro_ceiling_services == 8_360_000
    assert settings.stock_alert_days == [45, 75, 90]
    assert settings.threshold_alert_percents == [70, 90, 100]
    assert settings.dac7_amount_threshold == 200_000
    assert settings.dac7_sales_count_threshold == 30
    assert settings.min_net_target == 30_000
    assert settings.urssaf_frequency is UrssafFrequency.MENSUELLE


def test_default_acre_settings(db: Session, user: User) -> None:
    settings = ensure_settings(db, user.id)

    assert settings.acre_end_date == date(2027, 9, 30)
    assert settings.acre_rate_social_goods_bp == 930
    assert settings.acre_rate_social_bnc_bp == 1920
    assert settings.activity_start_date == date(2026, 10, 1)


def test_income_tax_withholding_is_disabled_by_default(db: Session, user: User) -> None:
    assert ensure_settings(db, user.id).income_tax_withholding_enabled is False


def test_default_rates_match_the_worked_examples(db: Session, user: User) -> None:
    """Cas de référence : 13,4 % sans ACRE, 10,4 % avec (versement libératoire)."""
    settings = ensure_settings(db, user.id)
    tax_and_training = settings.rate_income_tax_goods_bp + settings.rate_training_goods_bp

    assert settings.rate_social_goods_bp + tax_and_training == 1340
    assert settings.acre_rate_social_goods_bp + tax_and_training == 1040


def test_existing_settings_are_never_overwritten(db: Session, user: User) -> None:
    settings = ensure_settings(db, user.id)
    settings.rate_social_goods_bp = 1280
    settings.stock_alert_days = [30, 60]
    db.commit()

    sync_admin_user(db, TEST_EMAIL, TEST_PASSWORD)
    db.expire_all()

    settings = ensure_settings(db, user.id)
    assert settings.rate_social_goods_bp == 1280
    assert settings.stock_alert_days == [30, 60]
    assert db.scalar(select(func.count()).select_from(Settings)) == 1
