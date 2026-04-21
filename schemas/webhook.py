from pydantic import BaseModel


class PubSubEnvelope(BaseModel):
    message: dict
    subscription: str | None = None
