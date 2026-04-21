from pydantic import BaseModel, EmailStr


class GmailLoginResponse(BaseModel):
    authorization_url: str
    state: str


class GmailCallbackResponse(BaseModel):
    email_address: EmailStr
    odoo_user_id: str | None = None
    message: str
