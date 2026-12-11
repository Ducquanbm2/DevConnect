from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import BusinessRuleError, ForbiddenError, NotFoundError
from app.models.article import Article
from app.models.bookmark import Bookmark
from app.models.comment import Comment
from app.models.user import User
from app.models.vote import Vote
from app.schemas.auth import AuthorSummary
from app.schemas.interaction import (
    BookmarkListItem,
    BookmarkResult,
    CommentCreateRequest,
    CommentDeleteResult,
    CommentResponse,
    VoteResult,
)
from app.services.article_service import build_article_summaries, public_article_filter

DELETED_COMMENT_PLACEHOLDER = "Bình luận đã bị xóa"


def _require_public_article(db: Session, article_id: int) -> Article:
    article = db.execute(
        select(Article).where(Article.id == article_id, public_article_filter())
    ).scalar_one_or_none()
    if article is None:
        raise NotFoundError(code="ARTICLE_NOT_FOUND", message="Không tìm thấy bài viết.")
    return article


def _serialize_comment(
    comment: Comment, author: User, replies: list[CommentResponse] | None = None
) -> CommentResponse:
    return CommentResponse(
        id=comment.id,
        article_id=comment.article_id,
        parent_id=comment.parent_id,
        content=DELETED_COMMENT_PLACEHOLDER if comment.is_deleted else comment.content,
        is_deleted=comment.is_deleted,
        author=None if comment.is_deleted else AuthorSummary.model_validate(author),
        created_at=comment.created_at,
        updated_at=comment.updated_at,
        replies=replies or [],
    )


def list_comments(
    db: Session,
    *,
    article_id: int,
    parent_id: int | None = None,
    page: int = 1,
    page_size: int = 10,
) -> tuple[list[dict], int]:
    _require_public_article(db, article_id)

    if parent_id is not None:
        parent = db.execute(
            select(Comment).where(
                Comment.id == parent_id,
                Comment.article_id == article_id,
            )
        ).scalar_one_or_none()
        if parent is None:
            raise NotFoundError(code="COMMENT_NOT_FOUND", message="Không tìm thấy bình luận cha.")

        total_items = int(
            db.execute(
                select(func.count())
                .select_from(Comment)
                .where(Comment.article_id == article_id, Comment.parent_id == parent_id)
            ).scalar_one()
        )
        offset = (page - 1) * page_size
        rows = db.execute(
            select(Comment, User)
            .join(User, User.id == Comment.user_id)
            .where(Comment.article_id == article_id, Comment.parent_id == parent_id)
            .order_by(Comment.created_at.asc(), Comment.id.asc())
            .offset(offset)
            .limit(page_size)
        ).all()
        return [
            _serialize_comment(c, u).model_dump(mode="json") for c, u in rows
        ], total_items

    total_items = int(
        db.execute(
            select(func.count())
            .select_from(Comment)
            .where(Comment.article_id == article_id, Comment.parent_id.is_(None))
        ).scalar_one()
    )
    offset = (page - 1) * page_size
    root_rows = db.execute(
        select(Comment, User)
        .join(User, User.id == Comment.user_id)
        .where(Comment.article_id == article_id, Comment.parent_id.is_(None))
        .order_by(Comment.created_at.asc(), Comment.id.asc())
        .offset(offset)
        .limit(page_size)
    ).all()

    root_ids = [c.id for c, _u in root_rows]
    replies_by_parent: dict[int, list[CommentResponse]] = {rid: [] for rid in root_ids}
    if root_ids:
        reply_rows = db.execute(
            select(Comment, User)
            .join(User, User.id == Comment.user_id)
            .where(Comment.article_id == article_id, Comment.parent_id.in_(root_ids))
            .order_by(Comment.created_at.asc(), Comment.id.asc())
        ).all()
        for reply, reply_author in reply_rows:
            if reply.parent_id is not None:
                replies_by_parent.setdefault(reply.parent_id, []).append(
                    _serialize_comment(reply, reply_author)
                )

    items = [
        _serialize_comment(c, u, replies_by_parent.get(c.id, [])).model_dump(mode="json")
        for c, u in root_rows
    ]
    return items, total_items


def add_comment(
    db: Session,
    *,
    current_user: User,
    article_id: int,
    payload: CommentCreateRequest,
) -> dict:
    _require_public_article(db, article_id)

    if payload.parent_id is not None:
        parent = db.execute(
            select(Comment).where(Comment.id == payload.parent_id).with_for_update()
        ).scalar_one_or_none()
        if parent is None or parent.article_id != article_id:
            raise NotFoundError(
                code="COMMENT_NOT_FOUND", message="Không tìm thấy bình luận cha trong bài viết này."
            )
        if parent.parent_id is not None:
            raise BusinessRuleError(
                code="BUSINESS_RULE_VIOLATION",
                message="Chỉ hỗ trợ bình luận tối đa 2 cấp.",
            )
        if parent.is_deleted:
            raise BusinessRuleError(
                code="BUSINESS_RULE_VIOLATION",
                message="Không thể trả lời bình luận đã bị xóa.",
            )

    comment = Comment(
        article_id=article_id,
        user_id=current_user.id,
        parent_id=payload.parent_id,
        content=payload.content,
        is_deleted=False,
    )
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return _serialize_comment(comment, current_user).model_dump(mode="json")


def delete_comment(
    db: Session, *, current_user: User, comment_id: int
) -> dict:
    comment = db.execute(
        select(Comment).where(Comment.id == comment_id).with_for_update()
    ).scalar_one_or_none()
    if comment is None:
        raise NotFoundError(code="COMMENT_NOT_FOUND", message="Không tìm thấy bình luận.")

    if comment.user_id != current_user.id and current_user.role != "ADMIN":
        raise ForbiddenError(
            code="FORBIDDEN", message="Bạn không có quyền xóa bình luận này."
        )

    comment.is_deleted = True
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return CommentDeleteResult(id=comment.id, is_deleted=comment.is_deleted).model_dump(mode="json")


def cast_vote(
    db: Session, *, current_user: User, article_id: int, value: int
) -> dict:
    _require_public_article(db, article_id)

    for attempt in range(2):
        existing = db.execute(
            select(Vote)
            .where(Vote.user_id == current_user.id, Vote.article_id == article_id)
            .with_for_update()
        ).scalar_one_or_none()

        try:
            if value == 0:
                if existing is not None:
                    db.delete(existing)
            elif existing is not None:
                if existing.value != value:
                    existing.value = value
                    db.add(existing)
            else:
                db.add(Vote(user_id=current_user.id, article_id=article_id, value=value))

            db.flush()
            score = int(
                db.execute(
                    select(func.coalesce(func.sum(Vote.value), 0)).where(
                        Vote.article_id == article_id
                    )
                ).scalar_one()
            )
            db.commit()
            return VoteResult(
                article_id=article_id,
                user_vote=value,  # type: ignore[arg-type]
                vote_score=score,
            ).model_dump(mode="json")
        except IntegrityError:
            db.rollback()
            if attempt == 1:
                raise

    raise RuntimeError("Unreachable vote retry path")


def set_bookmark(
    db: Session, *, current_user: User, article_id: int, saved: bool
) -> dict:
    if saved:
        _require_public_article(db, article_id)
        existing = db.execute(
            select(Bookmark).where(
                Bookmark.user_id == current_user.id,
                Bookmark.article_id == article_id,
            )
        ).scalar_one_or_none()
        if existing is None:
            db.add(Bookmark(user_id=current_user.id, article_id=article_id))
            try:
                db.commit()
            except IntegrityError:
                db.rollback()
        return BookmarkResult(article_id=article_id, saved=True).model_dump(mode="json")

    existing = db.execute(
        select(Bookmark).where(
            Bookmark.user_id == current_user.id,
            Bookmark.article_id == article_id,
        )
    ).scalar_one_or_none()
    if existing is not None:
        db.delete(existing)
        db.commit()
    return BookmarkResult(article_id=article_id, saved=False).model_dump(mode="json")


def list_my_bookmarks(
    db: Session, *, current_user: User, page: int = 1, page_size: int = 10
) -> tuple[list[dict], int]:
    total_items = int(
        db.execute(
            select(func.count())
            .select_from(Bookmark)
            .where(Bookmark.user_id == current_user.id)
        ).scalar_one()
    )
    offset = (page - 1) * page_size
    bookmarks = (
        db.execute(
            select(Bookmark)
            .where(Bookmark.user_id == current_user.id)
            .order_by(Bookmark.created_at.desc(), Bookmark.id.desc())
            .offset(offset)
            .limit(page_size)
        )
        .scalars()
        .all()
    )

    article_ids = [b.article_id for b in bookmarks]
    public_map = {}
    if article_ids:
        rows = db.execute(
            select(Article, User)
            .join(User, User.id == Article.author_id)
            .where(Article.id.in_(article_ids), public_article_filter())
        ).all()
        summaries = build_article_summaries(db, [(a, u) for a, u in rows])
        public_map = {s.id: s for s in summaries}

    items = [
        BookmarkListItem(
            id=b.id,
            article_id=b.article_id,
            created_at=b.created_at,
            article=public_map.get(b.article_id),
        ).model_dump(mode="json")
        for b in bookmarks
    ]
    return items, total_items
