"""Réglages fiscaux de l'utilisateur et leurs valeurs par défaut.

C'est le seul endroit du code où figurent des taux et des seuils : ils servent uniquement à
créer la ligne `settings` d'un nouvel utilisateur. Tous les calculs lisent ensuite la base.
"""

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.enums import UrssafFrequency
from app.models.settings import Settings

# Barèmes 2026 du régime micro. Taux en points de base (1 pb = 0,01 %), montants en centimes.
DEFAULT_SETTINGS: dict[str, object] = {
    # Entreprise : à renseigner par l'utilisateur
    "business_name": None,
    "business_siret": None,
    # Vente de marchandises
    "rate_social_goods_bp": 1230,  # 12,3 %
    "rate_income_tax_goods_bp": 100,  # 1 % (versement libératoire)
    "rate_training_goods_bp": 10,  # 0,1 %
    # Prestations BNC (hors CIPAV)
    "rate_social_bnc_bp": 2560,  # 25,6 %
    "rate_income_tax_bnc_bp": 220,  # 2,2 %
    "income_tax_withholding_enabled": False,
    # ACRE : entreprise créée après le 01/07/2026, donc 75 % du taux normal
    "acre_end_date": date(2027, 9, 30),
    "acre_rate_social_goods_bp": 930,  # 9,3 %
    "acre_rate_social_bnc_bp": 1920,  # 19,2 %
    # Franchise de TVA : seuil, puis seuil majoré
    "vat_threshold_goods": 85_000_00,
    "vat_threshold_goods_upper": 93_500_00,
    "vat_threshold_services": 37_500_00,
    "vat_threshold_services_upper": 41_250_00,
    # Plafonds de chiffre d'affaires du régime micro
    "micro_ceiling_goods": 203_100_00,
    "micro_ceiling_services": 83_600_00,
    "activity_start_date": date(2026, 10, 1),
    # Alertes
    "threshold_alert_percents": [70, 90, 100],
    "dac7_amount_threshold": 2_000_00,
    "dac7_sales_count_threshold": 30,
    "stock_alert_days": [45, 75, 90],
    "min_net_target": 300_00,
    "urssaf_frequency": UrssafFrequency.MENSUELLE,
}


def get_settings(db: Session, user_id: int) -> Settings | None:
    return db.scalar(select(Settings).where(Settings.user_id == user_id))


def ensure_settings(db: Session, user_id: int) -> Settings:
    """Renvoie les réglages de l'utilisateur ; les crée avec les valeurs par défaut s'il n'en a pas.

    Des réglages existants ne sont jamais écrasés.
    """
    settings = get_settings(db, user_id)
    if settings is None:
        settings = Settings(user_id=user_id, **DEFAULT_SETTINGS)
        db.add(settings)
        db.commit()
    return settings


def update_settings(db: Session, user_id: int, values: dict[str, object]) -> Settings:
    """Remplace les réglages. Les ventes déjà enregistrées gardent leurs taux figés."""
    settings = ensure_settings(db, user_id)
    for name, value in values.items():
        setattr(settings, name, value)
    db.commit()
    return settings
