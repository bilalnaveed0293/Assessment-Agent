"""
FastAPI Application — Entry Point.

Starts the assessment agent API server.
Loads curriculum data and book chunks on startup.
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.services.curriculum import curriculum_service
from app.services.retriever import retriever_service


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Startup / shutdown lifecycle.
    Loads all data services before the first request.
    """
    print("=" * 60)
    print("  🚀 Starting Assessment Agent API")
    print("=" * 60)

    # ── Load curriculum data ──
    print("\n[Startup] Loading curriculum...")
    curriculum_service.load()

    # ── Load book chunks into ChromaDB ──
    print("\n[Startup] Loading retriever (ChromaDB)...")
    retriever_service.load()

    print("\n" + "=" * 60)
    print("  ✅ All services loaded. API is ready!")
    print(f"  📚 Domains: {len(curriculum_service.get_all_domains())}")
    print(f"  📖 LOs: {len(curriculum_service.all_los)}")
    print(f"  📄 Docs: http://localhost:8000/docs")
    print("=" * 60)

    yield  # ← App runs here, serving requests

    # ── Shutdown ──
    print("\n[Shutdown] Assessment Agent API stopped.")


# ── Create the FastAPI app ──
app = FastAPI(
    title="Assessment Agent API",
    description=(
        "A stateful, conversational AI agent that helps teachers "
        "create curriculum-aligned assessments using LangGraph + Groq."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# ── CORS middleware (allow all for development) ──
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Register routes ──
app.include_router(router)