from dataclasses import dataclass


@dataclass(frozen=True)
class Email:
    subject: str
    body: str
    to: list[str]
    cc: list[str] | None = None
    attachments: list[str] | None = None
