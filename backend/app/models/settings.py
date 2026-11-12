from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, enum_type
from app.models.enums import UrssafFrequency


class Settings(Base):
    """Réglages fiscaux, une ligne par utilisateur.

    Taux en points de base (1 pb = 0,01 % : 12,3 % = 1230). Montants en centimes.
    Les valeurs par défaut sont dans `services/settings.py`, nulle part ailleurs.
    """

    __tablename__ = "settings"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), unique=True)

    # Entreprise : repris dans l'en-tête du registre
    business_name: Mapped[str | None] = mapped_column(String(200))
    business_siret: Mapped[str | None] = mapped_column(String(20))

    # Vente de marchandises
    rate_social_goods_bp: Mapped[int]
    rate_income_tax_goods_bp: Mapped[int]
    rate_training_goods_bp: Mapped[int]
    # Prestations BNC : uniquement pour estimer les cotisations dans le rappel URSSAF
    rate_social_bnc_bp: Mapped[int | None]
    rate_income_tax_bnc_bp: Mapped[int]
    # Versement libératoire de l'impôt sur le revenu (sinon impôt = 0 dans le net)
    income_tax_withholding_enabled: Mapped[bool]

    # ACRE : taux réduits jusqu'à `acre_end_date` inclus
    acre_end_date: Mapped[date | None] = mapped_column(Date)
    acre_rate_social_goods_bp: Mapped[int | None]
    acre_rate_social_bnc_bp: Mapped[int | None]

    # Seuils de TVA (franchise en base) et plafonds du régime micro
    vat_threshold_goods: Mapped[int]
    vat_threshold_goods_upper: Mapped[int]
    vat_threshold_services: Mapped[int]
    vat_threshold_services_upper: Mapped[int]
    micro_ceiling_goods: Mapped[int]
    micro_ceiling_services: Mapped[int]
    # Début d'activité : prorata des plafonds micro l'année de création
    activity_start_date: Mapped[date | None] = mapped_column(Date)

    # Alertes
    threshold_alert_percents: Mapped[list[int]] = mapped_column(ARRAY(Integer))
    dac7_amount_threshold: Mapped[int]
    dac7_sales_count_threshold: Mapped[int]
    stock_alert_days: Mapped[list[int]] = mapped_column(ARRAY(Integer))
    min_net_target: Mapped[int]

    urssaf_frequency: Mapped[UrssafFrequency] = mapped_column(enum_type(UrssafFrequency))

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
