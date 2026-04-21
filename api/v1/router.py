from fastapi import APIRouter

from app.api.v1.endpoints import auth, emails, webhook


api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(webhook.router, prefix="/webhook", tags=["webhook"])
api_router.include_router(emails.router, prefix="/emails", tags=["emails"])
