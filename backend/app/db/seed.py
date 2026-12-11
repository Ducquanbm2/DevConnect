from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models import Article, ArticleTag, Comment, Series, SeriesArticle, Tag, User


def _get_or_create_user(
    db: Session,
    *,
    email: str,
    username: str,
    password: str,
    full_name: str,
    bio: str,
    role: str = "USER",
    is_active: bool = True,
) -> User:
    email_norm = email.strip().lower()
    user = db.execute(select(User).where(func.lower(User.email) == email_norm)).scalar_one_or_none()
    if user is None:
        user = User(
            email=email_norm,
            username=username,
            password_hash=hash_password(password),
            full_name=full_name,
            bio=bio,
            role=role,
            is_active=is_active,
        )
        db.add(user)
        db.flush()
    return user


def _get_or_create_tag(
    db: Session,
    *,
    name: str,
    slug: str,
    description: str,
    color_hex: str,
) -> Tag:
    normalized = name.strip().lower()
    tag = db.execute(select(Tag).where(Tag.normalized_name == normalized)).scalar_one_or_none()
    if tag is None:
        tag = Tag(
            name=name.strip(),
            normalized_name=normalized,
            slug=slug,
            description=description,
            color_hex=color_hex,
        )
        db.add(tag)
        db.flush()
    return tag


def _get_or_create_article(
    db: Session,
    *,
    author_id: int,
    title: str,
    slug: str,
    summary: str,
    content_markdown: str,
    status: str,
    is_hidden: bool = False,
    published_at: datetime | None = None,
    deleted_at: datetime | None = None,
    tags: list[Tag] | None = None,
) -> Article:
    article = db.execute(select(Article).where(Article.slug == slug)).scalar_one_or_none()
    if article is None:
        article = Article(
            author_id=author_id,
            title=title,
            slug=slug,
            summary=summary,
            content_markdown=content_markdown,
            status=status,
            is_hidden=is_hidden,
            published_at=published_at,
            deleted_at=deleted_at,
        )
        db.add(article)
        db.flush()
        for tag in tags or []:
            db.add(ArticleTag(article_id=article.id, tag_id=tag.id))
        db.flush()
    return article


def run_seed(db: Session) -> dict[str, int]:
    """Idempotent seed for development and test environments only (D01-12)."""
    if settings.ENVIRONMENT not in {"development", "test"}:
        raise RuntimeError("Seed chỉ được phép chạy trong môi trường development hoặc test.")

    admin_password = settings.ADMIN_SEED_PASSWORD or "AdminPass123!"
    now = datetime.now(UTC)

    admin = _get_or_create_user(
        db,
        email="admin@devconnect.vn",
        username="admin",
        password=admin_password,
        full_name="Quản trị viên DevConnect",
        bio="Tài khoản quản trị nội dung và danh mục Tag.",
        role="ADMIN",
        is_active=True,
    )
    user_a = _get_or_create_user(
        db,
        email="usera@devconnect.vn",
        username="usera",
        password="Password123!",
        full_name="Nguyễn Văn A",
        bio="Kỹ sư Backend Python & FastAPI.",
        role="USER",
        is_active=True,
    )
    user_b = _get_or_create_user(
        db,
        email="userb@devconnect.vn",
        username="userb",
        password="Password123!",
        full_name="Trần Thị B",
        bio="Frontend Developer yêu thích Next.js và TypeScript.",
        role="USER",
        is_active=True,
    )
    _get_or_create_user(
        db,
        email="inactive@devconnect.vn",
        username="inactive_user",
        password="Password123!",
        full_name="Tài khoản tạm khóa",
        bio="Tài khoản thử nghiệm trạng thái is_active=false.",
        role="USER",
        is_active=False,
    )

    tag_python = _get_or_create_tag(
        db,
        name="Python",
        slug="python",
        description="Ngôn ngữ lập trình Python và hệ sinh thái backend.",
        color_hex="#3B82F6",
    )
    tag_fastapi = _get_or_create_tag(
        db,
        name="FastAPI",
        slug="fastapi",
        description="Framework xây dựng REST API hiệu năng cao với Python.",
        color_hex="#059669",
    )
    tag_nextjs = _get_or_create_tag(
        db,
        name="Next.js",
        slug="nextjs",
        description="React framework cho ứng dụng web hiện đại.",
        color_hex="#0F172A",
    )
    tag_postgres = _get_or_create_tag(
        db,
        name="PostgreSQL",
        slug="postgresql",
        description="Hệ quản trị cơ sở dữ liệu quan hệ mã nguồn mở.",
        color_hex="#2563EB",
    )
    tag_docker = _get_or_create_tag(
        db,
        name="Docker",
        slug="docker",
        description="Đóng gói và triển khai ứng dụng bằng container.",
        color_hex="#0284C7",
    )
    tag_ts = _get_or_create_tag(
        db,
        name="TypeScript",
        slug="typescript",
        description="JavaScript mở rộng với kiểm tra kiểu tĩnh.",
        color_hex="#1D4ED8",
    )

    long_code = (
        "```python\n"
        "from fastapi import FastAPI, Depends\n"
        "from sqlalchemy.orm import Session\n\n"
        "def build_query(session: Session, filter_status: str = 'PUBLISHED', "
        "include_archived: bool = False, sort_order: str = 'published_at_desc'):\n"
        "    return {'status': filter_status, 'archived': include_archived, 'sort': sort_order}\n"
        "```\n"
    )

    pub_1 = _get_or_create_article(
        db,
        author_id=user_a.id,
        title="Kiến trúc 3 tầng với FastAPI và PostgreSQL 15",
        slug="kien-truc-3-tang-voi-fastapi-va-postgresql-15",
        summary="Hướng dẫn tách Router, Service và Model chuẩn sạch trong FastAPI.",
        content_markdown=(
            "# Kiến trúc 3 tầng chuẩn mực\n\n"
            "Bài viết trình bày cách tách `endpoints`, `services` và `models`.\n\n"
            "| Tầng | Trách nhiệm | Ghi chú |\n"
            "|---|---|---|\n"
            "| Router | Parse HTTP & Schema | Không viết SQL |\n"
            "| Service | Business Rules | Transaction boundary |\n\n"
            + long_code
        ),
        status="PUBLISHED",
        published_at=now - timedelta(days=3),
        tags=[tag_python, tag_fastapi, tag_postgres],
    )
    pub_2 = _get_or_create_article(
        db,
        author_id=user_a.id,
        title="Quản lý Migration với Alembic trong dự án thực tế",
        slug="quan-ly-migration-voi-alembic-trong-du-an-thuc-te",
        summary="Cách viết upgrade và downgrade an toàn cho ràng buộc PostgreSQL.",
        content_markdown=(
            "# Alembic Migration\n\n"
            "Mọi thay đổi schema đều phải đi qua Alembic revision có thể rollback.\n\n"
            "```bash\nalembic upgrade head\n```\n"
        ),
        status="PUBLISHED",
        published_at=now - timedelta(days=2),
        tags=[tag_python, tag_postgres, tag_docker],
    )
    pub_3 = _get_or_create_article(
        db,
        author_id=user_b.id,
        title="Xây dựng giao diện đáp ứng với Next.js 16 và TailwindCSS",
        slug="xay-dung-giao-dien-dap-ung-voi-nextjs-16-va-tailwindcss",
        summary="Thiết kế bố cục 375px, 768px và 1440px không tràn ngang.",
        content_markdown=(
            "# Responsive UI với Next.js 16\n\n"
            "Đảm bảo trải nghiệm mượt mà trên Mobile, Tablet và Desktop.\n\n"
            "```typescript\n"
            "export const breakpoints = { mobile: 375, tablet: 768, desktop: 1440 } as const;\n"
            "```\n"
        ),
        status="PUBLISHED",
        published_at=now - timedelta(days=1),
        tags=[tag_nextjs, tag_ts],
    )
    _get_or_create_article(
        db,
        author_id=user_a.id,
        title="Bài viết thử nghiệm tương tác Vote và Bookmark",
        slug="bai-viet-thu-nghiem-tuong-tac-vote-va-bookmark",
        summary="Bài viết công khai dùng cho kịch bản kiểm thử tương tác cơ bản.",
        content_markdown=(
            "# Bài kiểm thử tương tác\n\n"
            "Nội dung bài công khai dùng để kiểm tra Vote và Bookmark."
        ),
        status="PUBLISHED",
        published_at=now - timedelta(hours=6),
        tags=[tag_fastapi],
    )
    _get_or_create_article(
        db,
        author_id=user_a.id,
        title="Bản nháp riêng tư của User A",
        slug="ban-nhap-rieng-tu-cua-user-a",
        summary="Nội dung đang soạn thảo chưa công khai.",
        content_markdown="# Draft bí mật\n\nChỉ chủ sở hữu mới được phép xem bản nháp này.",
        status="DRAFT",
        tags=[tag_python],
    )
    _get_or_create_article(
        db,
        author_id=user_b.id,
        title="Bài viết đã bị ẩn bởi kiểm duyệt",
        slug="bai-viet-da-bi-an-boi-kiem-duyet",
        summary="Bài vi phạm đã bị Admin ẩn khỏi trang công khai.",
        content_markdown="# Bài bị ẩn\n\nBài viết này đang ở trạng thái is_hidden=true.",
        status="PUBLISHED",
        is_hidden=True,
        published_at=now - timedelta(days=4),
        tags=[tag_docker],
    )
    _get_or_create_article(
        db,
        author_id=user_b.id,
        title="Bài viết đã xóa mềm",
        slug="bai-viet-da-xoa-mem",
        summary="Bài đã bị xóa mềm bằng deleted_at.",
        content_markdown="# Bài đã xóa\n\nKhông thể truy cập qua API công khai.",
        status="PUBLISHED",
        published_at=now - timedelta(days=5),
        deleted_at=now - timedelta(hours=12),
        tags=[tag_ts],
    )

    series = db.execute(
        select(Series).where(Series.slug == "lo-trinh-backend-fastapi-chuan-3-tang")
    ).scalar_one_or_none()
    if series is None:
        series = Series(
            author_id=user_a.id,
            title="Lộ trình Backend FastAPI chuẩn 3 tầng",
            slug="lo-trinh-backend-fastapi-chuan-3-tang",
            description="Chuỗi bài hướng dẫn kiến trúc phân lớp và quản trị CSDL với FastAPI.",
        )
        db.add(series)
        db.flush()
        db.add(SeriesArticle(series_id=series.id, article_id=pub_1.id, position=1))
        db.add(SeriesArticle(series_id=series.id, article_id=pub_2.id, position=2))
        db.flush()

    existing_comment = db.execute(
        select(Comment).where(Comment.article_id == pub_1.id)
    ).first()
    if existing_comment is None:
        root = Comment(
            article_id=pub_1.id,
            user_id=user_b.id,
            parent_id=None,
            content="Bài viết giải thích rất rõ ràng phần tách tầng Service và Router!",
        )
        db.add(root)
        db.flush()
        reply = Comment(
            article_id=pub_1.id,
            user_id=user_a.id,
            parent_id=root.id,
            content="Cảm ơn bạn đã góp ý, mình sẽ bổ sung thêm ví dụ transaction ở phần sau.",
        )
        db.add(reply)

    db.commit()
    return {
        "admin_id": admin.id,
        "user_a_id": user_a.id,
        "user_b_id": user_b.id,
        "pub_1_id": pub_1.id,
        "pub_3_id": pub_3.id,
    }


if __name__ == "__main__":
    with SessionLocal() as session:
        summary = run_seed(session)
        print("Seed completed:", summary)
