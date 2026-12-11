from fastapi import APIRouter

from app.api.v1.endpoints import (
    admin,
    articles,
    auth,
    bookmarks,
    comments,
    health,
    series,
    tags,
    uploads,
    users,
    votes,
)

api_router = APIRouter()

# Module 0: Health check (NFR-07)
api_router.include_router(health.router, tags=["Health"])

# Module 1: Auth & Users (US-11)
api_router.include_router(auth.router)
api_router.include_router(users.router)

# Module 2: Articles, Media, Series, Tags, Admin (US-01, 02, 06..10)
api_router.include_router(uploads.router)
api_router.include_router(articles.router)
api_router.include_router(series.router)
api_router.include_router(tags.router)
api_router.include_router(admin.router)

# Module 3: Interactions (US-03, 04, 05)
api_router.include_router(comments.router)
api_router.include_router(votes.router)
api_router.include_router(bookmarks.router)
