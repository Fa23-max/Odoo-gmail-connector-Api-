from pydantic import BaseModel, EmailStr, Field


class SendEmailRequest(BaseModel):
    odoo_user_email: EmailStr
    to: EmailStr
    subject: str = Field(min_length=1)
    body_html: str = Field(min_length=1)
    attachments: list[str] = Field(default_factory=list)


class SendEmailResponse(BaseModel):
    gmail_message_id: str
    status: str = "queued"
