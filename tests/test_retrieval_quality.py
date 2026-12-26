
import pytest

from retriever import KnowledgeRetriever


@pytest.fixture(scope="module")
def retriever():
    return KnowledgeRetriever(top_k=3)


TEST_CASES = [
    ("Python cannot import pandas", "PY_001"),
    ("Module is not installed", "PY_001"),
    ("Application cannot locate config.json", "PY_003"),
    ("Database server is unreachable", "DB_002"),
    ("PostgreSQL connection was refused", "DB_002"),
    ("SECRET_KEY is missing from environment", "CFG_001"),
    ("Environment variable is undefined", "CFG_001"),
    ("API connection timed out", "DB_001"),
]


@pytest.mark.parametrize("query, expected_id", TEST_CASES)
def test_expected_document_appears_in_top_three(
    retriever, query, expected_id
):
    response = retriever.search(query)

    retrieved_ids = [
        item["id"]
        for item in response["ranked_results"]
    ]

    assert expected_id in retrieved_ids, (
        f"Expected {expected_id} for query '{query}', "
        f"but retrieved {retrieved_ids}"
    )


def test_retrieval_preserves_metadata_and_source(retriever):
    response = retriever.search("No module named pandas")

    assert response["ranked_results"]

    for result in response["ranked_results"]:
        assert result["id"]
        assert result["title"]
        assert result["category"]
        assert result["source_url"].startswith("https://")
        assert isinstance(result["similarity_score"], float)


def test_unrelated_query_does_not_pass_threshold(retriever):
    response = retriever.search(
        "What is the history of ancient Roman architecture?"
    )

    assert response["sufficient_documentation_found"] is False
    assert response["results"] == []
