"""
Conversation State — the central data structure flowing through LangGraph.

Every node reads from and writes to this state.
The state captures the full lifecycle of one assessment-creation session.
"""

from __future__ import annotations

import operator
from typing import Annotated, Any, Optional
from typing_extensions import TypedDict


class ConversationState(TypedDict, total=False):
    """
    Typed state for the assessment agent conversation.

    Fields
    ------
    session_id : str
        Unique session identifier.
    phase : str
        Current conversation phase. One of:
        "greeting", "topic_analysis", "present_los",
        "lo_selection", "show_content", "refine_content",
        "generate_assessment", "completed"
    messages : list[dict]
        Full chat history. Each dict has keys: "role" ("user"|"assistant"), "content".
        Uses operator.add so new messages are appended automatically.
    teacher_input : str
        The latest raw input from the teacher.
    assistant_response : str
        The latest response to send back to the teacher.

    # --- Part One fields ---
    identified_domains : list[dict]
        Domains/subdomains/LOs matched from teacher's topic description.
        Each dict: {"domain": str, "subdomain": str, "los": list[dict]}
    selected_los : list[dict]
        LOs the teacher confirmed for assessment.
        Each dict: {"code": str, "description": str, "domain": str, "subdomain": str}

    # --- Part Two fields ---
    chunk_summaries : list[dict]
        Book content summaries per selected LO.
        Each dict: {"lo_code": str, "lo_description": str, "summary": str, "chunks_used": list[str]}
    rejected_los : list[str]
        LO codes rejected by teacher during refinement.
    rejection_reason : str
        Teacher's reason for rejection (used for refinement).
    approved_content : bool
        Whether teacher approved the content summaries.
    assessment_config : dict
        Teacher's preferences for assessment generation.
        e.g. {"question_types": ["mcq", "short"], "exclude_los": [...]}
    generated_assessment : str
        Final markdown-formatted assessment output.
    error : str
        Error message if something went wrong.
    """

    session_id: str
    phase: str
    messages: Annotated[list[dict], operator.add]
    teacher_input: str
    assistant_response: str

    # Part One
    identified_domains: list[dict]
    selected_los: list[dict]

    # Part Two
    chunk_summaries: list[dict]
    rejected_los: list[str]
    rejection_reason: str
    approved_content: bool
    assessment_config: dict
    generated_assessment: str
    error: str