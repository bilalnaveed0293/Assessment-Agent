"""
Session Manager — in-memory session storage for conversation state.

Each session tracks a complete assessment-creation conversation.
Sessions are identified by a unique session_id.
"""

import uuid
import time
from typing import Optional

from app.models.state import ConversationState


class SessionManager:
    """Manages conversation sessions in memory."""

    def __init__(self):
        self._sessions: dict[str, ConversationState] = {}
        self._timestamps: dict[str, float] = {}

    def create_session(self) -> str:
        """Create a new session and return its ID."""
        session_id = str(uuid.uuid4())
        self._sessions[session_id] = ConversationState(
            session_id=session_id,
            phase="greeting",
            messages=[],
            teacher_input="",
            assistant_response="",
            identified_domains=[],
            selected_los=[],
            chunk_summaries=[],
            rejected_los=[],
            rejection_reason="",
            approved_content=False,
            assessment_config={},
            generated_assessment="",
            error="",
        )
        self._timestamps[session_id] = time.time()
        return session_id

    def get_session(self, session_id: str) -> Optional[ConversationState]:
        """Retrieve a session by ID. Returns None if not found."""
        state = self._sessions.get(session_id)
        if state:
            self._timestamps[session_id] = time.time()
        return state

    def update_session(self, session_id: str, state: ConversationState) -> None:
        """Update session state."""
        self._sessions[session_id] = state
        self._timestamps[session_id] = time.time()

    def delete_session(self, session_id: str) -> None:
        """Remove a session."""
        self._sessions.pop(session_id, None)
        self._timestamps.pop(session_id, None)

    def session_exists(self, session_id: str) -> bool:
        """Check if a session exists."""
        return session_id in self._sessions

    def cleanup_old_sessions(self, max_age_seconds: int = 3600) -> int:
        """Remove sessions older than max_age_seconds. Returns count removed."""
        now = time.time()
        expired = [
            sid
            for sid, ts in self._timestamps.items()
            if now - ts > max_age_seconds
        ]
        for sid in expired:
            self.delete_session(sid)
        return len(expired)

    @property
    def active_count(self) -> int:
        """Number of active sessions."""
        return len(self._sessions)


# Singleton
session_manager = SessionManager()