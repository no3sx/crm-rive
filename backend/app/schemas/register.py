from datetime import date, datetime

from pydantic import BaseModel


class RegisterRow(BaseModel):
    """Une ligne du registre : une pièce achetée, dans l'ordre de saisie."""

    register_number: int
    item_id: int
    purchase_date: date
    description: str  # désignation, marque, modèle, état
    purchase_price: int
    purchase_payment_method: str | None
    purchase_address: str | None
    seller_name: str | None
    seller_phone: str | None
    lot_label: str | None  # renvoi au lot d'achat
    proofs_count: int  # justificatifs (captures de conversation, reçus)
    incomplete: bool  # ni vendeur, ni adresse du lieu d'achat
    cancelled_at: datetime | None
    cancellation_note: str | None


class RegisterOut(BaseModel):
    business_name: str | None
    business_siret: str | None
    rows: list[RegisterRow]
