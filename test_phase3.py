"""
Phase 3 Verification — LangGraph Engine + Groq LLM
Run: python test_phase3.py
"""

import sys
import time

print("=" * 60)
print("  PHASE 3 VERIFICATION — LangGraph + Groq LLM")
print("=" * 60)

# ── Test 1: LLM Service ──
print("\n[1/4] Testing Groq LLM connection...")
try:
    from app.utils.llm import llm_service
    start = time.time()
    response = llm_service.invoke(
        system_prompt="You are a helpful assistant. Reply in one sentence.",
        user_message="Hello, how are you?",
    )
    elapsed = time.time() - start
    print(f"      LLM Response: {response[:100]}...")
    print(f"      Response time: {elapsed:.2f}s")
    print("      ✅ Groq LLM working")
except Exception as e:
    print(f"      ❌ LLM failed: {e}")
    sys.exit(1)

# ── Test 2: Session Manager ──
print("\n[2/4] Testing Session Manager...")
try:
    from app.services.session import session_manager

    sid = session_manager.create_session()
    print(f"      Created session: {sid}")

    state = session_manager.get_session(sid)
    assert state is not None, "Session not found"
    assert state["phase"] == "greeting", f"Wrong phase: {state['phase']}"
    print(f"      Phase: {state['phase']}")
    print(f"      Active sessions: {session_manager.active_count}")

    session_manager.delete_session(sid)
    assert not session_manager.session_exists(sid), "Session not deleted"
    print("      ✅ Session Manager working")
except Exception as e:
    print(f"      ❌ Session Manager failed: {e}")
    sys.exit(1)

# ── Test 3: Graph Build ──
print("\n[3/4] Testing LangGraph compilation...")
try:
    from app.graph.builder import assessment_graph
    print(f"      Graph type: {type(assessment_graph).__name__}")
    print("      ✅ Graph compiled successfully")
except Exception as e:
    print(f"      ❌ Graph build failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# ── Test 4: End-to-End Greeting ──
print("\n[4/4] Testing end-to-end greeting flow...")
try:
    from app.graph.builder import assessment_graph
    from app.models.state import ConversationState

    test_state = ConversationState(
        session_id="test-123",
        phase="greeting",
        messages=[],
        teacher_input="Hello! I'm a science teacher.",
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

    start = time.time()
    result = assessment_graph.invoke(test_state)
    elapsed = time.time() - start

    print(f"      Response preview: {result['assistant_response'][:200]}...")
    print(f"      Messages count: {len(result['messages'])}")
    print(f"      Phase after: {result.get('phase', 'unknown')}")
    print(f"      Time: {elapsed:.2f}s")
    print("      ✅ End-to-end greeting works!")
except Exception as e:
    print(f"      ❌ E2E test failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n" + "=" * 60)
print("  ✅ ALL PHASE 3 TESTS PASSED")
print("=" * 60)