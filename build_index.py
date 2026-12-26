
import json
from pathlib import Path

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer


# Project paths
ROOT_DIR = Path(__file__).resolve().parent
DOCUMENTS_PATH = ROOT_DIR / "knowledge_base" / "documents.json"
VECTOR_STORE_DIR = ROOT_DIR / "vector_store"

INDEX_PATH = VECTOR_STORE_DIR / "knowledge_base.faiss"
METADATA_PATH = VECTOR_STORE_DIR / "metadata.json"

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


def load_documents():
    """Load troubleshooting documents from JSON."""

    if not DOCUMENTS_PATH.exists():
        raise FileNotFoundError(
            f"Knowledge base not found: {DOCUMENTS_PATH}"
        )

    with DOCUMENTS_PATH.open("r", encoding="utf-8") as file:
        documents = json.load(file)

    if not isinstance(documents, list) or not documents:
        raise ValueError("Knowledge base must contain a non-empty list.")

    ids = [doc["id"] for doc in documents]

    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate document IDs found.")

    return documents


def prepare_document_text(document):
    """Convert a troubleshooting document into searchable text."""

    causes = "\n".join(
        f"- {cause}" for cause in document["common_causes"]
    )

    steps = "\n".join(
        f"- {step}" for step in document["investigation_steps"]
    )

    return (
        f"Title: {document['title']}\n"
        f"Category: {document['category']}\n"
        f"Explanation: {document['explanation']}\n"
        f"Common causes:\n{causes}\n"
        f"Investigation steps:\n{steps}"
    )


def build_index():
    """Generate embeddings and save a searchable FAISS index."""

    VECTOR_STORE_DIR.mkdir(parents=True, exist_ok=True)

    documents = load_documents()

    print(f"Loaded {len(documents)} troubleshooting documents.")

    document_texts = [
        prepare_document_text(document)
        for document in documents
    ]

    print("Loading embedding model...")

    model = SentenceTransformer(MODEL_NAME)

    print("Generating document embeddings...")

    embeddings = model.encode(
        document_texts,
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=True
    )

    embeddings = np.asarray(embeddings, dtype=np.float32)

    if embeddings.ndim != 2:
        raise ValueError("Embeddings must be a 2D array.")

    if not np.isfinite(embeddings).all():
        raise ValueError("Embeddings contain invalid numeric values.")

    dimension = embeddings.shape[1]

    print(f"Embedding shape: {embeddings.shape}")

    # Inner product on normalized vectors gives cosine similarity.
    index = faiss.IndexFlatIP(dimension)

    index.add(embeddings)

    # Preserve original document information and searchable text.
    metadata = []

    for document, text in zip(documents, document_texts):
        metadata.append({
            **document,
            "searchable_text": text
        })

    faiss.write_index(index, str(INDEX_PATH))

    with METADATA_PATH.open("w", encoding="utf-8") as file:
        json.dump(metadata, file, indent=4, ensure_ascii=False)

    print("\nFAISS index created successfully!")
    print(f"Documents indexed: {index.ntotal}")
    print(f"Embedding dimensions: {dimension}")
    print(f"Index saved to: {INDEX_PATH}")
    print(f"Metadata saved to: {METADATA_PATH}")


if __name__ == "__main__":
    build_index()
