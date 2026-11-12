from fastapi.testclient import TestClient

from app.tests.test_items import create

Headers = dict[str, str]


def current(client: TestClient, headers: Headers) -> dict:
    response = client.get("/settings", headers=headers)
    assert response.status_code == 200
    return response.json()


def test_get_settings_returns_the_defaults(client: TestClient, auth_headers: Headers) -> None:
    settings = current(client, auth_headers)

    assert settings["rate_social_goods_bp"] == 1230
    assert settings["rate_social_bnc_bp"] == 2560
    assert settings["acre_rate_social_bnc_bp"] == 1920
    assert settings["income_tax_withholding_enabled"] is False
    assert settings["acre_end_date"] == "2027-09-30"
    assert settings["stock_alert_days"] == [45, 75, 90]
    assert settings["urssaf_frequency"] == "mensuelle"
    assert "user_id" not in settings and "id" not in settings
    assert client.get("/settings").status_code == 401


def test_put_settings_replaces_the_values(client: TestClient, auth_headers: Headers) -> None:
    changed = current(client, auth_headers) | {
        "rate_social_goods_bp": 1280,
        "income_tax_withholding_enabled": True,
        "rate_social_bnc_bp": None,
        "acre_end_date": None,
        "stock_alert_days": [30, 60],
        "min_net_target": 500_00,
        "urssaf_frequency": "trimestrielle",
    }

    response = client.put("/settings", json=changed, headers=auth_headers)

    assert response.status_code == 200
    assert response.json() == changed
    assert current(client, auth_headers) == changed


def test_new_rates_apply_to_new_sales_only(client: TestClient, auth_headers: Headers) -> None:
    sale = {"sale_price": 2_400_00, "sale_date": "2026-11-10", "channel": "leboncoin"}
    before = create(client, auth_headers)
    after = create(client, auth_headers)
    first = client.post(f"/items/{before['id']}/sell", json=sale, headers=auth_headers).json()

    changed = current(client, auth_headers) | {
        "income_tax_withholding_enabled": True,
        "acre_end_date": None,
    }
    assert client.put("/settings", json=changed, headers=auth_headers).status_code == 200
    second = client.post(f"/items/{after['id']}/sell", json=sale, headers=auth_headers).json()

    assert first["levies"]["total"] == 225_60  # 9,4 %, figé
    assert second["levies"]["total"] == 321_60  # 13,4 %
    listed = client.get("/sales", headers=auth_headers).json()["sales"]
    assert {entry["id"]: entry["levies"]["total"] for entry in listed} == {
        first["id"]: 225_60,
        second["id"]: 321_60,
    }


def test_invalid_settings_are_rejected(client: TestClient, auth_headers: Headers) -> None:
    valid = current(client, auth_headers)

    for change in (
        {"rate_social_goods_bp": 10_001},
        {"rate_training_goods_bp": -1},
        {"stock_alert_days": [75, 45]},
        {"stock_alert_days": [45, 45]},
        {"threshold_alert_percents": [70, 120]},
        {"vat_threshold_goods_upper": 80_000_00},
        {"urssaf_frequency": "annuelle"},
        {"dac7_sales_count_threshold": 0},
        {"min_net_target": None},
    ):
        response = client.put("/settings", json=valid | change, headers=auth_headers)
        assert response.status_code == 422, change
    unsorted = client.put(
        "/settings", json=valid | {"stock_alert_days": [75, 45]}, headers=auth_headers
    )
    assert unsorted.json()["detail"] == (
        "Paliers du stock : les valeurs doivent être croissantes, sans doublon."
    )
    too_high = client.put(
        "/settings", json=valid | {"rate_social_goods_bp": 10_001}, headers=auth_headers
    )
    assert too_high.json()["detail"] == "Valeur invalide pour le champ « rate_social_goods_bp »."
    incomplete = {key: value for key, value in valid.items() if key != "micro_ceiling_goods"}
    assert client.put("/settings", json=incomplete, headers=auth_headers).status_code == 422
    assert current(client, auth_headers) == valid


def test_settings_are_private_to_their_owner(
    client: TestClient, auth_headers: Headers, other_user_headers: Headers
) -> None:
    changed = current(client, auth_headers) | {"min_net_target": 999_00}
    client.put("/settings", json=changed, headers=auth_headers)

    assert current(client, other_user_headers)["min_net_target"] == 300_00
