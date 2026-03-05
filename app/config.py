"""
Application configuration via environment variables.
"""

import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    """Centralized settings loaded from .env"""

    # Groq
    GROQ_API_KEY: str = os.getenv("GROQ_API_KEY")
    GROQ_MODEL: str = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
    GROQ_TEMPERATURE: float = float(os.getenv("GROQ_TEMPERATURE", "0.3"))

    # ChromaDB
    CHROMA_PERSIST_DIR: str = os.getenv("CHROMA_PERSIST_DIR", "./chroma_db")
    EMBEDDING_MODEL: str = os.getenv(
        "EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"
    )
    LLM_MODEL_PRIMARY = "llama-3.3-70b-versatile"
    LLM_MODEL_FAST = "llama-3.1-8b-instant"
    # Data paths
    CHUNKS_PATH: str = os.getenv("CHUNKS_PATH", "./data/chunks.json")
    LO_EXCEL_PATH: str = os.getenv("LO_EXCEL_PATH", "./data/LO.xlsx")
    TEST_LO_EXCEL_PATH: str = os.getenv("TEST_LO_EXCEL_PATH", "./data/test_lo.xlsx")
    CURRICULUM_PATH: str = os.getenv("CURRICULUM_PATH", "./data/curriculum.json")

    # Retriever
    RETRIEVER_TOP_K: int = int(os.getenv("RETRIEVER_TOP_K", "5"))


settings = Settings()