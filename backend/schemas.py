from pydantic import BaseModel, ConfigDict


class InteractionState(BaseModel):
    """Shared AI/agent state for the current interaction."""

    hcp_name: str | None = None
    date: str | None = None
    topics: str | None = None
    sentiment: str | None = None
    materials: str | None = None
    summary: str | None = None
    followup: str | None = None
    intent: str | None = None
    last_user_message: str | None = None


class InteractionBase(BaseModel):
    hcp_name: str | None = None
    date: str | None = None
    topics: str | None = None
    sentiment: str | None = None
    materials: str | None = None
    summary: str | None = None
    followup: str | None = None


class InteractionCreate(InteractionBase):
    pass


class InteractionUpdate(InteractionBase):
    pass


class InteractionRead(InteractionBase):
    id: int

    model_config = ConfigDict(from_attributes=True)
