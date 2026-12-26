
import json
from pathlib import Path

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

ROOT_DIR = Path(__file__).resolve().parent

VECTOR_STORE_DIR = ROOT_DIR / "vector_store"
INDEX_PATH = VECTOR_STORE_DIR / "knowledge_base.faiss"
METADATA_PATH = VECTOR_STORE_DIR / "metadata.json"

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

DEFAULT_TOP_K = 3

# Initial threshold only. We will calibrate this using test queries.
DEFAULT_SIMILARITY_THRESHOLD = 0.30


# --------------------------------------------------
# RETRIEVER
# --------------------------------------------------

class KnowledgeRetriever:

    def __init__(
        self,
        top_k=DEFAULT_TOP_K,
        similarity_threshold=DEFAULT_SIMILARITY_THRESHOLD
    ):
        self.top_k = top_k
        self.similarity_threshold = similarity_threshold

        self.model = None
        self.index = None
        self.metadata = None

        self.load_resources()

    # --------------------------------------------------
    # LOAD SAVED RESOURCES
    # --------------------------------------------------

    def load_resources(self):
        """Load the embedding model, FAISS index and metadata."""

        if not INDEX_PATH.exists():
            raise FileNotFoundError(
                f"FAISS index not found: {INDEX_PATH}. "
                "Run build_index.py first."
            )

        if not METADATA_PATH.exists():
            raise FileNotFoundError(
                f"Metadata file not found: {METADATA_PATH}."
            )

        print("Loading embedding model...")
        self.model = SentenceTransformer(MODEL_NAME)

        print("Loading FAISS index...")
        self.index = faiss.read_index(str(INDEX_PATH))

        print("Loading document metadata...")

        with METADATA_PATH.open("r", encoding="utf-8") as file:
            self.metadata = json.load(file)

        if self.index.ntotal != len(self.metadata):
            raise ValueError(
                "FAISS index size does not match metadata count."
            )

        if self.index.ntotal == 0:
            raise ValueError("FAISS index is empty.")

        print("Knowledge retriever ready!")
        print(f"Indexed documents: {self.index.ntotal}")

    # --------------------------------------------------
    # QUERY EMBEDDING
    # --------------------------------------------------

    def encode_query(self, query):
        """Convert the user query into a normalized embedding."""

        if not isinstance(query, str) or not query.strip():
            raise ValueError("Query cannot be empty.")

        embedding = self.model.encode(
            [query.strip()],
            convert_to_numpy=True,
            normalize_embeddings=True
        )

        embedding = np.asarray(
            embedding,
            dtype=np.float32
        )

        if embedding.shape[1] != self.index.d:
            raise ValueError(
                "Query embedding dimension does not match FAISS index."
            )

        return embedding

    # --------------------------------------------------
    # SEARCH
    # --------------------------------------------------

    @staticmethod
    def _category_is_compatible(query, document):
        """
        Apply a conservative metadata guard when the query identifies a
        specific error domain. Semantic similarity alone can confuse
        neighboring topics such as HTTP 500, validation, and authentication.
        """
        query_lower = str(query).lower()
        category = str(document.get("category") or "").strip().lower()

        # Explicit HTTP status codes are highly discriminative.
        if any(token in query_lower for token in ("http 500", "status 500", "returned 500", "error 500")):
            return category == "http server errors"

        if any(token in query_lower for token in ("http 401", "http 403", "status 401", "status 403", "401", "403")):
            return category == "http authentication and authorization"

        if any(token in query_lower for token in (
            "validation error", "request validation", "field required",
            "required field", "payload validation", "schema validation"
        )):
            return category == "api validation"

        # A database label plus connection language should prefer the
        # database-specific guidance over generic network troubleshooting.
        has_database_context = (
            "category: database" in query_lower
            or "database" in query_lower
            or "postgres" in query_lower
            or "mysql" in query_lower
        )
        has_connection_context = any(token in query_lower for token in (
            "connection", "connect", "refused", "timeout", "timed out",
            "retry", "retries"
        ))
        if has_database_context and has_connection_context:
            return category == "database connectivity"

        # For general connection failures, keep general network guidance.
        if any(token in query_lower for token in (
            "category: network", "network connection", "tcp connection"
        )):
            return category == "network connectivity"

        return True

    def search(self, query, top_k=None):
        """Retrieve and evaluate troubleshooting documents."""

        query_embedding = self.encode_query(query)

        k = min(
            top_k if top_k is not None else self.top_k,
            self.index.ntotal
        )

        scores, indices = self.index.search(query_embedding, k)

        ranked_results = []

        for score, idx in zip(scores[0], indices[0]):

            if idx < 0:
                continue

            document = self.metadata[int(idx)]

            result = {
                "id": document["id"],
                "title": document["title"],
                "category": document["category"],
                "explanation": document["explanation"],
                "common_causes": document["common_causes"],
                "investigation_steps": document["investigation_steps"],
                "source_url": document["source_url"],
                "similarity_score": float(score)
            }

            ranked_results.append(result)

        threshold_results = [
            result
            for result in ranked_results
            if result["similarity_score"] >= self.similarity_threshold
        ]

        relevant_results = [
            result
            for result in threshold_results
            if self._category_is_compatible(query, result)
        ]

        return {
            "query": query,
            "ranked_results": ranked_results,
            "results": relevant_results,
            "rejected_results": len(ranked_results) - len(relevant_results),
            "total_matches": len(ranked_results),
            "sufficient_documentation_found": bool(relevant_results)
        }

# --------------------------------------------------
# QUICK MANUAL TEST
# --------------------------------------------------

if __name__ == "__main__":

    retriever = KnowledgeRetriever()

    test_queries = [
        "No module named pandas",
        "File does not exist",
        "Connection refused by database",
        "Missing SECRET_KEY variable"
    ]

    for query in test_queries:

        print("\n" + "=" * 60)
        print("QUERY:", query)
        print("=" * 60)

        output = retriever.search(query)

        if not output["sufficient_documentation_found"]:
            print("No sufficiently relevant documentation found.")
            continue

        for position, result in enumerate(output["results"], start=1):

            print(f"\nRank: {position}")
            print("ID:", result["id"])
            print("Title:", result["title"])
            print("Category:", result["category"])
            print(
                "Similarity:",
                round(result["similarity_score"], 4)
            )
            print("Source:", result["source_url"])

