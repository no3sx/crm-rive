"""Statistiques des prix de référence par modèle. Fonctions pures."""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date

from app.services.margin import round_div


@dataclass(frozen=True)
class Observation:
    brand: str
    model: str
    price: int
    observed_at: date
    is_sold_price: bool


@dataclass(frozen=True)
class ModelStats:
    brand: str
    model: str
    count: int
    sold_count: int
    median: int
    min: int
    max: int
    last_observed_at: date


def median(prices: list[int]) -> int:
    """Médiane en centimes ; nombre pair de relevés : moyenne des deux du milieu, arrondie."""
    if not prices:
        raise ValueError("Aucun prix.")
    ordered = sorted(prices)
    middle = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[middle]
    return round_div(ordered[middle - 1] + ordered[middle], 2)


def model_key(brand: str, model: str) -> tuple[str, str]:
    """« Ligne Roset / Togo » et « ligne roset / TOGO » désignent le même modèle."""
    return " ".join(brand.casefold().split()), " ".join(model.casefold().split())


def stats_by_model(observations: Iterable[Observation]) -> list[ModelStats]:
    """Une ligne par modèle, triée par marque puis modèle. Le libellé est celui du relevé le
    plus récent."""
    groups: dict[tuple[str, str], list[Observation]] = {}
    for observation in observations:
        groups.setdefault(model_key(observation.brand, observation.model), []).append(observation)
    stats = []
    for group in groups.values():
        latest = max(group, key=lambda observation: observation.observed_at)
        prices = [observation.price for observation in group]
        stats.append(
            ModelStats(
                brand=latest.brand,
                model=latest.model,
                count=len(group),
                sold_count=sum(1 for observation in group if observation.is_sold_price),
                median=median(prices),
                min=min(prices),
                max=max(prices),
                last_observed_at=latest.observed_at,
            )
        )
    return sorted(stats, key=lambda entry: model_key(entry.brand, entry.model))
