from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

from app.core.config import Settings, get_settings


class GmailWatchService:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    def start_watch(self, credentials: Credentials) -> dict:
        service = build("gmail", "v1", credentials=credentials, cache_discovery=False)
        return (
            service.users()
            .watch(
                userId="me",
                body={
                    "topicName": self.settings.google_pubsub_topic,
                    "labelIds": self.settings.watch_label_ids,
                },
            )
            .execute()
        )
