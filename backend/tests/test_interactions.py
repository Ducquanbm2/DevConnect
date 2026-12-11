from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import create_access_token, hash_password
from app.models.bookmark import Bookmark
from app.models.user import User
from app.models.vote import Vote


def _setup(client: TestClient, db: Session):
    ua = User(
        email="ia@dev.local",
        username="ia",
        password_hash=hash_password("Password123!"),
        role="USER",
    )
    ub = User(
        email="ib@dev.local",
        username="ib",
        password_hash=hash_password("Password123!"),
        role="USER",
    )
    adm = User(
        email="iadm@dev.local",
        username="iadm",
        password_hash=hash_password("AdminPass123!"),
        role="ADMIN",
    )
    db.add_all([ua, ub, adm])
    db.commit()
    tok_a = create_access_token(ua.id, "USER")
    tok_b = create_access_token(ub.id, "USER")
    tok_adm = create_access_token(adm.id, "ADMIN")
    art = client.post(
        "/api/v1/articles",
        headers={"Authorization": f"Bearer {tok_a}"},
        json={"title": "Public P", "content_markdown": "Content", "status": "PUBLISHED"},
    ).json()["data"]
    return ua, ub, adm, tok_a, tok_b, tok_adm, art


def test_bookmarks_idempotency_pagination_and_hidden_cleanup(
    client: TestClient, db_session: Session
) -> None:
    ua, _ub, _adm, tok_a, tok_b, tok_adm, art = _setup(client, db_session)

    # Sequential & concurrent idempotent save (NG02)
    def save_once():
        return client.post(
            f"/api/v1/articles/{art['id']}/bookmark",
            headers={"Authorization": f"Bearer {tok_a}"},
            json={"saved": True},
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        r1, r2 = list(pool.map(lambda _: save_once(), range(2)))
    assert r1.status_code == 200 and r2.status_code == 200
    assert r1.json()["data"]["saved"] is True
    rows = db_session.execute(
        select(Bookmark).where(Bookmark.user_id == ua.id, Bookmark.article_id == art["id"])
    ).scalars().all()
    assert len(rows) == 1

    # B's bookmarks are empty
    assert (
        client.get("/api/v1/me/bookmarks", headers={"Authorization": f"Bearer {tok_b}"})
        .json()["meta"]["total_items"]
        == 0
    )

    # Admin hides article -> A sees article=null, can still unsave (NG03)
    client.patch(
        f"/api/v1/admin/articles/{art['id']}/moderation",
        headers={"Authorization": f"Bearer {tok_adm}"},
        json={"action": "hide", "reason": "Hidden check", "expected_updated_at": art["updated_at"]},
    )
    bm_list = client.get(
        "/api/v1/me/bookmarks", headers={"Authorization": f"Bearer {tok_a}"}
    ).json()
    assert bm_list["data"][0]["article"] is None

    unsave = client.post(
        f"/api/v1/articles/{art['id']}/bookmark",
        headers={"Authorization": f"Bearer {tok_a}"},
        json={"saved": False},
    )
    assert unsave.status_code == 200 and unsave.json()["data"]["saved"] is False


def test_votes_lifecycle_and_viewer_state(client: TestClient, db_session: Session) -> None:
    ua, _ub, _adm, tok_a, tok_b, _tok_adm, art = _setup(client, db_session)

    # +1 -> -1 -> 0 (NG06)
    v1 = client.post(
        f"/api/v1/articles/{art['id']}/vote",
        headers={"Authorization": f"Bearer {tok_a}"},
        json={"value": 1},
    ).json()["data"]
    assert v1 == {"article_id": art["id"], "user_vote": 1, "vote_score": 1}

    # Invalid value 2 -> 422 (NG07)
    assert (
        client.post(
            f"/api/v1/articles/{art['id']}/vote",
            headers={"Authorization": f"Bearer {tok_a}"},
            json={"value": 2},
        ).status_code
        == 422
    )

    # B votes -1 while A is +1 -> score 0, viewer_state reflects per user (NG08)
    client.post(
        f"/api/v1/articles/{art['id']}/vote",
        headers={"Authorization": f"Bearer {tok_b}"},
        json={"value": -1},
    )
    d_a = client.get(
        f"/api/v1/articles/{art['slug']}", headers={"Authorization": f"Bearer {tok_a}"}
    ).json()["data"]
    d_b = client.get(
        f"/api/v1/articles/{art['slug']}", headers={"Authorization": f"Bearer {tok_b}"}
    ).json()["data"]
    d_guest = client.get(f"/api/v1/articles/{art['slug']}").json()["data"]
    assert d_a["vote_score"] == 0 and d_a["viewer_state"]["user_vote"] == 1
    assert d_b["vote_score"] == 0 and d_b["viewer_state"]["user_vote"] == -1
    assert d_guest["viewer_state"] is None

    # A cancels with 0 -> DB row removed
    client.post(
        f"/api/v1/articles/{art['id']}/vote",
        headers={"Authorization": f"Bearer {tok_a}"},
        json={"value": 0},
    )
    a_votes = db_session.execute(
        select(Vote).where(Vote.user_id == ua.id, Vote.article_id == art["id"])
    ).scalars().all()
    assert len(a_votes) == 0


def test_comments_two_level_and_logical_delete(client: TestClient, db_session: Session) -> None:
    _ua, _ub, _adm, tok_a, tok_b, _tok_adm, art = _setup(client, db_session)

    # B creates root comment on A's article
    c1 = client.post(
        f"/api/v1/articles/{art['id']}/comments",
        headers={"Authorization": f"Bearer {tok_b}"},
        json={"content": "Root <script>alert(1)</script>"},
    )
    assert c1.status_code == 201
    c1_id = c1.json()["data"]["id"]

    # A replies (level 2)
    c2 = client.post(
        f"/api/v1/articles/{art['id']}/comments",
        headers={"Authorization": f"Bearer {tok_a}"},
        json={"content": "Reply level 2", "parent_id": c1_id},
    )
    assert c2.status_code == 201
    c2_id = c2.json()["data"]["id"]

    # Level 3 rejected with 400 (NG11 / BR-06)
    c3 = client.post(
        f"/api/v1/articles/{art['id']}/comments",
        headers={"Authorization": f"Bearer {tok_b}"},
        json={"content": "Level 3 forbidden", "parent_id": c2_id},
    )
    assert c3.status_code == 400

    # Article owner A CANNOT delete B's comment c1 -> 403
    assert (
        client.delete(
            f"/api/v1/comments/{c1_id}", headers={"Authorization": f"Bearer {tok_a}"}
        ).status_code
        == 403
    )

    # B deletes c1 -> logical delete keeps reply c2, masks content & author (NG12)
    del_c1 = client.delete(
        f"/api/v1/comments/{c1_id}", headers={"Authorization": f"Bearer {tok_b}"}
    )
    assert del_c1.status_code == 200
    assert del_c1.json()["data"]["is_deleted"] is True

    thread = client.get(f"/api/v1/articles/{art['id']}/comments").json()["data"]
    assert thread[0]["content"] == "Bình luận đã bị xóa"
    assert thread[0]["author"] is None
    assert len(thread[0]["replies"]) == 1

    # Reply to deleted root -> 400
    assert (
        client.post(
            f"/api/v1/articles/{art['id']}/comments",
            headers={"Authorization": f"Bearer {tok_a}"},
            json={"content": "Cannot reply deleted", "parent_id": c1_id},
        ).status_code
        == 400
    )


def test_endpoints_layering_has_no_direct_sql() -> None:
    endpoints_dir = Path(__file__).resolve().parent.parent / "app" / "api" / "v1" / "endpoints"
    forbidden = ("db.query(", "db.execute(", "select(")
    for py_file in endpoints_dir.glob("*.py"):
        text = py_file.read_text(encoding="utf-8")
        for token in forbidden:
            assert token not in text, f"Forbidden SQL call {token} found in {py_file.name}"
