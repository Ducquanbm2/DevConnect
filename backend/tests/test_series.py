from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import create_access_token, hash_password
from app.models.user import User


def _create_article(client: TestClient, token: str, title: str, status: str = "PUBLISHED") -> dict:
    res = client.post(
        "/api/v1/articles",
        headers={"Authorization": f"Bearer {token}"},
        json={"title": title, "content_markdown": f"Body of {title}", "status": status},
    )
    assert res.status_code == 201
    return res.json()["data"]


def test_series_ownership_reorder_and_draft_hiding(
    client: TestClient, db_session: Session
) -> None:
    ua = User(
        email="sa@dev.local",
        username="sa",
        password_hash=hash_password("Password123!"),
        role="USER",
    )
    ub = User(
        email="sb@dev.local",
        username="sb",
        password_hash=hash_password("Password123!"),
        role="USER",
    )
    db_session.add_all([ua, ub])
    db_session.commit()
    tok_a = create_access_token(ua.id, "USER")
    tok_b = create_access_token(ub.id, "USER")

    p1 = _create_article(client, tok_a, "Part 1")
    p2 = _create_article(client, tok_a, "Part 2")
    draft_a = _create_article(client, tok_a, "Draft A", status="DRAFT")
    pub_b = _create_article(client, tok_b, "Article B")

    # Cannot create series with B's article -> 403
    bad_owner = client.post(
        "/api/v1/series",
        headers={"Authorization": f"Bearer {tok_a}"},
        json={"title": "My Series", "article_ids": [p1["id"], pub_b["id"]]},
    )
    assert bad_owner.status_code == 403

    # Cannot add new Draft article -> 422
    bad_draft = client.post(
        "/api/v1/series",
        headers={"Authorization": f"Bearer {tok_a}"},
        json={"title": "My Series", "article_ids": [p1["id"], draft_a["id"]]},
    )
    assert bad_draft.status_code == 422

    # Valid Series creation
    created = client.post(
        "/api/v1/series",
        headers={"Authorization": f"Bearer {tok_a}"},
        json={
            "title": "FastAPI Path",
            "description": "Learn step by step",
            "article_ids": [p1["id"], p2["id"]],
        },
    )
    assert created.status_code == 201
    series = created.json()["data"]
    assert len(series["navigation"]) == 2
    assert series["navigation"][0]["next_slug"] == p2["slug"]

    # Reorder [p2, p1]
    reordered = client.put(
        f"/api/v1/series/{series['id']}",
        headers={"Authorization": f"Bearer {tok_a}"},
        json={"title": "FastAPI Path", "article_ids": [p2["id"], p1["id"]]},
    )
    assert reordered.status_code == 200
    assert reordered.json()["data"]["articles"][0]["id"] == p2["id"]

    # Move p1 back to DRAFT: public series hides p1, owner still sees p1 in memberships
    unpub = client.put(
        f"/api/v1/articles/{p1['id']}",
        headers={"Authorization": f"Bearer {tok_a}"},
        json={
            "title": p1["title"],
            "content_markdown": "Updated",
            "status": "DRAFT",
            "tag_ids": [],
        },
    )
    assert unpub.status_code == 200

    public_detail = client.get(f"/api/v1/series/{series['slug']}").json()["data"]
    assert len(public_detail["articles"]) == 1
    assert "memberships" not in public_detail

    owner_detail = client.get(
        f"/api/v1/series/{series['slug']}", headers={"Authorization": f"Bearer {tok_a}"}
    ).json()["data"]
    assert len(owner_detail["memberships"]) == 2
    assert any(m["state"] == "DRAFT" for m in owner_detail["memberships"])

    # Delete series keeps articles intact
    assert (
        client.delete(
            f"/api/v1/series/{series['id']}?confirm=true",
            headers={"Authorization": f"Bearer {tok_a}"},
        ).status_code
        == 200
    )
    assert client.get(f"/api/v1/articles/{p2['slug']}").status_code == 200
