"""
Phase 4 Verification — FastAPI API + Bug Fixes
Run: python test_phase4.py
"""

import sys
import time

print("=" * 60)
print("  PHASE 4 VERIFICATION — FastAPI + Bug Fixes")
print("=" * 60)

# ── Test 1: Import check ──
print("\n[1/5] Testing imports...")
try:
    from app.main import app
    from app.api.routes import router
    from app.models.schemas import AnswerRequest, AnswerResponse
    from app.config import settings
    print("      ✅ All imports work")
except Exception as e:
    print(f"      ❌ Import failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# ── Test 2: Config has CHROMA_COLLECTION_NAME ──
print("\n[2/5] Testing config fix...")
try:
    assert hasattr(settings, 'CHROMA_COLLECTION_NAME'), "CHROMA_COLLECTION_NAME missing!"
    print(f"      CHROMA_COLLECTION_NAME: {settings.CHROMA_COLLECTION_NAME}")
    print("      ✅ Config fix verified")
except Exception as e:
    print(f"      ❌ Config fix failed: {e}")
    sys.exit(1)

# ── Test 3: Schema validation ──
print("\n[3/5] Testing Pydantic schemas...")
try:
    req1 = AnswerRequest(question="Hello!")
    assert req1.session_id is None
    print(f"      New session request: question='{req1.question}', session_id={req1.session_id}")

    req2 = AnswerRequest(question="Create assessment about matter", session_id="abc-123")
    assert req2.session_id == "abc-123"
    print(f"      Continue request: session_id={req2.session_id}")

    resp = AnswerResponse(
        session_id="test-123",
        response="Hello teacher!",
        phase="greeting",
        session_active=True,
    )
    print(f"      Response model: phase={resp.phase}, active={resp.session_active}")
    print("      ✅ Schemas valid")
except Exception as e:
    print(f"      ❌ Schema test failed: {e}")
    sys.exit(1)

# ── Test 4: Bug Fix 1 — _match_los_to_input ──
print("\n[4/5] Testing Bug Fix 1 (_match_los_to_input)...")
try:
    from app.services.curriculum import curriculum_service
    from app.graph.nodes import _match_los_to_input

    if not curriculum_service._loaded:
        curriculum_service.load()

    # This would CRASH before the fix (get_curriculum() didn't exist)
    results = _match_los_to_input("I want to assess matter and its properties")
    print(f"      Matched {len(results)} domain groups for 'matter and its properties'")
    for r in results:
        print(f"        📘 {r['domain']} → {r['subdomain']} ({len(r['los'])} LOs)")
    assert len(results) > 0, "Should match at least one domain for 'matter'"
    print("      ✅ Bug Fix 1 verified — no more get_curriculum() crash")
except Exception as e:
    print(f"      ❌ Bug Fix 1 failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# ── Test 5: Bug Fix 2 — retriever returns dicts not Documents ──
print("\n[5/5] Testing Bug Fix 2 (retriever dict access)...")
try:
    from app.services.retriever import retriever_service

    if not retriever_service._loaded:
        retriever_service.load()

    results = retriever_service.search("properties of matter", k=2)
    assert len(results) > 0, "Should find chunks for 'properties of matter'"

    # Verify they're dicts with the right keys (not Document objects)
    first = results[0]
    assert isinstance(first, dict), f"Expected dict, got {type(first)}"
    assert "content" in first, f"Missing 'content' key, got: {list(first.keys())}"
    assert "metadata" in first, f"Missing 'metadata' key"
    print(f"      Result type: {type(first).__name__}")
    print(f"      Keys: {list(first.keys())}")
    print(f"      Content preview: {first['content'][:100]}...")

    # This is exactly how content_retrieval_node now accesses it:
    chunk_text = "\n".join([r["content"] for r in results])
    chunk_ids = [r["metadata"].get("chunk_id", "?") for r in results]
    print(f"      Chunk IDs accessed: {chunk_ids}")
    print("      ✅ Bug Fix 2 verified — dict access works correctly")
except Exception as e:
    print(f"      ❌ Bug Fix 2 failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# ── Summary ──
print("\n" + "=" * 60)
print("  ✅ ALL PHASE 4 CHECKS PASSED!")
print("  ")
print("  To start the server:")
print("  uvicorn app.main:app --reload --port 8000")
print("  ")
print("  Then test:")
print('  curl -X POST http://localhost:8000/answer \\')
print('    -H "Content-Type: application/json" \\')
print('    -d \'{"question": "Hello!"}\'')
print("  ")
print("  Swagger docs: http://localhost:8000/docs")
print("=" * 60)