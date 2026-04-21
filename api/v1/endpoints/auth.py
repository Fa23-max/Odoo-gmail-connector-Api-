from fastapi import APIRouter, HTTPException, Query, status
from fastapi.responses import RedirectResponse

from app.schemas.auth import GmailCallbackResponse, GmailLoginResponse
from app.services.gmail_auth import GmailAuthService
from app.services.gmail_watch import GmailWatchService
from app.services.token_store import get_token_store


router = APIRouter(prefix="/gmail")


@router.get("/login")
async def gmail_login(odoo_user_id: str | None = Query(default=None)) -> RedirectResponse:
    service = GmailAuthService()
    authorization_url, _ = service.get_authorization_url(odoo_user_id=odoo_user_id)
    return RedirectResponse(url=authorization_url, status_code=status.HTTP_307_TEMPORARY_REDIRECT)


@router.get("/login/url", response_model=GmailLoginResponse)
async def gmail_login_url(odoo_user_id: str | None = Query(default=None)) -> GmailLoginResponse:
    service = GmailAuthService()
    authorization_url, state = service.get_authorization_url(odoo_user_id=odoo_user_id)
    return GmailLoginResponse(authorization_url=authorization_url, state=state)


@router.get("/callback", response_model=GmailCallbackResponse)
async def gmail_callback(code: str, state: str) -> GmailCallbackResponse:
    service = GmailAuthService()
    try:
        token_payload = service.exchange_code_for_token(code=code, state=state)
        credentials = service.refresh_access_token(token_payload["email_address"])
        watch_response = GmailWatchService().start_watch(credentials)
        watch_history_id = watch_response.get("historyId")
        if watch_history_id:
            get_token_store().update_token(
                token_payload["email_address"],
                {"history_id": str(watch_history_id), "watch_response": watch_response},
            )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    return GmailCallbackResponse(
        email_address=token_payload["email_address"],
        odoo_user_id=token_payload.get("odoo_user_id"),
        message="Gmail account connected and watch subscription started",
    )
