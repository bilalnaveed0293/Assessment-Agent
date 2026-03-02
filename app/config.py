"""
Configuration module.
Loads environment variables from .env file and provides them
as a centralized config object for the entire application.

Uses GROQ as LLM provider (free tier) and HuggingFace for embeddings.
"""

import os
from dotenv import load_dotenv

# Load variables from .env file into the environment
load_dotenv()


class Settings:
    """Application settings loaded from environment variables."""

    # ── Groq LLM ──
    GROQ_API_KEY: str = os.getenv("GROQ_API_KEY")

    # Primary model: powerful, best for reasoning & generation
    LLM_MODEL_PRIMARY: str = os.getenv("LLM_MODEL_PRIMARY", "llama-3.3-70b-versatile")

    # Secondary model: fast, good for simple tasks (greeting, classification)
    LLM_MODEL_FAST: str = os.getenv("LLM_MODEL_FAST", "llama-3.1-8b-instant")

    # ── HuggingFace Embeddings ──
    # This model runs locally — no API key needed, completely free
    EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")

    # ── ChromaDB ──
    CHROMA_PERSIST_DIR: str = os.getenv("CHROMA_PERSIST_DIR", "./chroma_db")
    CHROMA_COLLECTION_NAME: str = os.getenv("CHROMA_COLLECTION_NAME", "book_chunks")

    # ── Data Paths ──
    CURRICULUM_PATH: str = os.getenv("CURRICULUM_PATH", "./data/curriculum.json")
    CHUNKS_PATH: str = os.getenv("CHUNKS_PATH", "./data/chunks.json")
    LO_EXCEL_PATH: str = os.getenv("LO_EXCEL_PATH", "./data/LOs.xlsx")
    TEST_LO_EXCEL_PATH: str = os.getenv("TEST_LO_EXCEL_PATH", "./data/test_lo.xlsx")


# Singleton instance — import this everywhere
settings = Settings()