from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator
from src.traveler_profiles import TRAVELER_PROFILES

MAX_MESSAGE_LENGTH = 2000
MAX_HISTORY_CONTENT_LENGTH = 4000
MAX_HISTORY_MESSAGES = 100
MAX_SUMMARY_LENGTH = 4000
MAX_PROFILE_CODE_LENGTH = 64

Intent = Literal["recommendation", "practical_question", "feedback", "off_topic"]
Language = Literal["fr", "en"]
DEFAULT_LANGUAGE = "fr"


class HistoryMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MAX_HISTORY_CONTENT_LENGTH)
    ]


class ChatRequest(BaseModel):
    # Valid example for the /docs page, whose default "string" values would be rejected.
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "message": "Je cherche une ville calme pour un week-end.",
                    "history": [],
                    "summary": None,
                    "traveler_profile_code": "voyageur_zen",
                    "language": "fr",
                }
            ]
        }
    )

    message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MAX_MESSAGE_LENGTH)]
    history: list[HistoryMessage] = Field(default_factory=list, max_length=MAX_HISTORY_MESSAGES)
    summary: Annotated[str, StringConstraints(strip_whitespace=True, max_length=MAX_SUMMARY_LENGTH)] | None = None
    traveler_profile_code: Annotated[str, StringConstraints(max_length=MAX_PROFILE_CODE_LENGTH)] | None = None
    language: Language = DEFAULT_LANGUAGE

    @field_validator("language", mode="before")
    @classmethod
    def default_empty_language(cls, value):
        if value is None or (isinstance(value, str) and not value.strip()):
            return DEFAULT_LANGUAGE
        return value.strip().lower() if isinstance(value, str) else value

    @field_validator("traveler_profile_code")
    @classmethod
    def known_traveler_profile(cls, value):
        if not value:
            return None
        if value not in TRAVELER_PROFILES:
            raise ValueError("Unknown traveler profile code")
        return value


class ChatResponse(BaseModel):
    reply: str
    intent: Intent | None = None
    summary: str | None = None
    summarized_messages: int = 0
    extracted_preferences: list[str] = Field(default_factory=list)
