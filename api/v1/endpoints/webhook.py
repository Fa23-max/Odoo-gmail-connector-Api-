from fastapi import APIRouter, BackgroundTasks, HTTPException, status

from app.schemas.webhook import PubSubEnvelope
from app.services.gmail_relay import GmailRelayService


router = APIRouter(prefix="/gmail")


@router.post("/inbound", status_code=status.HTTP_200_OK)
async def gmail_inbound_webhook(
    envelope: PubSubEnvelope,
    background_tasks: BackgroundTasks,
) -> dict[str, str]:
    service = GmailRelayService()

    try:
        service.parse_pubsub_message(envelope.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    background_tasks.add_task(service.process_inbound_notification, envelope.model_dump())
    return {"status": "accepted"}
