"""Mise en forme des montants et des dates dans les messages destinés à l'utilisateur."""

from datetime import date

_MONTHS = [
    "janv.",
    "févr.",
    "mars",
    "avr.",
    "mai",
    "juin",
    "juil.",
    "août",
    "sept.",
    "oct.",
    "nov.",
    "déc.",
]


def euros(cents: int) -> str:
    """12345678 → « 123 456,78 € » ; les montants ronds s'écrivent sans centimes (« 2 000 € »)."""
    sign = "-" if cents < 0 else ""
    whole, rest = divmod(abs(cents), 100)
    grouped = f"{whole:,}".replace(",", " ")
    return f"{sign}{grouped} €" if rest == 0 else f"{sign}{grouped},{rest:02d} €"


def short_date(day: date) -> str:
    """date(2027, 2, 28) → « 28 févr. 2027 »."""
    return f"{day.day} {_MONTHS[day.month - 1]} {day.year}"
