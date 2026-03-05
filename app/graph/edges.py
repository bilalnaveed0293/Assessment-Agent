"""
Conditional Edges — routing logic that determines which node to execute next.

The router function inspects the current state and teacher input
to decide the next step in the conversation flow.
"""

from app.models.state import ConversationState


def route_conversation(state: ConversationState) -> str:
    """
    Main router: determines the next node based on state and teacher input.

    Returns the name of the next node to execute.
    """
    phase = state.get("phase", "greeting")
    teacher_input = (state.get("teacher_input", "") or "").lower().strip()

    # ── Phase: Greeting ──
    if phase == "greeting":
        # Check if teacher is providing topics/assessment request
        assessment_keywords = [
            "assessment", "create", "generate", "test", "quiz",
            "evaluate", "domain", "topic", "subject", "weak",
            "gravity", "solar", "matter", "energy", "force",
            "cell", "ecosystem", "wave", "light", "magnet",
            "chemical", "reaction", "motion", "newton",
        ]
        if any(kw in teacher_input for kw in assessment_keywords):
            return "topic_analysis"
        return "greeting"

    # ── Phase: Present LOs (after topic analysis) ──
    if phase == "present_los":
        return "lo_selection"

    # ── Phase: LO Selection ──
    if phase == "lo_selection":
        if state.get("selected_los"):
            return "content_retrieval"
        return "lo_selection"

    # ── Phase: Show Content ──
    if phase == "show_content":
        approve_words = ["approve", "good", "ok", "yes", "generate", "create", "looks good", "satisfied", "proceed", "go ahead", "perfect"]
        reject_words = ["reject", "remove", "change", "don't want", "not good", "replace", "different", "wrong", "no", "exclude"]

        if any(w in teacher_input for w in approve_words):
            return "generate_assessment"
        if any(w in teacher_input for w in reject_words):
            return "refine_content"
        # Default: ask for clarification via the greeting/general handler
        return "refine_content"

    # ── Phase: Refine Content ──
    if phase == "refine_content":
        # After refinement, go back to content retrieval
        return "content_retrieval"

    # ── Phase: Completed ──
    if phase == "completed":
        return "completed"

    # Default
    return "greeting"