from io import BytesIO

from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy.orm import Session

from app.core.security import create_access_token, hash_password
from app.models.user import User


def _make_png_bytes(width: int = 80, height: int = 60) -> bytes:
    buf = BytesIO()
    Image.new("RGB", (width, height), color=(11, 138, 203)).save(buf, format="PNG")
    return buf.getvalue()


def _seed_users(db: Session):
    user_a = User(
        email="ua@dev.local",
        username="ua",
        password_hash=hash_password("Password123!"),
        role="USER",
    )
    user_b = User(
        email="ub@dev.local",
        username="ub",
        password_hash=hash_password("Password123!"),
        role="USER",
    )
    admin = User(
        email="adm@dev.local",
        username="adm",
        password_hash=hash_password("AdminPass123!"),
        role="ADMIN",
    )
    db.add_all([user_a, user_b, admin])
    db.commit()
    return (
        create_access_token(user_a.id, "USER"),
        create_access_token(user_b.id, "USER"),
        create_access_token(admin.id, "ADMIN"),
    )


def test_upload_validation_and_controlled_media_visibility(
    client: TestClient, db_session: Session
) -> None:
    tok_a, tok_b, tok_admin = _seed_users(db_session)

    # Unsupported MIME -> 415
    bad_mime = client.post(
        "/api/v1/uploads/images",
        headers={"Authorization": f"Bearer {tok_a}"},
        files={"file": ("evil.png", b"hello", "text/plain")},
    )
    assert bad_mime.status_code == 415

    # Corrupt PNG claiming image/png -> 422
    corrupt = client.post(
        "/api/v1/uploads/images",
        headers={"Authorization": f"Bearer {tok_a}"},
        files={"file": ("fake.png", b"not-a-real-png-content", "image/png")},
    )
    assert corrupt.status_code == 422

    # PNG with corrupted IDAT CRC (Pillow verify raises SyntaxError) -> 422 (BUG-03 regression)
    valid_png = bytearray(_make_png_bytes())
    idat_pos = valid_png.find(b"IDAT")
    assert idat_pos != -1
    valid_png[idat_pos + 6] ^= 0xFF
    bad_crc = client.post(
        "/api/v1/uploads/images",
        headers={"Authorization": f"Bearer {tok_a}"},
        files={"file": ("badcrc.png", bytes(valid_png), "image/png")},
    )
    assert bad_crc.status_code == 422

    # Over 5 MB -> 413
    too_big = client.post(
        "/api/v1/uploads/images",
        headers={"Authorization": f"Bearer {tok_a}"},
        files={"file": ("huge.png", b"\x89PNG" + b"0" * (5 * 1024 * 1024 + 1), "image/png")},
    )
    assert too_big.status_code == 413

    # Valid PNG upload -> 201
    png_bytes = _make_png_bytes()
    ok = client.post(
        "/api/v1/uploads/images",
        headers={"Authorization": f"Bearer {tok_a}"},
        files={"file": ("diagram.png", png_bytes, "image/png")},
    )
    assert ok.status_code == 201
    media_url = ok.json()["data"]["url"]

    # Unattached orphan media: only owner A can read; Guest/B/Admin get 404
    assert client.get(media_url, headers={"Authorization": f"Bearer {tok_a}"}).status_code == 200
    assert client.get(media_url).status_code == 404
    assert client.get(media_url, headers={"Authorization": f"Bearer {tok_b}"}).status_code == 404
    adm_res = client.get(media_url, headers={"Authorization": f"Bearer {tok_admin}"})
    assert adm_res.status_code == 404

    # B cannot bind A's media -> 403
    hijack = client.post(
        "/api/v1/articles",
        headers={"Authorization": f"Bearer {tok_b}"},
        json={
            "title": "Steal media",
            "content_markdown": f"![img]({media_url})",
            "status": "PUBLISHED",
            "tag_ids": [],
        },
    )
    assert hijack.status_code == 403

    # A attaches media to Draft -> still private to A
    draft = client.post(
        "/api/v1/articles",
        headers={"Authorization": f"Bearer {tok_a}"},
        json={
            "title": "Draft with image",
            "content_markdown": f"![img]({media_url})",
            "cover_image_url": media_url,
            "status": "DRAFT",
            "tag_ids": [],
        },
    )
    assert draft.status_code == 201
    draft_id = draft.json()["data"]["id"]
    assert client.get(media_url).status_code == 404
    adm_draft_res = client.get(media_url, headers={"Authorization": f"Bearer {tok_admin}"})
    assert adm_draft_res.status_code == 404

    # A publishes -> Guest can read image with nosniff header
    pub = client.put(
        f"/api/v1/articles/{draft_id}",
        headers={"Authorization": f"Bearer {tok_a}"},
        json={
            "title": "Published with image",
            "content_markdown": f"![img]({media_url})",
            "cover_image_url": media_url,
            "status": "PUBLISHED",
            "tag_ids": [],
        },
    )
    assert pub.status_code == 200
    guest_img = client.get(media_url)
    assert guest_img.status_code == 200
    assert guest_img.headers["x-content-type-options"] == "nosniff"
    assert guest_img.content == png_bytes
