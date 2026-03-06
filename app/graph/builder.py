"""
Graph Builder — constructs the LangGraph StateGraph.

ARCHITECTURE FIX (Phase 5):
  The old graph used set_entry_point("greeting"), which meant EVERY
  API call always started at the greeting node — even if the session
  was in the middle of content_retrieval or assessment generation.

  The fix: a thin "router" node as the entry point that reads
  state["phase"] and dispatches to the correct handler node.
  Each handler runs one step and exits (→ END), and the API
  persists state between calls via session_manager.
"""

from langgraph.graph import StateGraph, END

from app.models.state import ConversationState
from app.graph.nodes import (
    greeting_node,
    topic_analysis_node,
    lo_selection_node,
    content_retrieval_node,
    refine_content_node,
    generate_assessment_node,
)


# ──────────────────────────────────────────────
# Router node + routing function
# ──────────────────────────────────────────────

def _router_node(state: ConversationState) -> dict:
    """
    Thin pass-through node used as the graph entry point.
    Does NOT modify state — exists so conditional edges can
    route from it to the correct handler based on phase.
    """
    return {}


def _route_from_entry(state: ConversationState) -> str:
    """
    Determine which node to go to based on current phase + teacher input.
    Called as a conditional edge from the router node.
    """
    phase = state.get("phase", "greeting")
    teacher_input = (state.get("teacher_input", "") or "").lower().strip()

    # ── Phase: Greeting ──
    if phase == "greeting":
        assessment_keywords = [
            "assessment", "create", "generate", "test", "quiz",
            "evaluate", "domain", "topic", "subject", "weak",
            "gravity", "solar", "matter", "energy", "force",
            "cell", "ecosystem", "wave", "light", "magnet",
            "chemical", "reaction", "motion", "newton",
            "earth", "space", "moon", "rock", "atmosphere",
            "plant", "animal", "genetics", "electric",
        ]
        if any(kw in teacher_input for kw in assessment_keywords):
            return "topic_analysis"
        return "greeting"

    # ── Phase: Present LOs (teacher saw the LOs, now selecting) ──
    if phase == "present_los":
        return "lo_selection"

    # ── Phase: LO Selection (teacher confirmed, retrieve content) ──
    if phase == "lo_selection":
        if state.get("selected_los"):
            return "content_retrieval"
        return "lo_selection"

    # ── Phase: Show Content (teacher reviewing summaries) ──
    if phase == "show_content":
        approve_words = [
            "approve", "good", "ok", "yes", "generate", "create",
            "looks good", "satisfied", "proceed", "go ahead",
            "perfect", "fine", "great", "agreed", "let's go",
        ]
        reject_words = [
            "reject", "remove", "change", "don't want", "not good",
            "replace", "different", "wrong", "no", "exclude",
            "not relevant", "bad", "redo",
        ]

        if any(w in teacher_input for w in approve_words):
            return "generate_assessment"
        if any(w in teacher_input for w in reject_words):
            return "refine_content"
        return "refine_content"

    # ── Phase: Refine Content (loop back to content retrieval) ──
    if phase == "refine_content":
        return "content_retrieval"

    # ── Phase: Completed ──
    if phase == "completed":
        return END

    # Default fallback
    return "greeting"


# ──────────────────────────────────────────────
# Build and compile the graph
# ──────────────────────────────────────────────

def build_graph() -> StateGraph:
    """
    Build and compile the assessment agent conversation graph.

    Architecture:
        router → (conditional) → greeting / topic_analysis / lo_selection /
                                  content_retrieval / refine_content /
                                  generate_assessment → END

    Every invocation starts at "router", which reads the phase from state
    and routes to the correct handler node. Each handler node returns
    to END (one step per API call), and the updated state is saved
    in the session for the next request.
    """
    graph = StateGraph(ConversationState)

    # ── Add Nodes ──
    graph.add_node("router", _router_node)
    graph.add_node("greeting", greeting_node)
    graph.add_node("topic_analysis", topic_analysis_node)
    graph.add_node("lo_selection", lo_selection_node)
    graph.add_node("content_retrieval", content_retrieval_node)
    graph.add_node("refine_content", refine_content_node)
    graph.add_node("generate_assessment", generate_assessment_node)

    # ── Entry point is always the router ──
    graph.set_entry_point("router")

    # ── Router routes to the correct node based on phase ──
    graph.add_conditional_edges(
        "router",
        _route_from_entry,
        {
            "greeting": "greeting",
            "topic_analysis": "topic_analysis",
            "lo_selection": "lo_selection",
            "content_retrieval": "content_retrieval",
            "refine_content": "refine_content",
            "generate_assessment": "generate_assessment",
            END: END,
        },
    )

    # ── All handler nodes end after one step ──
    graph.add_edge("greeting", END)
    graph.add_edge("topic_analysis", END)
    graph.add_edge("lo_selection", END)
    graph.add_edge("content_retrieval", END)
    graph.add_edge("refine_content", END)
    graph.add_edge("generate_assessment", END)

    return graph.compile()


# Singleton compiled graph
assessment_graph = build_graph()