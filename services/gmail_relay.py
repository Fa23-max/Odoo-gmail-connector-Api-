import base64
import json
from typing import Any

from app.services.email_parser import extract_body, extract_subject
from app.services.gmail_auth import GmailAuthService
from app.services.gmail_client import GmailClient
from app.services.odoo_client import OdooClient
from app.services.token_store import get_token_store


class GmailRelayService:
    def __init__(self) -> None:
        self.auth_service = GmailAuthService()
        self.token_store = get_token_store()

    @staticmethod
    def parse_pubsub_message(envelope: dict[str, Any]) -> dict[str, Any]:
        message_data = envelope.get("message", {}).get("data")
        if not message_data:
            raise ValueError("Pub/Sub message.data is required")
        padded = message_data + "=" * (-len(message_data) % 4)
        decoded = base64.b64decode(padded).decode("utf-8")
        return json.loads(decoded)

    def process_inbound_notification(self, envelope: dict[str, Any]) -> None:
        payload = self.parse_pubsub_message(envelope)
        email_address = payload["emailAddress"]
        incoming_history_id = str(payload["historyId"])

        token_payload = self.token_store.get_token(email_address)
        if token_payload is None:
            raise ValueError(f"No token stored for {email_address}")

        previous_history_id = token_payload.get("history_id")
        credentials = self.auth_service.refresh_access_token(email_address)
        gmail_client = GmailClient(credentials)

        start_history_id = previous_history_id or str(max(int(incoming_history_id) - 1, 1))
        history = gmail_client.list_history(start_history_id)

        message_ids: list[str] = []
        for item in history.get("history", []):
            for added in item.get("messagesAdded", []):
                message_id = added.get("message", {}).get("id")
                if message_id:
                    message_ids.append(message_id)

        odoo_client = OdooClient()
        for message_id in dict.fromkeys(message_ids):
            message = gmail_client.get_message(message_id)
            payload = message.get("payload", {})
            headers = payload.get("headers", [])
            subject = extract_subject(headers)
            body = extract_body(payload)
            sender_email = GmailAuthService.extract_sender_email(headers)
            if not sender_email:
                continue

            lead_id = odoo_client.find_lead_by_email(sender_email)
            if lead_id:
                odoo_client.post_message(lead_id, subject, body)
            else:
                lead_id = odoo_client.create_lead(subject, sender_email, body)
                odoo_client.post_message(lead_id, subject, body)

        self.token_store.update_history_id(email_address, incoming_history_id)
