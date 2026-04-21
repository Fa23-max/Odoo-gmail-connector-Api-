import secrets
from email.utils import parseaddr

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow

from app.core.config import Settings, get_settings
from app.services.token_store import BaseTokenStore, get_token_store


class GmailAuthService:
    def __init__(
        self,
        settings: Settings | None = None,
        token_store: BaseTokenStore | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.token_store = token_store or get_token_store(self.settings)

    def _build_flow(self, state: str | None = None) -> Flow:
        client_config = {
            "web": {
                "client_id": self.settings.google_client_id,
                "project_id": self.settings.google_project_id,
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
                "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
                "client_secret": self.settings.google_client_secret,
                "redirect_uris": [self.settings.google_oauth_redirect_uri],
            }
        }
        return Flow.from_client_config(
            client_config=client_config,
            scopes=self.settings.google_scopes,
            state=state,
            redirect_uri=self.settings.google_oauth_redirect_uri,
        )

    def get_authorization_url(self, odoo_user_id: str | None = None) -> tuple[str, str]:
        state = secrets.token_urlsafe(32)
        self.token_store.save_state(state, {"odoo_user_id": odoo_user_id})
        flow = self._build_flow(state=state)
        authorization_url, _ = flow.authorization_url(
            access_type="offline",
            include_granted_scopes="true",
            prompt="consent",
        )
        return authorization_url, state

    def exchange_code_for_token(self, code: str, state: str) -> dict:
        state_payload = self.token_store.pop_state(state)
        if state_payload is None:
            raise ValueError("OAuth state is invalid or expired")

        flow = self._build_flow(state=state)
        flow.fetch_token(code=code)
        credentials = flow.credentials
        gmail_profile = self.get_gmail_profile(credentials)
        email_address = gmail_profile["emailAddress"]
        existing_payload = self.token_store.get_token(email_address) or {}
        refresh_token = credentials.refresh_token or existing_payload.get("refresh_token")
        if not refresh_token:
            raise ValueError("Google did not return a refresh token")

        token_payload = {
            "email_address": email_address,
            "odoo_user_id": state_payload.get("odoo_user_id"),
            "refresh_token": refresh_token,
            "token": credentials.token,
            "token_uri": credentials.token_uri,
            "client_id": credentials.client_id,
            "client_secret": credentials.client_secret,
            "scopes": credentials.scopes,
            "history_id": gmail_profile.get("historyId"),
        }
        self.token_store.save_token(email_address, token_payload)
        return token_payload

    def refresh_access_token(self, email_address: str) -> Credentials:
        token_payload = self.token_store.get_token(email_address)
        if token_payload is None:
            raise ValueError(f"No refresh token found for {email_address}")

        credentials = Credentials(
            token=token_payload.get("token"),
            refresh_token=token_payload["refresh_token"],
            token_uri=token_payload["token_uri"],
            client_id=token_payload["client_id"],
            client_secret=token_payload["client_secret"],
            scopes=token_payload.get("scopes") or self.settings.google_scopes,
        )
        if not credentials.valid or credentials.expired:
            credentials.refresh(Request())
            token_payload["token"] = credentials.token
            self.token_store.save_token(email_address, token_payload)
        return credentials

    def get_gmail_profile(self, credentials: Credentials) -> dict:
        from googleapiclient.discovery import build

        service = build("gmail", "v1", credentials=credentials, cache_discovery=False)
        return service.users().getProfile(userId="me").execute()

    @staticmethod
    def extract_sender_email(headers: list[dict]) -> str | None:
        sender_value = next(
            (header["value"] for header in headers if header["name"].lower() == "from"),
            None,
        )
        if sender_value is None:
            return None
        return parseaddr(sender_value)[1] or None
