
import json
from pathlib import Path
from urllib.parse import urlparse


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DOCUMENTS_FILE = PROJECT_ROOT / "knowledge_base" / "documents.json"

REQUIRED_FIELDS = {
    "id",
    "title",
    "category",
    "explanation",
    "common_causes",
    "investigation_steps",
    "source_url",
}


def load_documents():
    with DOCUMENTS_FILE.open("r", encoding="utf-8") as file:
        return json.load(file)


def test_knowledge_base_is_valid_json():
    documents = load_documents()
    assert isinstance(documents, list)


def test_knowledge_base_contains_documents():
    documents = load_documents()
    assert len(documents) >= 15


def test_every_document_has_required_fields():
    documents = load_documents()

    for document in documents:
        assert REQUIRED_FIELDS.issubset(document.keys())


def test_document_ids_are_unique():
    documents = load_documents()
    ids = [document["id"] for document in documents]

    assert len(ids) == len(set(ids))


def test_required_text_fields_are_not_empty():
    documents = load_documents()

    text_fields = [
        "id",
        "title",
        "category",
        "explanation",
        "source_url",
    ]

    for document in documents:
        for field in text_fields:
            assert isinstance(document[field], str)
            assert document[field].strip()


def test_causes_and_steps_are_non_empty_lists():
    documents = load_documents()

    for document in documents:
        assert isinstance(document["common_causes"], list)
        assert len(document["common_causes"]) > 0

        assert isinstance(document["investigation_steps"], list)
        assert len(document["investigation_steps"]) > 0

        assert all(
            isinstance(item, str) and item.strip()
            for item in document["common_causes"]
        )

        assert all(
            isinstance(item, str) and item.strip()
            for item in document["investigation_steps"]
        )


def test_source_urls_are_valid_http_urls():
    documents = load_documents()

    for document in documents:
        parsed_url = urlparse(document["source_url"])

        assert parsed_url.scheme == "https"
        assert parsed_url.netloc
