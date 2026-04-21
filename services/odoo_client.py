import xmlrpc.client

from app.core.config import Settings, get_settings


class OdooClient:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.common = xmlrpc.client.ServerProxy(f"{self.settings.odoo_url}/xmlrpc/2/common")
        self.models = xmlrpc.client.ServerProxy(f"{self.settings.odoo_url}/xmlrpc/2/object")
        self.uid = self.common.authenticate(
            self.settings.odoo_db,
            self.settings.odoo_username,
            self.settings.odoo_password,
            {},
        )
        if not self.uid:
            raise ValueError("Unable to authenticate to Odoo")

    def _execute_kw(self, model: str, method: str, args: list, kwargs: dict | None = None):
        return self.models.execute_kw(
            self.settings.odoo_db,
            self.uid,
            self.settings.odoo_password,
            model,
            method,
            args,
            kwargs or {},
        )

    def find_lead_by_email(self, email_from: str) -> int | None:
        lead_ids = self._execute_kw(
            "crm.lead",
            "search",
            [[["email_from", "=", email_from]]],
            {"limit": 1},
        )
        return lead_ids[0] if lead_ids else None

    def create_lead(self, subject: str, email_from: str, body_html: str) -> int:
        return self._execute_kw(
            "crm.lead",
            "create",
            [[{"name": subject, "email_from": email_from, "description": body_html}]],
        )

    def post_message(self, lead_id: int, subject: str, body_html: str) -> None:
        self._execute_kw(
            "crm.lead",
            "message_post",
            [[lead_id]],
            {
                "body": body_html,
                "message_type": "comment",
                "subtype_xmlid": "mail.mt_comment",
                "subject": subject,
            },
        )

    def ensure_user_exists(self, email: str) -> bool:
        user_ids = self._execute_kw(
            "res.users",
            "search",
            [[["email", "=", email]]],
            {"limit": 1},
        )
        return bool(user_ids)
