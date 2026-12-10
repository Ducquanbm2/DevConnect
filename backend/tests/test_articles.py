from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import create_access_token, hash_password
from app.models.tag import Tag
from app.models.user import User


def _setup_users_and_tags(db: Session):
    user_a = User(
        email="a@dev.local",
        username="usera",
        password_hash=hash_password("Password123!"),
        role="USER",
    )
    user_b = User(
        email="b@dev.local",
        username="userb",
        password_hash=hash_password("Password123!"),
        role="USER",
    )
    admin = User(
        email="admin@dev.local",
        username="admin",
        password_hash=hash_password("AdminPass123!"),
        role="ADMIN",
    )
    db.add_all([user_a, user_b, admin])
    db.flush()
    tags = [
        Tag(name=f"Tag{i}", normalized_name=f"tag{i}", slug=f"tag{i}", color_hex="#3B82F6")
        for i in range(1, 7)
    ]
    db.add_all(tags)
    db.commit()
    return (
        create_access_token(user_a.id, "USER"),
        create_access_token(user_b.id, "USER"),
        create_access_token(admin.id, "ADMIN"),
        [t.id for t in tags],
    )


def test_draft_isolation_and_lifecycle(client: TestClient, db_session: Session) -> None:
    tok_a, tok_b, tok_admin, tag_ids = _setup_users_and_tags(db_session)

    # A creates empty-ish Draft (allowed)
    create_res = client.post(
        "/api/v1/articles",
        headers={"Authorization": f"Bearer {tok_a}"},
        json={
            "title": "Bí mật Draft A",
            "content_markdown": "Nội dung <script>alert(1)</script> và `code`",
            "status": "DRAFT",
            "tag_ids": tag_ids[:2],
        },
    )
    assert create_res.status_code == 201
    draft = create_res.json()["data"]
    assert draft["status"] == "DRAFT"
    assert "<script>" not in draft["content_html"]

    # Guest, User B, and Admin CANNOT read Draft A (BR-03 & D01-01)
    assert client.get(f"/api/v1/articles/{draft['slug']}").status_code == 404
    assert (
        client.get(
            f"/api/v1/articles/{draft['slug']}", headers={"Authorization": f"Bearer {tok_b}"}
        ).status_code
        == 404
    )
    assert (
        client.get(
            f"/api/v1/articles/{draft['slug']}", headers={"Authorization": f"Bearer {tok_admin}"}
        ).status_code
        == 404
    )

    # Owner A reads Draft -> 200
    assert (
        client.get(
            f"/api/v1/articles/{draft['slug']}", headers={"Authorization": f"Bearer {tok_a}"}
        ).status_code
        == 200
    )

    # Public feed hides Draft
    assert client.get("/api/v1/articles").json()["meta"]["total_items"] == 0

    # User B and Admin cannot edit Draft A -> 403
    for tok in (tok_b, tok_admin):
        res = client.put(
            f"/api/v1/articles/{draft['id']}",
            headers={"Authorization": f"Bearer {tok}"},
            json={
                "title": "Hijacked",
                "content_markdown": "Body",
                "status": "PUBLISHED",
                "tag_ids": [],
            },
        )
        assert res.status_code == 403

    # Publish with empty content rejected -> 422
    empty_pub = client.put(
        f"/api/v1/articles/{draft['id']}",
        headers={"Authorization": f"Bearer {tok_a}"},
        json={"title": "Title", "content_markdown": "   ", "status": "PUBLISHED", "tag_ids": []},
    )
    assert empty_pub.status_code == 422

    # A publishes
    pub = client.put(
        f"/api/v1/articles/{draft['id']}",
        headers={"Authorization": f"Bearer {tok_a}"},
        json={
            "title": "Bài FastAPI 100% Public",
            "content_markdown": "# Heading\n\nBody text",
            "status": "PUBLISHED",
            "tag_ids": tag_ids[:5],
        },
    )
    assert pub.status_code == 200
    assert pub.json()["data"]["status"] == "PUBLISHED"
    assert client.get(f"/api/v1/articles/{draft['slug']}").status_code == 200

    # 6 tags rejected -> 422 and preserves old 5 tags (BR-04, NFR-06)
    six_tags = client.put(
        f"/api/v1/articles/{draft['id']}",
        headers={"Authorization": f"Bearer {tok_a}"},
        json={
            "title": "Bài 6 tag",
            "content_markdown": "Body",
            "status": "PUBLISHED",
            "tag_ids": tag_ids,
        },
    )
    assert six_tags.status_code == 422
    detail_after = client.get(f"/api/v1/articles/{draft['slug']}").json()["data"]
    assert len(detail_after["tags"]) == 5

    # Soft delete requires confirm=true
    no_confirm = client.delete(
        f"/api/v1/articles/{draft['id']}",
        headers={"Authorization": f"Bearer {tok_a}"},
    )
    assert no_confirm.status_code == 422

    deleted = client.delete(
        f"/api/v1/articles/{draft['id']}?confirm=true",
        headers={"Authorization": f"Bearer {tok_a}"},
    )
    assert deleted.status_code == 200
    assert client.get(f"/api/v1/articles/{draft['slug']}").status_code == 404


def test_search_filter_pagination_and_wildcard_escape(
    client: TestClient, db_session: Session
) -> None:
    tok_a, _tok_b, _tok_admin, tag_ids = _setup_users_and_tags(db_session)

    for idx, title in enumerate(
        ["100% FastAPI Guide", "FastAPI_Basics", "Python Deep Dive"]
    ):
        res = client.post(
            "/api/v1/articles",
            headers={"Authorization": f"Bearer {tok_a}"},
            json={
                "title": title,
                "content_markdown": f"Content {idx}",
                "status": "PUBLISHED",
                "tag_ids": [tag_ids[0]] if "FastAPI" in title else [tag_ids[1]],
            },
        )
        assert res.status_code == 201

    # Literal '%' must only match "100% FastAPI Guide"
    percent_res = client.get("/api/v1/articles?q=100%25")
    assert percent_res.status_code == 200
    assert percent_res.json()["meta"]["total_items"] == 1

    # Combined q + tag
    combo = client.get("/api/v1/articles?q=fastapi&tag=tag1")
    assert combo.status_code == 200
    assert combo.json()["meta"]["total_items"] == 2

    # Out-of-range page returns 200 empty data with real total
    oob = client.get("/api/v1/articles?page=99&page_size=10")
    assert oob.status_code == 200
    assert oob.json()["data"] == []
    assert oob.json()["meta"]["total_items"] == 3

    # page_size=51 -> 422
    assert client.get("/api/v1/articles?page_size=51").status_code == 422


def test_my_articles_pagination_search_and_exclude_hidden_over_50(
    client: TestClient, db_session: Session
) -> None:
    from app.models.article import Article

    tok_a, _tok_b, _tok_admin, _tag_ids = _setup_users_and_tags(db_session)
    author = db_session.query(User).filter(User.username == "usera").one()

    bulk = []
    for i in range(1, 56):
        title = f"Published Series Candidate {i:02d}" if i != 55 else "100%_Edge_Candidate_55"
        bulk.append(
            Article(
                author_id=author.id,
                title=title,
                slug=f"pub-cand-{i:02d}",
                content_markdown=f"Body {i}",
                status="PUBLISHED",
                is_hidden=False,
            )
        )
    for j in range(1, 3):
        bulk.append(
            Article(
                author_id=author.id,
                title=f"Hidden Article {j}",
                slug=f"hidden-cand-{j}",
                content_markdown="Hidden",
                status="PUBLISHED",
                is_hidden=True,
            )
        )
    bulk.append(
        Article(
            author_id=author.id,
            title="Draft Candidate",
            slug="draft-cand-1",
            content_markdown="Draft",
            status="DRAFT",
            is_hidden=False,
        )
    )
    db_session.add_all(bulk)
    db_session.commit()

    p1 = client.get(
        "/api/v1/me/articles?status=PUBLISHED&exclude_hidden=true&page=1&page_size=50",
        headers={"Authorization": f"Bearer {tok_a}"},
    )
    assert p1.status_code == 200
    assert len(p1.json()["data"]) == 50
    assert p1.json()["meta"]["total_items"] == 55
    assert p1.json()["meta"]["total_pages"] == 2
    assert all(not item["is_hidden"] for item in p1.json()["data"])

    p2 = client.get(
        "/api/v1/me/articles?status=PUBLISHED&exclude_hidden=true&page=2&page_size=50",
        headers={"Authorization": f"Bearer {tok_a}"},
    )
    assert p2.status_code == 200
    assert len(p2.json()["data"]) == 5

    assert (
        client.get(
            "/api/v1/me/articles?status=PUBLISHED&page_size=51",
            headers={"Authorization": f"Bearer {tok_a}"},
        ).status_code
        == 422
    )

    found = client.get(
        "/api/v1/me/articles?status=PUBLISHED&exclude_hidden=true&q=100%25_Edge&page=1&page_size=50",
        headers={"Authorization": f"Bearer {tok_a}"},
    )
    assert found.status_code == 200
    assert [item["slug"] for item in found.json()["data"]] == ["pub-cand-55"]
