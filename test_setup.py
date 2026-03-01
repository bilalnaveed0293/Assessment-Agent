"""
Phase 1 Verification Script (Revised).
Tests that all dependencies, config, Groq LLM, and HuggingFace embeddings work.
"""

import sys
import time

print("=" * 60)
print("  PHASE 1 VERIFICATION (Groq + HuggingFace)")
print("=" * 60)

# ─── Test 1: Python version ───
print(f"\n[1/6] Python Version: {sys.version}")
assert sys.version_info >= (3, 10), "Python 3.10+ required!"
print("      ✅ Python version OK")

# ─── Test 2: All imports ───
print("\n[2/6] Testing imports...")
try:
    import langchain
    import langgraph
    import chromadb
    import fastapi
    import openpyxl
    from langchain_groq import ChatGroq
    from langchain_huggingface import HuggingFaceEmbeddings
    from langchain_chroma import Chroma
    print("      ✅ All libraries imported successfully")
except ImportError as e:
    print(f"      ❌ Import failed: {e}")
    print("      Run: pip install langchain langchain-groq langgraph langchain-chroma "
          "chromadb langchain-huggingface sentence-transformers fastapi uvicorn "
          "python-dotenv pydantic openpyxl")
    sys.exit(1)

# ─── Test 3: Config loading ───
print("\n[3/6] Testing config...")
from app.config import settings

assert settings.GROQ_API_KEY != "", (
    "❌ GROQ_API_KEY is empty! Check your .env file.\n"
    "   Get a free key at: https://console.groq.com"
)
print(f"      Groq API Key loaded: {'*' * 10}{settings.GROQ_API_KEY[-4:]}")
print(f"      Primary Model: {settings.LLM_MODEL_PRIMARY}")
print(f"      Fast Model:    {settings.LLM_MODEL_FAST}")
print(f"      Embedding:     {settings.EMBEDDING_MODEL}")
print("      ✅ Config loaded successfully")

# ─── Test 4: Groq LLM initialization ───
print("\n[4/6] Testing Groq LLM initialization...")
from app.utils.llm import get_llm

llm_primary = get_llm(model="primary")
llm_fast = get_llm(model="fast")
print(f"      Primary LLM: {llm_primary.model_name}")
print(f"      Fast LLM:    {llm_fast.model_name}")
print("      ✅ Both LLM instances initialized successfully")

# ─── Test 5: Groq API call ───
print("\n[5/6] Testing Groq API call (sending a simple message)...")
try:
    start = time.time()
    response = llm_fast.invoke("Say 'Phase 1 setup successful!' and nothing else.")
    elapsed = time.time() - start
    print(f"      LLM Response: {response.content}")
    print(f"      Response time: {elapsed:.2f}s")
    print("      ✅ Groq API call successful")
except Exception as e:
    print(f"      ❌ Groq API call failed: {e}")
    print("      Check your GROQ_API_KEY and internet connection.")
    print("      Get a free key at: https://console.groq.com")
    sys.exit(1)

# ─── Test 6: HuggingFace Embeddings ───
print("\n[6/6] Testing HuggingFace Embeddings (may download model on first run)...")
try:
    from app.utils.llm import get_embeddings

    start = time.time()
    embeddings = get_embeddings()

    # Test with a sample text
    test_text = "The properties of matter include mass, volume, and density."
    vector = embeddings.embed_query(test_text)
    elapsed = time.time() - start

    print(f"      Model: {settings.EMBEDDING_MODEL}")
    print(f"      Vector dimensions: {len(vector)}")
    print(f"      Sample vector (first 5): {vector[:5]}")
    print(f"      Load + embed time: {elapsed:.2f}s")
    assert len(vector) == 384, f"Expected 384 dimensions, got {len(vector)}"
    print("      ✅ HuggingFace Embeddings working perfectly")
except Exception as e:
    print(f"      ❌ Embeddings failed: {e}")
    print("      Try: pip install --upgrade sentence-transformers torch")
    sys.exit(1)

# ─── Summary ───
print("\n" + "=" * 60)
print("  ✅ ALL PHASE 1 CHECKS PASSED!")
print("  ")
print("  Your environment is ready:")
print(f"  • LLM:        Groq ({settings.LLM_MODEL_PRIMARY})")
print(f"  • Embeddings: HuggingFace ({settings.EMBEDDING_MODEL})")
print(f"  • Vector DB:  ChromaDB")
print(f"  • Backend:    FastAPI")
print(f"  • Workflow:   LangGraph")
print("  ")
print("  All FREE — no API costs for development!")
print("=" * 60)