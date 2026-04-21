from fastapi import APIRouter, Depends, HTTPException, status

from app.core.security import verify_api_key
from app.schemas.email import SendEmailRequest, SendEmailResponse
from app.services.gmail_auth import GmailAuthService
from app.services.gmail_client import GmailClient
from app.services.odoo_client import OdooClient


router = APIRouter()


@router.post("/send", response_model=SendEmailResponse, status_code=status.HTTP_202_ACCEPTED)
async def send_email(
    payload: SendEmailRequest,
    _: str = Depends(verify_api_key),
) -> SendEmailResponse:
    odoo_client = OdooClient()
    if not odoo_client.ensure_user_exists(payload.odoo_user_email):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Odoo user email was not found",
        )

    auth_service = GmailAuthService()
    try:
        credentials = auth_service.refresh_access_token(payload.odoo_user_email)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

    gmail_client = GmailClient(credentials)
    result = gmail_client.send_message(
        from_email=payload.odoo_user_email,
        to_email=payload.to,
        subject=payload.subject,
        body_html=payload.body_html,
        attachments=payload.attachments,
    )
    return SendEmailResponse(gmail_message_id=result["id"])
