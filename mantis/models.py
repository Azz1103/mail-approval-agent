from typing import Literal

from pydantic import BaseModel, Field


class IncomingMail(BaseModel):
    message_id: str = Field(min_length=1, max_length=120)
    subject: str = Field(min_length=1, max_length=200)
    body: str = Field(min_length=1, max_length=6000)
    fail_once: bool = False


class MailFields(BaseModel):
    case_id: str | None = None
    missing_items: list[str] = Field(default_factory=list)


class Review(BaseModel):
    decision: Literal["approve", "reject"]
    edited_draft: str | None = Field(default=None, min_length=1, max_length=6000)
