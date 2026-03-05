"""
Pydantic request/response models for the API.
"""

from pydantic import BaseModel, Field
from typing import Optional


class AnswerRequest(BaseModel):
    """
    Request body for POST /answer

    The teacher sends their message along with an optional session_id.
    - If session_id is missing or empty → new session is created
    - If session_id is provided → conversation continues from where it left off
    """
    question: str = Field(
        ...,
        description="The teacher's message/question",
        min_length=1,
        examples=["Hello!", "I want to create an assessment about matter and its properties"],
    )
    session_id: Optional[str] = Field(
        default=None,
        description="Session ID for continuing a conversation. Omit for a new session.",
    )


class AnswerResponse(BaseModel):
    """
    Response body from POST /answer

    Returns the agent's response along with session tracking info.
    """
    session_id: str = Field(
        description="Session ID — include this in subsequent requests to continue the conversation"
    )
    response: str = Field(
        description="The agent's response to the teacher"
    )
    phase: str = Field(
        description="Current conversation phase (greeting, topic_analysis, present_los, etc.)"
    )
    session_active: bool = Field(
        default=True,
        description="False when the session has ended (assessment generated)"
    )


class ErrorResponse(BaseModel):
    """Error response model."""
    error: str
    detail: str = ""