from fastapi.testclient import TestClient

from app.services import photos
from app.services.storage import LocalStorage
from app.tests.test_items import create

Headers = dict[str, str]

JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 64
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
WEBP = b"RIFF\x00\x00\x00\x00WEBPVP8 " + b"\x00" * 64


def upload(client: TestClient, headers: Headers, item_id: int, data: bytes = JPEG, **form: str):
    return client.post(
        f"/items/{item_id}/photos",
        files={"file": ("photo.jpg", data, "image/jpeg")},
        data=form,
        headers=headers,
    )


def test_upload_then_serve_a_photo(
    client: TestClient, auth_headers: Headers, storage: LocalStorage
) -> None:
    item = create(client, auth_headers)

    response = upload(client, auth_headers, item["id"])

    assert response.status_code == 201, response.text
    photo = response.json()
    assert photo["kind"] == "piece" and photo["position"] == 0
    assert photo["url"].startswith(f"/uploads/items/{item['id']}/")
    assert ".jpg?e=" in photo["url"] and "&s=" in photo["url"]
    served = client.get(photo["url"])
    assert served.status_code == 200 and served.content == JPEG
    assert len(list(storage.root.rglob("*.jpg"))) == 1


def test_first_piece_photo_is_the_cover(client: TestClient, auth_headers: Headers) -> None:
    item = create(client, auth_headers)
    proof = upload(client, auth_headers, item["id"], PNG, kind="justificatif").json()
    first = upload(client, auth_headers, item["id"], WEBP).json()
    upload(client, auth_headers, item["id"])

    detail = client.get(f"/items/{item['id']}", headers=auth_headers).json()

    assert [photo["position"] for photo in detail["photos"]] == [0, 1, 2]
    assert [photo["kind"] for photo in detail["photos"]] == ["justificatif", "piece", "piece"]
    assert ".png?" in proof["url"] and ".webp?" in first["url"]
    # Une capture de conversation ne sert jamais de photo de couverture.
    assert detail["cover_photo_url"] == first["url"]
    assert client.get("/items", headers=auth_headers).json()[0]["cover_photo_url"] == first["url"]


def test_only_real_images_are_accepted(
    client: TestClient, auth_headers: Headers, monkeypatch
) -> None:
    item = create(client, auth_headers)

    not_an_image = upload(client, auth_headers, item["id"], b"%PDF-1.7 pas une image")
    assert not_an_image.status_code == 422
    assert "JPEG" in not_an_image.json()["detail"]

    monkeypatch.setattr(photos, "MAX_PHOTO_BYTES", 32)
    too_big = upload(client, auth_headers, item["id"])
    assert too_big.status_code == 422
    assert "trop lourde" in too_big.json()["detail"]

    assert upload(client, auth_headers, 999_999).status_code == 404


def test_delete_photo_removes_the_file(
    client: TestClient, auth_headers: Headers, other_user_headers: Headers, storage: LocalStorage
) -> None:
    item = create(client, auth_headers)
    photo = upload(client, auth_headers, item["id"]).json()
    url = f"/items/{item['id']}/photos/{photo['id']}"

    assert client.delete(url, headers=other_user_headers).status_code == 404
    assert client.delete(url, headers=auth_headers).status_code == 204
    assert client.get(photo["url"]).status_code == 404
    assert list(storage.root.rglob("*.jpg")) == []
    assert client.delete(url, headers=auth_headers).status_code == 404


def test_photos_are_private_to_their_owner(
    client: TestClient, auth_headers: Headers, other_user_headers: Headers
) -> None:
    item = create(client, auth_headers)

    assert upload(client, other_user_headers, item["id"]).status_code == 404


def test_storage_refuses_keys_outside_its_folder(storage: LocalStorage, tmp_path) -> None:
    (tmp_path / "secret.txt").write_text("privé")

    assert storage.local_path("../secret.txt") is None
    storage.delete("../secret.txt")
    assert (tmp_path / "secret.txt").exists()


def test_unknown_upload_is_a_404(client: TestClient) -> None:
    assert client.get("/uploads/items/1/inconnu.jpg").status_code == 404
    assert client.get("/uploads/..%2F..%2F.env").status_code == 404


def test_photo_address_must_be_signed(client: TestClient, auth_headers: Headers) -> None:
    item = create(client, auth_headers)
    url = upload(client, auth_headers, item["id"]).json()["url"]
    path, query = url.split("?")
    expires, signature = (part.split("=")[1] for part in query.split("&"))

    assert client.get(url).status_code == 200
    assert client.get(path).status_code == 404  # sans signature
    assert client.get(f"{path}?e={expires}&s={'0' * 32}").status_code == 404  # fausse signature
    assert client.get(f"{path}?e={int(expires) + 86400}&s={signature}").status_code == 404
    other = path.replace(".jpg", ".png")
    assert client.get(f"{other}?e={expires}&s={signature}").status_code == 404  # autre fichier


def test_photo_address_expires() -> None:
    from app.services.storage import URL_VALIDITY_STEP, is_valid_signature, public_url

    now = 1_800_000_000.0
    url = public_url("items/1/a.jpg", now)
    query = dict(part.split("=") for part in url.split("?")[1].split("&"))
    expires, signature = int(query["e"]), query["s"]

    # Valable au moins un jour, au plus deux ; stable au cours d'une même journée.
    assert URL_VALIDITY_STEP < expires - now <= 2 * URL_VALIDITY_STEP
    assert public_url("items/1/a.jpg", now + 60) == url
    assert is_valid_signature("items/1/a.jpg", expires, signature, now)
    assert is_valid_signature("items/1/a.jpg", expires, signature, expires)
    assert not is_valid_signature("items/1/a.jpg", expires, signature, expires + 1)
