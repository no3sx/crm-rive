"""Types partagés par les schémas."""

from typing import Annotated

from pydantic import Field, StringConstraints

# Montant en centimes, jamais négatif. Plafond large (10 M€) pour rester dans un entier 32 bits.
Cents = Annotated[int, Field(ge=0, le=1_000_000_000)]

ShortText = Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)]
LongText = Annotated[str, StringConstraints(strip_whitespace=True, max_length=5000)]
