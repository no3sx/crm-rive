from datetime import date

import pytest

from app.services.price_stats import Observation, median, model_key, stats_by_model


@pytest.mark.parametrize(
    ("prices", "expected"),
    [
        ([500_00], 500_00),
        ([300_00, 100_00, 200_00], 200_00),
        ([100_00, 200_01], 150_01),
        ([1, 2], 2),
        ([400_00, 100_00, 300_00, 200_00], 250_00),
    ],
)
def test_median(prices: list[int], expected: int) -> None:
    assert median(prices) == expected


def test_median_of_nothing_is_an_error() -> None:
    with pytest.raises(ValueError):
        median([])


def test_model_key_ignores_case_and_spaces() -> None:
    assert model_key(" Ligne  Roset", "TOGO ") == model_key("ligne roset", "togo")


def observation(brand: str, model: str, price: int, day: int, sold: bool = False) -> Observation:
    return Observation(brand, model, price, date(2026, 11, day), sold)


def test_stats_by_model() -> None:
    stats = stats_by_model(
        [
            observation("Ligne Roset", "Togo", 1_800_00, 1),
            observation("ligne roset", "togo", 2_400_00, 5, sold=True),
            observation("Ligne Roset", "Togo", 2_000_00, 3),
            observation("Vitra", "Eames DSW", 120_00, 2, sold=True),
        ]
    )

    assert [(s.brand, s.model, s.count, s.sold_count, s.median, s.min, s.max) for s in stats] == [
        ("ligne roset", "togo", 3, 1, 2_000_00, 1_800_00, 2_400_00),
        ("Vitra", "Eames DSW", 1, 1, 120_00, 120_00, 120_00),
    ]
    assert stats[0].last_observed_at == date(2026, 11, 5)
    assert stats_by_model([]) == []
