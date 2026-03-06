"""
LLM & Embeddings — Single source of truth for all AI model access.

Provides:
  1. get_llm()        → Returns a ChatGroq instance (for direct LangChain use)
  2. get_embeddings() → Returns HuggingFace embeddings (for ChromaDB)
  3. LLMService       → High-level wrapper with chat history support + retry logic
"""

import time
from langchain_groq import ChatGroq
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage

from app.config import settings


# ─────────────────────────────────────────────
# 1. RAW LLM INSTANCES (for LangChain pipelines)
# ─────────────────────────────────────────────

def get_llm(model: str = "primary", temperature: float = 0.3) -> ChatGroq:
    """
    Returns a configured ChatGroq LLM instance.

    Args:
        model: "primary" → llama-3.3-70b-versatile (powerful, for reasoning)
               "fast"    → llama-3.1-8b-instant (quick, for simple tasks)
        temperature: Controls randomness (0.3 = structured, 0.7 = creative)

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


# ─────────────────────────────────────────────
# 2. EMBEDDINGS (for ChromaDB vector search)
# ─────────────────────────────────────────────

def get_embeddings() -> HuggingFaceEmbeddings:
    """
    Returns a HuggingFace embedding model instance.

    Uses 'all-MiniLM-L6-v2':
    - Runs 100% locally (no API calls, no cost)
    - 384-dimensional vectors
    - ~80MB model, downloaded once and cached

    Returns:
        HuggingFaceEmbeddings instance ready to use.
    """
    return HuggingFaceEmbeddings(
        model_name=settings.EMBEDDING_MODEL,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )


# ─────────────────────────────────────────────
# 3. LLM SERVICE (high-level wrapper for graph nodes)
# ─────────────────────────────────────────────

class LLMService:
    """
    High-level wrapper around Groq LLM for the assessment agent.
    Supports system prompts + chat history for stateful conversations.
    Includes retry logic for Groq rate limits with fallback to fast model.
    """

    MAX_RETRIES = 3
    RETRY_DELAY = 2  # seconds (multiplied by attempt number)

    def __init__(self):
        if not settings.GROQ_API_KEY:
            raise ValueError(
                "GROQ_API_KEY not set. Add it to your .env file."
            )

        # Primary model for main reasoning
        self.llm = get_llm(model="primary", temperature=0.3)
        # Fallback model for when primary is rate-limited
        self.llm_fast = get_llm(model="fast", temperature=0.3)

    def invoke(
        self,
        system_prompt: str,
        user_message: str,
        chat_history: list[dict] | None = None,
    ) -> str:
        """
        Send a prompt to Groq and return the response text.
        Includes retry logic with fallback to faster model on rate limits.

        Parameters
        ----------
        system_prompt : str
            The system instruction that sets the agent's behavior.
        user_message : str
            The current user message.
        chat_history : list[dict], optional
            Previous messages [{"role": "user"|"assistant", "content": "..."}]

        Returns
        -------
        str
            The LLM's response text.
        """
        messages = [SystemMessage(content=system_prompt)]

        # Add conversation history (last 20 messages to stay within context)
        if chat_history:
            recent = chat_history[-20:]
            for msg in recent:
                role = msg.get("role", "")
                content = msg.get("content", "")
                if role == "user":
                    messages.append(HumanMessage(content=content))
                elif role == "assistant":
                    messages.append(AIMessage(content=content))

        messages.append(HumanMessage(content=user_message))

        # Try primary model with retries
        for attempt in range(self.MAX_RETRIES):
            try:
                response = self.llm.invoke(messages)
                return response.content
            except Exception as e:
                error_str = str(e).lower()
                if "rate_limit" in error_str or "429" in error_str:
                    wait_time = self.RETRY_DELAY * (attempt + 1)
                    print(
                        f"[LLM] Rate limited (attempt {attempt + 1}/{self.MAX_RETRIES}). "
                        f"Waiting {wait_time}s..."
                    )
                    time.sleep(wait_time)
                else:
                    print(f"[LLM] Error on primary model: {e}")
                    break  # Non-rate-limit error, skip to fallback

        # Fallback to fast model
        try:
            print("[LLM] Falling back to fast model...")
            response = self.llm_fast.invoke(messages)
            return response.content
        except Exception as e:
            print(f"[LLM] Fast model also failed: {e}")
            return (
                "I'm experiencing some technical difficulties right now. "
                "Please try again in a moment."
            )


# ─────────────────────────────────────────────
# SINGLETON — Import this directly in graph nodes
# ─────────────────────────────────────────────
llm_service = LLMService()