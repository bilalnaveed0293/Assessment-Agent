"""
LLM initialization utility.
Creates and returns configured Groq LLM instances and HuggingFace embeddings.

Groq provides FREE access to Llama 3 models.
HuggingFace embeddings run locally — zero API cost.
"""

from langchain_groq import ChatGroq
from langchain_huggingface import HuggingFaceEmbeddings
from app.config import settings


def get_llm(model: str = "primary", temperature: float = 0.3) -> ChatGroq:
    """
    Returns a configured ChatGroq LLM instance.

    Args:
        model: Which model to use.
               "primary" → llama-3.3-70b-versatile (powerful, for reasoning)
               "fast"    → llama-3.1-8b-instant (quick, for simple tasks)
        temperature: Controls randomness. Lower = more deterministic.
                     0.3 is good for structured tasks like assessment generation.
                     0.7 is better for creative tasks like greeting responses.

    Returns:
        ChatGroq instance ready to use.
    """
    model_name = (
        settings.LLM_MODEL_PRIMARY if model == "primary"
        else settings.LLM_MODEL_FAST
    )

    return ChatGroq(
        model=model_name,
        api_key=settings.GROQ_API_KEY,
        temperature=temperature,
    )


def get_embeddings() -> HuggingFaceEmbeddings:
    """
    Returns a HuggingFace embedding model instance.

    Uses 'all-MiniLM-L6-v2' by default:
    - Runs 100% locally (no API calls, no cost)
    - 384-dimensional vectors
    - Excellent for semantic search
    - ~80MB model, downloaded once and cached

    Returns:
        HuggingFaceEmbeddings instance ready to use.
    """
    return HuggingFaceEmbeddings(
        model_name=settings.EMBEDDING_MODEL,
        model_kwargs={"device": "cpu"},  # Use "cuda" if you have a GPU
        encode_kwargs={"normalize_embeddings": True},  # Better for cosine similarity
    )