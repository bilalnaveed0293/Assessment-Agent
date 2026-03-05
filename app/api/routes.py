"""
API Routes — the /answer endpoint that drives the entire conversation.

Flow per request:
  1. Receive teacher's message + session_id
  2. Load or create session
  3. Determine which graph node to enter based on phase + input
  4. Invoke the LangGraph
  5. Save updated state
  6. Return response
"""

from fastapi import APIRouter, HTTPException

from app.models.schemas import AnswerRequest, AnswerResponse, ErrorResponse
from app.models.state import ConversationState
from app.services.session import session_manager
from app.services.curriculum import curriculum_service
from app.services.retriever import retriever_service
from app.graph.builder import assessment_graph
from app.graph.edges import route_conversation

router = APIRouter()


@router.post(
    "/answer",
    response_model=AnswerResponse,
    responses={400: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
    summary="Process teacher's message and return agent response",
    description="Send a message to the assessment agent. Include session_id to continue a conversation.",
)
async def answer(request: AnswerRequest):
    """
    Main conversation endpoint.

    The teacher sends a message. The agent:
    1. Identifies the current conversation phase
    2. Processes the message through the appropriate LangGraph node
    3. Returns the response and updated phase
    """
    try:
        # ── Get or create session ──
        if request.session_id and session_manager.session_exists(request.session_id):
            session_id = request.session_id
            state = session_manager.get_session(session_id)
        else:
            session_id = session_manager.create_session()
            state = session_manager.get_session(session_id)

        # ── Check if session is already completed ──
        if state.get("phase") == "completed":
            return AnswerResponse(
                session_id=session_id,
                response="This assessment session is already completed. The generated assessment was:\n\n"
                         + state.get("generated_assessment", "No assessment found."),
                phase="completed",
                session_active=False,
            )

        # ── Set the teacher's input ──
        state["teacher_input"] = request.question

        # ── Determine entry node based on current phase + input ──
        current_phase = state.get("phase", "greeting")
        next_node = route_conversation(state)

        # ── Build the input state for the graph ──
        # We need to invoke the correct node based on routing
        graph_input = ConversationState(
            session_id=session_id,
            phase=current_phase,
            messages=state.get("messages", []),
            teacher_input=request.question,
            assistant_response="",
            identified_domains=state.get("identified_domains", []),
            selected_los=state.get("selected_los", []),
            chunk_summaries=state.get("chunk_summaries", []),
            rejected_los=state.get("rejected_los", []),
            rejection_reason=state.get("rejection_reason", ""),
            approved_content=state.get("approved_content", False),
            assessment_config=state.get("assessment_config", {}),
            generated_assessment=state.get("generated_assessment", ""),
            error="",
        )

        # ── Invoke the graph ──
        # The graph's conditional edges will route to the correct node
        result = assessment_graph.invoke(graph_input)

        # ── Update session with results ──
        session_manager.update_session(session_id, result)

        # ── Determine if session is still active ──
        is_active = result.get("phase") != "completed"

        return AnswerResponse(
            session_id=session_id,
            response=result.get("assistant_response", "I'm sorry, I couldn't process that."),
            phase=result.get("phase", "unknown"),
            session_active=is_active,
        )

    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"Internal error: {str(e)}",
        )


@router.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "active_sessions": session_manager.active_count,
        "curriculum_loaded": curriculum_service._loaded,
        "retriever_loaded": retriever_service._loaded,
    }