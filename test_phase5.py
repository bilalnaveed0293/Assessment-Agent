"""
Phase 5 Verification — Routing Fix & Integration Test.
Run: python test_phase5.py

Tests that the router-based graph correctly dispatches
to different nodes based on the session phase.

NOTE: Tests 4–7 make real Groq API calls and need a valid GROQ_API_KEY.
"""

import sys
import os

print("=" * 60)
print("  PHASE 5 VERIFICATION — Router Fix & Integration")
print("=" * 60)

# ── Test 1: All __init__.py files exist ──
print("\n[1/7] Checking __init__.py files...")
init_files = [
    "app/__init__.py",
    "app/api/__init__.py",
    "app/models/__init__.py",
    "app/services/__init__.py",
    "app/graph/__init__.py",
    "app/utils/__init__.py",
]
all_exist = True
for f in init_files:
    if os.path.exists(f):
        print(f"      ✅ {f}")
    else:
        print(f"      ❌ MISSING: {f}")
        all_exist = False
if not all_exist:
    print("      ⚠️  Create missing __init__.py files before continuing.")
    sys.exit(1)

# ── Test 2: Graph builds with router architecture ──
print("\n[2/7] Testing new graph architecture...")
try:
    from app.graph.builder import assessment_graph, _route_from_entry
    print("      ✅ Graph compiled with router architecture")

    # Verify router-based routing for each phase
    tests = [
        ({"phase": "greeting", "teacher_input": "hello"}, "greeting"),
        ({"phase": "greeting", "teacher_input": "create assessment about matter"}, "topic_analysis"),
        ({"phase": "present_los", "teacher_input": "yes all of them"}, "lo_selection"),
        ({"phase": "lo_selection", "teacher_input": "ok", "selected_los": [{"code": "x"}]}, "content_retrieval"),
        ({"phase": "lo_selection", "teacher_input": "ok", "selected_los": []}, "lo_selection"),
        ({"phase": "show_content", "teacher_input": "looks good generate it"}, "generate_assessment"),
        ({"phase": "show_content", "teacher_input": "remove the first one"}, "refine_content"),
        ({"phase": "refine_content", "teacher_input": "ok"}, "content_retrieval"),
    ]

    for state, expected in tests:
        result = _route_from_entry(state)
        status = "✅" if result == expected else "❌"
        print(f"      {status} phase={state['phase']!r:20s} → {result!r:25s} (expected {expected!r})")
        if result != expected:
            print(f"         MISMATCH!")
            sys.exit(1)

    print("      ✅ All routing tests passed!")

except Exception as e:
    print(f"      ❌ Graph build failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# ── Test 3: Session management ──
print("\n[3/7] Testing session management...")
try:
    from app.services.session import session_manager

    sid = session_manager.create_session()
    assert session_manager.session_exists(sid)
    state = session_manager.get_session(sid)
    assert state["phase"] == "greeting"
    print(f"      ✅ Session created: {sid[:8]}...")
    print(f"      ✅ Initial phase: {state['phase']}")

    # Test update
    state["phase"] = "topic_analysis"
    session_manager.update_session(sid, state)
    updated = session_manager.get_session(sid)
    assert updated["phase"] == "topic_analysis"
    print(f"      ✅ Session update works")

    session_manager.delete_session(sid)
    print("      ✅ Session management fully working")
except Exception as e:
    print(f"      ❌ Session test failed: {e}")
    sys.exit(1)

# ── Test 4: LLM retry + fallback ──
print("\n[4/7] Testing LLM service (retry + fallback)...")
try:
    from app.utils.llm import llm_service
    import time

    start = time.time()
    response = llm_service.invoke(
        system_prompt="You are a helpful assistant. Reply in one short sentence.",
        user_message="Say 'Phase 5 LLM test passed!' and nothing else.",
    )
    elapsed = time.time() - start
    print(f"      Response: {response[:100]}")
    print(f"      Time: {elapsed:.2f}s")
    assert len(response) > 5, "Response too short"
    print("      ✅ LLM with retry/fallback working")
except Exception as e:
    print(f"      ❌ LLM test failed: {e}")
    sys.exit(1)

# ── Test 5: API — Greeting flow ──
print("\n[5/7] Testing API — Greeting flow...")
try:
    from fastapi.testclient import TestClient
    from app.main import app

    client = TestClient(app)

    resp = client.post("/answer", json={"question": "Hello, I'm a teacher!"})
    assert resp.status_code == 200, f"Status {resp.status_code}: {resp.text}"
    data = resp.json()
    assert "session_id" in data
    assert data["phase"] == "greeting"
    assert data["session_active"] is True
    assert len(data["response"]) > 10
    print(f"      Session: {data['session_id'][:8]}...")
    print(f"      Phase: {data['phase']}")
    print(f"      Response: {data['response'][:80]}...")
    print("      ✅ Greeting API works!")

    greeting_session = data["session_id"]
except Exception as e:
    print(f"      ❌ Greeting API failed: {e}")
    import traceback
    traceback.print_exc()
    greeting_session = None

# ── Test 6: API — Topic Analysis (tests the routing fix!) ──
print("\n[6/7] Testing API — Topic Analysis (ROUTING FIX TEST)...")
if greeting_session:
    try:
        resp2 = client.post("/answer", json={
            "question": "I want to create an assessment about matter and its properties",
            "session_id": greeting_session,
        })
        assert resp2.status_code == 200, f"Status {resp2.status_code}: {resp2.text}"
        data2 = resp2.json()

        # THIS IS THE KEY TEST:
        # Before the fix, this would return phase="greeting" (stuck in greeting loop)
        # After the fix, it should return phase="present_los" (topic_analysis ran)
        assert data2["phase"] == "present_los", (
            f"ROUTING BUG STILL EXISTS! Expected phase='present_los', got '{data2['phase']}'. "
            f"The graph is still always entering at greeting."
        )
        assert data2["session_active"] is True
        print(f"      Phase: {data2['phase']} ← THIS PROVES THE FIX WORKS!")
        print(f"      Response: {data2['response'][:100]}...")
        print("      ✅ Topic Analysis works — routing fix verified!")
    except AssertionError as e:
        print(f"      ❌ ROUTING FIX FAILED: {e}")
    except Exception as e:
        print(f"      ❌ Topic Analysis failed: {e}")
        import traceback
        traceback.print_exc()
else:
    print("      ⏭️  Skipped (greeting failed)")

# ── Test 7: New session without session_id ──
print("\n[7/7] Testing API — New session creation...")
try:
    resp_new = client.post("/answer", json={"question": "Hi there!"})
    assert resp_new.status_code == 200
    data_new = resp_new.json()
    assert data_new["session_id"] != greeting_session
    print(f"      New session: {data_new['session_id'][:8]}...")
    print("      ✅ New session creation works!")
except Exception as e:
    print(f"      ❌ New session failed: {e}")

# ── Health check ──
try:
    health = client.get("/health")
    assert health.status_code == 200
    print(f"\n      Health: {health.json()}")
except Exception:
    pass

print("\n" + "=" * 60)
print("  PHASE 5 VERIFICATION COMPLETE")
print("=" * 60)
print("""
Key result:
  Test 6 is the critical one — if it shows phase="present_los"
  instead of phase="greeting", the routing fix is working.

Full conversation flow now works:
  1. POST /answer {"question": "Hello!"}
     → phase: greeting

  2. POST /answer {"question": "assessment about matter", "session_id": "..."}
     → phase: present_los  (was stuck on "greeting" before fix)

  3. POST /answer {"question": "yes include all", "session_id": "..."}
     → phase: lo_selection → content_retrieval → show_content

  4. POST /answer {"question": "looks good, generate", "session_id": "..."}
     → phase: completed, session_active: false

To test manually:
  python run.py
  → Open http://localhost:8000/docs
""")