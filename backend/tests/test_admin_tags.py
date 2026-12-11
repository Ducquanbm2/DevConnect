from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import create_access_token, hash_password
from app.models.user import User


def test_admin_moderation_revision_and_tag_two_phase_delete(
    client: TestClient, db_session: Session
) -> None:
    user = User(
        email="u@dev.local", username="u1", password_hash=hash_password("Password123!"), role="USER"
    )
    admin = User(
        email="adm@dev.local",
        username="adm",
        password_hash=hash_password("AdminPass123!"),
        role="ADMIN",
    )
    db_session.add_all([user, admin])
    db_session.commit()
    tok_u = create_access_token(user.id, "USER")
    tok_admin = create_access_token(admin.id, "ADMIN")

    # Non-admin blocked -> 403
    non_admin = client.get(
        "/api/v1/admin/articles", headers={"Authorization": f"Bearer {tok_u}"}
    )
    assert non_admin.status_code == 403

    # Admin creates tag + rejects case-insensitive duplicate -> 409 (BR-10)
    t_res = client.post(
        "/api/v1/admin/tags",
        headers={"Authorization": f"Bearer {tok_admin}"},
        json={"name": "FastAPI", "color_hex": "#0b8acb"},
    )
    assert t_res.status_code == 201
    tag_id = t_res.json()["data"]["id"]
    assert t_res.json()["data"]["color_hex"] == "#0B8ACB"

    dup_tag = client.post(
        "/api/v1/admin/tags",
        headers={"Authorization": f"Bearer {tok_admin}"},
        json={"name": "  fastapi  "},
    )
    assert dup_tag.status_code == 409

    # User creates 1 Draft and 1 Published with that Tag
    draft = client.post(
        "/api/v1/articles",
        headers={"Authorization": f"Bearer {tok_u}"},
        json={
            "title": "User Draft",
            "content_markdown": "Draft body",
            "status": "DRAFT",
            "tag_ids": [tag_id],
        },
    ).json()["data"]
    pub = client.post(
        "/api/v1/articles",
        headers={"Authorization": f"Bearer {tok_u}"},
        json={
            "title": "User Pub",
            "content_markdown": "Pub body",
            "status": "PUBLISHED",
            "tag_ids": [tag_id],
        },
    ).json()["data"]

    # Admin article list must NEVER include Drafts
    admin_list = client.get(
        "/api/v1/admin/articles", headers={"Authorization": f"Bearer {tok_admin}"}
    ).json()
    assert admin_list["meta"]["total_items"] == 1
    assert admin_list["data"][0]["id"] == pub["id"]

    # Admin hides pub with optimistic expected_updated_at
    old_ts = pub["updated_at"]
    hide_res = client.patch(
        f"/api/v1/admin/articles/{pub['id']}/moderation",
        headers={"Authorization": f"Bearer {tok_admin}"},
        json={"action": "hide", "reason": "Spam check", "expected_updated_at": old_ts},
    )
    assert hide_res.status_code == 200
    assert hide_res.json()["data"]["is_hidden"] is True

    # Stale timestamp -> 409 ARTICLE_STATE_CHANGED
    stale = client.patch(
        f"/api/v1/admin/articles/{pub['id']}/moderation",
        headers={"Authorization": f"Bearer {tok_admin}"},
        json={"action": "unhide", "reason": "Retry stale", "expected_updated_at": old_ts},
    )
    assert stale.status_code == 409

    # Owner moves hidden article to Draft and back to Published -> remains hidden!
    client.put(
        f"/api/v1/articles/{pub['id']}",
        headers={"Authorization": f"Bearer {tok_u}"},
        json={
            "title": "User Pub",
            "content_markdown": "Edited",
            "status": "DRAFT",
            "tag_ids": [tag_id],
        },
    )
    repub = client.put(
        f"/api/v1/articles/{pub['id']}",
        headers={"Authorization": f"Bearer {tok_u}"},
        json={
            "title": "User Pub",
            "content_markdown": "Edited",
            "status": "PUBLISHED",
            "tag_ids": [tag_id],
        },
    ).json()["data"]
    assert repub["is_hidden"] is True
    assert client.get(f"/api/v1/articles/{pub['slug']}").status_code == 404

    # Two-phase tag delete: usage_count counts only PUBLISHED (1), NOT Draft (draft)
    phase1 = client.delete(
        f"/api/v1/admin/tags/{tag_id}",
        headers={"Authorization": f"Bearer {tok_admin}"},
    )
    assert phase1.status_code == 409
    assert phase1.json()["error"]["details"]["usage_count"] == 1

    wrong_usage = client.delete(
        f"/api/v1/admin/tags/{tag_id}?confirm=true&expected_usage=2",
        headers={"Authorization": f"Bearer {tok_admin}"},
    )
    assert wrong_usage.status_code == 409

    ok_delete = client.delete(
        f"/api/v1/admin/tags/{tag_id}?confirm=true&expected_usage=1",
        headers={"Authorization": f"Bearer {tok_admin}"},
    )
    assert ok_delete.status_code == 200
    assert client.get("/api/v1/tags").json()["meta"]["total_items"] == 0
    assert (
        client.get(
            f"/api/v1/articles/{draft['slug']}", headers={"Authorization": f"Bearer {tok_u}"}
        ).status_code
        == 200
    )


def test_public_tags_pagination_and_search_over_50(
    client: TestClient, db_session: Session
) -> None:
    from app.models.tag import Tag

    tags = [
        Tag(
            name=f"Topic {i:02d}" if i != 55 else "100%_Special_Topic",
            normalized_name=f"topic {i:02d}" if i != 55 else "100%_special_topic",
            slug=f"topic-{i:02d}" if i != 55 else "100-special-topic",
            color_hex="#3B82F6",
        )
        for i in range(1, 56)
    ]
    db_session.add_all(tags)
    db_session.commit()

    p1 = client.get("/api/v1/tags?page=1&page_size=50")
    assert p1.status_code == 200
    assert len(p1.json()["data"]) == 50
    assert p1.json()["meta"]["total_items"] == 55
    assert p1.json()["meta"]["total_pages"] == 2

    p2 = client.get("/api/v1/tags?page=2&page_size=50")
    assert p2.status_code == 200
    assert len(p2.json()["data"]) == 5

    assert client.get("/api/v1/tags?page=1&page_size=51").status_code == 422

    search_p2 = client.get("/api/v1/tags?q=topic%2054&page=1&page_size=50")
    assert search_p2.status_code == 200
    assert [t["slug"] for t in search_p2.json()["data"]] == ["topic-54"]

    escaped = client.get("/api/v1/tags?q=100%25_Special&page=1&page_size=50")
    assert escaped.status_code == 200
    assert [t["slug"] for t in escaped.json()["data"]] == ["100-special-topic"]
