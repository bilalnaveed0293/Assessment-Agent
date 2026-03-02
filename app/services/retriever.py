"""
Retriever Service.
Loads book chunks into ChromaDB and provides semantic search.

Uses HuggingFace embeddings (free, local) for vector search
over the pre-chunked textbook content.
"""

import json
import os
from typing import Optional
from langchain_chroma import Chroma
from langchain_core.documents import Document
from app.config import settings
from app.utils.llm import get_embeddings


class RetrieverService:
    """
    Manages book chunk ingestion and semantic retrieval via ChromaDB.
    """

    def __init__(self):
        """Initialize with empty state. Call load() to populate."""
        self.vectorstore: Optional[Chroma] = None
        self.chunks_raw: list[dict] = []
        self._loaded = False

    def load(self) -> None:
        """
        Load chunks into ChromaDB.
        If a persisted ChromaDB already exists, load from disk.
        Otherwise, parse chunks.json and build the vector store.
        """
        embeddings = get_embeddings()
        persist_dir = settings.CHROMA_PERSIST_DIR
        collection_name = settings.CHROMA_COLLECTION_NAME

        # Check if ChromaDB already exists on disk
        if os.path.exists(persist_dir) and os.listdir(persist_dir):
            print(f"[Retriever] Loading existing ChromaDB from: {persist_dir}")
            self.vectorstore = Chroma(
                collection_name=collection_name,
                embedding_function=embeddings,
                persist_directory=persist_dir,
            )
            # Verify it has data
            count = self.vectorstore._collection.count()
            print(f"[Retriever] Loaded {count} chunks from existing ChromaDB")
            if count > 0:
                self._loaded = True
                return

        # Build from chunks.json
        print("[Retriever] Building ChromaDB from chunks.json...")
        self._load_and_index_chunks(embeddings, persist_dir, collection_name)

    def _load_and_index_chunks(
        self,
        embeddings,
        persist_dir: str,
        collection_name: str,
    ) -> None:
        """
        Parse chunks.json and index all chunks into ChromaDB.
        """
        chunks_path = settings.CHUNKS_PATH

        if not os.path.exists(chunks_path):
            print(f"[Retriever] ERROR: chunks.json not found at: {chunks_path}")
            return

        # Load raw chunks
        with open(chunks_path, "r", encoding="utf-8") as f:
            self.chunks_raw = json.load(f)

        print(f"[Retriever] Loaded {len(self.chunks_raw)} chunks from JSON")

        # Convert to LangChain Documents with metadata
        documents = []
        for chunk in self.chunks_raw:
            # Extract useful metadata
            chunk_id = chunk.get("chunkId", "unknown")
            content = chunk.get("content", "")
            page_start = chunk.get("pageSpan", {}).get("pageStart", 0)
            page_end = chunk.get("pageSpan", {}).get("pageEnd", 0)

            # Extract source book from page headers if available
            source_book = ""
            page_headers = chunk.get("pageHeaders", [])
            if page_headers:
                for header in page_headers:
                    text = header.get("text", "")
                    if text and "PM" not in text:  # Skip timestamp headers
                        source_book = text
                        break

            # Skip empty chunks
            if not content.strip():
                continue

            # Clean content: remove excessive whitespace but preserve structure
            cleaned_content = content.strip()

            doc = Document(
                page_content=cleaned_content,
                metadata={
                    "chunk_id": chunk_id,
                    "page_start": page_start,
                    "page_end": page_end,
                    "source_book": source_book,
                },
            )
            documents.append(doc)

        print(f"[Retriever] Indexing {len(documents)} documents into ChromaDB...")

        # Build ChromaDB vector store
        self.vectorstore = Chroma.from_documents(
            documents=documents,
            embedding=embeddings,
            collection_name=collection_name,
            persist_directory=persist_dir,
        )

        self._loaded = True
        print(f"[Retriever] ✅ ChromaDB built and persisted at: {persist_dir}")
        print(f"[Retriever] Total indexed: {len(documents)} chunks")

    def search(
        self,
        query: str,
        k: int = 5,
        filter_metadata: Optional[dict] = None,
    ) -> list[dict]:
        """
        Semantic search over book chunks.

        Args:
            query: Natural language search query.
            k: Number of results to return.
            filter_metadata: Optional ChromaDB metadata filter.

        Returns:
            List of dicts with 'content', 'metadata', and 'score'.
        """
        if not self._loaded or self.vectorstore is None:
            print("[Retriever] WARNING: Vector store not loaded. Call load() first.")
            return []

        # Perform similarity search with scores
        results = self.vectorstore.similarity_search_with_relevance_scores(
            query=query,
            k=k,
        )

        # Format results
        formatted = []
        for doc, score in results:
            formatted.append({
                "content": doc.page_content,
                "metadata": doc.metadata,
                "relevance_score": round(score, 4),
            })

        return formatted

    def search_for_lo(
        self,
        lo_description: str,
        lo_code: str = "",
        k: int = 5,
    ) -> list[dict]:
        """
        Search for chunks relevant to a specific Learning Outcome.

        Builds an enriched query from the LO description and code
        for better semantic matching.

        Args:
            lo_description: The Learning Outcome description text.
            lo_code: Optional LO code (e.g., "6.5.2.1.1").
            k: Number of results to return.

        Returns:
            List of relevant chunks with content, metadata, and scores.
        """
        # Build enriched query
        query = lo_description
        if lo_code:
            query = f"{lo_code}: {query}"

        return self.search(query=query, k=k)


# Singleton instance
retriever_service = RetrieverService()