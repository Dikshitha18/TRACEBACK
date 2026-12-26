
import json
import time
from pathlib import Path

from retriever import KnowledgeRetriever


ROOT_DIR = Path(__file__).resolve().parent
REPORT_PATH = ROOT_DIR / "retrieval_evaluation.json"


TEST_CASES = [
    # ModuleNotFoundError
    {
        "query": "Python cannot import pandas",
        "expected_id": "PY_001"
    },
    {
        "query": "Module is not installed",
        "expected_id": "PY_001"
    },
    {
        "query": "No module named requests",
        "expected_id": "PY_001"
    },

    # ImportError
    {
        "query": "Cannot import name Flask from flask",
        "expected_id": "PY_002"
    },
    {
        "query": "The module exists but the function cannot be imported",
        "expected_id": "PY_002"
    },

    # FileNotFoundError
    {
        "query": "Application cannot locate config.json",
        "expected_id": "PY_003"
    },
    {
        "query": "The application says settings.yaml does not exist",
        "expected_id": "PY_003"
    },

    # PermissionError
    {
        "query": "Permission denied when trying to write a file",
        "expected_id": "PY_004"
    },

    # TypeError
    {
        "query": "Unsupported operand type when adding a string and integer",
        "expected_id": "PY_005"
    },

    # ValueError
    {
        "query": "Invalid literal when converting text to an integer",
        "expected_id": "PY_006"
    },

    # KeyError
    {
        "query": "Dictionary key user_id does not exist",
        "expected_id": "PY_007"
    },

    # IndexError
    {
        "query": "List index is out of range",
        "expected_id": "PY_008"
    },

    # AttributeError
    {
        "query": "NoneType object has no attribute append",
        "expected_id": "PY_009"
    },

    # ConnectionRefusedError
    {
        "query": "Connection refused when connecting to localhost",
        "expected_id": "NET_001"
    },

    # Database connection errors
    {
        "query": "Database server is unreachable",
        "expected_id": "DB_002"
    },
    {
        "query": "PostgreSQL connection was refused",
        "expected_id": "DB_002"
    },
    {
        "query": "PostgreSQL connection timed out",
        "expected_id": "DB_001"
    },

    # Environment variables
    {
        "query": "SECRET_KEY is missing from environment",
        "expected_id": "CFG_001"
    },
    {
        "query": "Environment variable is undefined",
        "expected_id": "CFG_001"
    },

    # FastAPI validation
    {
        "query": "FastAPI request is missing a required field",
        "expected_id": "API_001"
    },

    # HTTP errors
    {
        "query": "API returned HTTP 401 unauthorized",
        "expected_id": "HTTP_001"
    },
    {
        "query": "Server returned HTTP 500 internal server error",
        "expected_id": "HTTP_002"
    },

    # Unrelated queries: should be rejected
    {
        "query": "What is the history of ancient Roman architecture?",
        "expected_id": None
    },
    {
        "query": "Explain the theory of relativity",
        "expected_id": None
    },
    {
        "query": "What are the best tourist attractions in Japan?",
        "expected_id": None
    },

    # Additional edge-case tests

    # Similar Python import errors
    {
        "query": "No module named flask",
        "expected_id": "PY_001"
    },
    {
        "query": "ImportError cannot import name Blueprint",
        "expected_id": "PY_002"
    },

    # File and permission errors
    {
        "query": "File or directory does not exist at the specified path",
        "expected_id": "PY_003"
    },
    {
        "query": "Access denied while opening a protected file",
        "expected_id": "PY_004"
    },

    # Similar Python exceptions
    {
        "query": "Unsupported operand types for addition",
        "expected_id": "PY_005"
    },
    {
        "query": "ValueError invalid value while converting text to integer",
        "expected_id": "PY_006"
    },

    # Network error without database context
    {
        "query": "TCP connection to 127.0.0.1:5000 was refused",
        "expected_id": "NET_001"
    },

    # Unrelated questions
    {
        "query": "How do I write a poem about friendship?",
        "expected_id": None
    }

]



def evaluate():
    print("Initializing TRACEBACK retrieval evaluation...")

    # Model and index loading happen before latency measurements.
    retriever = KnowledgeRetriever(top_k=3)

    report = []

    relevant_cases = 0
    top1_correct = 0
    recall_at_3_correct = 0
    threshold_rejections = 0
    metadata_valid_count = 0

    total_latency = 0.0

    for case in TEST_CASES:

        query = case["query"]
        expected_id = case["expected_id"]

        start_time = time.perf_counter()

        response = retriever.search(query)

        latency_ms = (
            time.perf_counter() - start_time
        ) * 1000

        total_latency += latency_ms

        ranked_results = response["ranked_results"]

        retrieved_ids = [
            item["id"] for item in ranked_results
        ]

        top1_id = (
            retrieved_ids[0] if retrieved_ids else None
        )

        # Check metadata and source URL integrity.
        metadata_valid = all(
            isinstance(item.get("id"), str)
            and bool(item.get("id"))
            and isinstance(item.get("title"), str)
            and bool(item.get("title"))
            and isinstance(item.get("category"), str)
            and isinstance(item.get("source_url"), str)
            and item["source_url"].startswith("https://")
            for item in ranked_results
        )

        if metadata_valid:
            metadata_valid_count += 1

        if expected_id is not None:

            relevant_cases += 1

            top1_pass = top1_id == expected_id

            recall_at_3_pass = (
                expected_id in retrieved_ids
            )

            threshold_pass = any(
                item["id"] == expected_id
                for item in response["results"]
            )

            if top1_pass:
                top1_correct += 1

            if recall_at_3_pass:
                recall_at_3_correct += 1

        else:
            # An unrelated query should be rejected.
            top1_pass = None
            recall_at_3_pass = None

            threshold_pass = (
                not response["sufficient_documentation_found"]
            )

            if threshold_pass:
                threshold_rejections += 1

        record = {
            "query": query,
            "expected_document": expected_id,
            "retrieved_documents": [
                {
                    "rank": rank,
                    "id": item["id"],
                    "title": item["title"],
                    "similarity_score": item["similarity_score"],
                    "source_url": item["source_url"]
                }
                for rank, item in enumerate(
                    ranked_results, start=1
                )
            ],
            "top1_correct": top1_pass,
            "recall_at_3_correct": recall_at_3_pass,
            "threshold_pass": threshold_pass,
            "metadata_valid": metadata_valid,
            "latency_ms": round(latency_ms, 3)
        }

        report.append(record)

        print("\n" + "=" * 75)
        print("QUERY:", query)
        print("EXPECTED DOCUMENT:", expected_id or "NO MATCH EXPECTED")
        print("ACTUAL TOP-1:", top1_id)

        print("RETRIEVED DOCUMENTS:")

        for item in record["retrieved_documents"]:
            print(
                f"  Rank {item['rank']}: "
                f"{item['id']} | {item['title']} | "
                f"Score: {item['similarity_score']:.4f}"
            )

        print("Top-1 correct:", top1_pass)
        print("Recall@3:", recall_at_3_pass)
        print("Threshold check:", threshold_pass)
        print("Metadata valid:", metadata_valid)
        print("Latency:", f"{latency_ms:.3f} ms")

    # Calculate evaluation metrics.
    top1_accuracy = (
        top1_correct / relevant_cases
        if relevant_cases else 0
    )

    recall_at_3 = (
        recall_at_3_correct / relevant_cases
        if relevant_cases else 0
    )

    irrelevant_cases = len(TEST_CASES) - relevant_cases

    rejection_rate = (
        threshold_rejections / irrelevant_cases
        if irrelevant_cases else 0
    )

    metadata_validity = (
        metadata_valid_count / len(TEST_CASES)
        if TEST_CASES else 0
    )

    average_latency = (
        total_latency / len(TEST_CASES)
        if TEST_CASES else 0
    )

    summary = {
        "total_queries": len(TEST_CASES),
        "relevant_queries": relevant_cases,
        "irrelevant_queries": irrelevant_cases,
        "top1_accuracy": round(top1_accuracy, 4),
        "recall_at_3": round(recall_at_3, 4),
        "irrelevant_query_rejection_rate": round(
            rejection_rate, 4
        ),
        "metadata_validity": round(metadata_validity, 4),
        "average_retrieval_latency_ms": round(
            average_latency, 3
        ),
        "similarity_threshold": retriever.similarity_threshold
    }

    final_report = {
        "summary": summary,
        "test_results": report
    }

    with REPORT_PATH.open("w", encoding="utf-8") as file:
        json.dump(
            final_report,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("\n" + "=" * 75)
    print("TRACEBACK RETRIEVAL EVALUATION SUMMARY")
    print("=" * 75)

    print(f"Total queries: {len(TEST_CASES)}")
    print(f"Top-1 accuracy: {top1_accuracy:.2%}")
    print(f"Recall@3: {recall_at_3:.2%}")
    print(f"Irrelevant query rejection rate: {rejection_rate:.2%}")
    print(f"Metadata validity: {metadata_validity:.2%}")
    print(f"Average retrieval latency: {average_latency:.3f} ms")

    print("\nDetailed report saved to:")
    print(REPORT_PATH)


if __name__ == "__main__":
    evaluate()
