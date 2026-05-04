from pydantic import BaseModel, Field


class Text(BaseModel):
    body: str


class Message(BaseModel):
    from_: str = Field(alias="from")
    text: Text

    class Config:
        populate_by_name = True


class Value(BaseModel):
    messages: list[Message]


class Change(BaseModel):
    value: Value


class Entry(BaseModel):
    changes: list[Change]


class WebhookPayload(BaseModel):
    entry: list[Entry]