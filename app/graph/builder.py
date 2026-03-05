"""
Graph Builder — constructs the LangGraph StateGraph.

This is the central orchestrator that wires all nodes and edges together.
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
from app.graph.edges import route_conversation


def build_graph() -> StateGraph:
    """
    Build and compile the assessment agent conversation graph.

    Flow:
        greeting → topic_analysis → lo_selection → content_retrieval
        → show_content ↔ refine_content → generate_assessment → END
    """

    graph = StateGraph(ConversationState)

    # ── Add Nodes ──
    graph.add_node("greeting", greeting_node)
    graph.add_node("topic_analysis", topic_analysis_node)
    graph.add_node("lo_selection", lo_selection_node)
    graph.add_node("content_retrieval", content_retrieval_node)
    graph.add_node("refine_content", refine_content_node)
    graph.add_node("generate_assessment", generate_assessment_node)

    # ── Set Entry Point ──
    graph.set_entry_point("greeting")

    # ── Add Conditional Edges ──
    # From greeting: either stay or move to topic analysis
    graph.add_conditional_edges(
        "greeting",
        route_conversation,
        {
            "greeting": END,          # Simple greeting → respond and wait
            "topic_analysis": "topic_analysis",  # Topics detected → analyze
        },
    )

    # After topic analysis: always present LOs (go to selection)
    graph.add_conditional_edges(
        "topic_analysis",
        route_conversation,
        {
            "lo_selection": "lo_selection",
        },
    )

    # After LO selection: retrieve content or re-select
    graph.add_conditional_edges(
        "lo_selection",
        route_conversation,
        {
            "content_retrieval": "content_retrieval",
            "lo_selection": END,      # Needs more input
        },
    )

    # After content retrieval: always show and wait for approval
    graph.add_edge("content_retrieval", END)

    # After refinement: go back to content retrieval
    graph.add_conditional_edges(
        "refine_content",
        route_conversation,
        {
            "content_retrieval": "content_retrieval",
        },
    )

    # After assessment generation: done
    graph.add_edge("generate_assessment", END)

    return graph.compile()


# Singleton compiled graph
assessment_graph = build_graph()