import base64
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build


class GmailClient:
    def __init__(self, credentials: Credentials) -> None:
        self.service = build("gmail", "v1", credentials=credentials, cache_discovery=False)

    def list_history(self, history_id: str) -> dict:
        return (
            self.service.users()
            .history()
            .list(
                userId="me",
                startHistoryId=history_id,
                historyTypes=["messageAdded"],
            )
            .execute()
        )

    def get_message(self, message_id: str) -> dict:
        return (
            self.service.users()
            .messages()
            .get(userId="me", id=message_id, format="full")
            .execute()
        )

    def send_message(
        self,
        from_email: str,
        to_email: str,
        subject: str,
        body_html: str,
        attachments: list[str],
    ) -> dict:
        message = MIMEMultipart()
        message["to"] = to_email
        message["from"] = from_email
        message["subject"] = subject
        message.attach(MIMEText(body_html, "html"))

        for index, attachment_b64 in enumerate(attachments, start=1):
            part = MIMEApplication(base64.b64decode(attachment_b64))
            part.add_header("Content-Disposition", "attachment", filename=f"attachment-{index}")
            message.attach(part)

        raw = base64.urlsafe_b64encode(message.as_bytes()).decode("utf-8")
        return self.service.users().messages().send(userId="me", body={"raw": raw}).execute()
