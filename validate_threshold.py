
import json
import time
from pathlib import Path

from retriever import KnowledgeRetriever


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

ROOT_DIR = Path(__file__).resolve().parent

REPORT_PATH = ROOT_DIR / "threshold_validation.json"

SELECTED_THRESHOLD = 0.30
TOP_K = 3


# --------------------------------------------------
# INDEPENDENT HOLDOUT TEST CASES
# Do not reuse these queries for threshold tuning.
# --------------------------------------------------

HOLDOUT_CASES = [

    # ModuleNotFoundError
    {
        "query": "The interpreter cannot locate a dependency in the active Python environment",
        "expected_id": "PY_001"
    },

    # ImportError
    {
        "query": "The package loads successfully but a requested symbol is unavailable",
        "expected_id": "PY_002"
    },

    # FileNotFoundError
    {
        "query": "A script fails because the specified input file cannot be found",
        "expected_id": "PY_003"
    },

    # PermissionError
    {
        "query": "The process is blocked from reading a file by the operating system",
        "expected_id": "PY_004"
    },

    # TypeError
    {
        "query": "An operation is attempted between objects that do not support it",
        "expected_id": "PY_005"
    },

    # ValueError
    {
        "query": "A numeric conversion fails because the supplied text is malformed",
        "expected_id": "PY_006"
    },

    # KeyError
    {
        "query": "A lookup fails because the requested mapping entry is absent",
        "expected_id": "PY_007"
    },

    # IndexError
    {
        "query": "The program accesses a sequence using an invalid position",
        "expected_id": "PY_008"
    },

    # AttributeError
    {
        "query": "An instance is missing the property that the code tries to access",
        "expected_id": "PY_009"
    },

    # General network connection refused
    {
        "query": "A client socket cannot connect because the destination host rejects the connection",
        "expected_id": "NET_001"
    },

    # Database connection timeout
    {
        "query": "The database client gives up after waiting for a response beyond its timeout",
        "expected_id": "DB_001"
    },

    # Missing environment variable
    {
        "query": "The application startup fails because its required configuration value is absent from the process environment",
        "expected_id": "CFG_001"
    },

    # FastAPI request validation
    {
        "query": "The endpoint rejects incoming JSON because it does not conform to the declared request model",
        "expected_id": "API_001"
    },

    # HTTP 401/403
    {
        "query": "A protected endpoint refuses a request because the caller has insufficient access rights",
        "expected_id": "HTTP_001"
    },

    # HTTP 500
    {
        "query": "The web application responds with a generic server-side failure status",
        "expected_id": "HTTP_002"
    },

    # Database connection refused
    {
        "query": "The PostgreSQL listener is refusing client connection attempts",
        "expected_id": "DB_002"
    },

    # Unrelated queries
    {
        "query": "How do I create a personal monthly fitness schedule?",
        "expected_id": None
    },
    {
        "query": "Explain the difference between renewable and nonrenewable energy",
        "expected_id": None
    },
    {
        "query": "What are the main ingredients used in chocolate cake?",
        "expected_id": None
    },
    {
        "query": "Describe the major events of the French Revolution",
        "expected_id": None
    },
    {
        "query": "How can I learn to play the piano as a beginner?",
        "expected_id": None
    },
    {
        "query": "Explain the water cycle in simple terms",
        "expected_id": None
    },
    {
        "query": "What should I pack for a beach holiday?",
        "expected_id": None
    },
    {
        "query": "Write a birthday message for my best friend",
        "expected_id": None
    }
]


# --------------------------------------------------
# HOLDOUT VALIDATION
# --------------------------------------------------

def validate():

    print("=" * 75)
    print("TRACEBACK - INDEPENDENT HOLDOUT VALIDATION")
    print("=" * 75)

    retriever = KnowledgeRetriever(
        top_k=TOP_K,
        similarity_threshold=SELECTED_THRESHOLD
    )

    relevant_cases = 0
    accepted_relevant = 0
    correct_top1 = 0

    irrelevant_cases = 0
    rejected_irrelevant = 0

    report = []

    total_latency = 0.0

    for case in HOLDOUT_CASES:

        query = case["query"]
        expected_id = case["expected_id"]

        start = time.perf_counter()

        response = retriever.search(query)

        latency_ms = (
            time.perf_counter() - start
        ) * 1000

        total_latency += latency_ms

        ranked_results = response["ranked_results"]
        accepted_results = response["results"]

        top1_id = (
            ranked_results[0]["id"]
            if ranked_results else None
        )

        top1_score = (
            ranked_results[0]["similarity_score"]
            if ranked_results else None
        )

        if expected_id is not None:

            relevant_cases += 1

            expected_result = next(
                (
                    item for item in ranked_results
                    if item["id"] == expected_id
                ),
                None
            )

            expected_accepted = any(
                item["id"] == expected_id
                for item in accepted_results
            )

            if expected_accepted:
                accepted_relevant += 1

            if top1_id == expected_id:
                correct_top1 += 1

            status = (
                "PASS"
                if expected_accepted
                else "FAIL"
            )

            expected_score = (
                expected_result["similarity_score"]
                if expected_result else None
            )

            expected_rank = (
                next(
                    index + 1
                    for index, item in enumerate(ranked_results)
                    if item["id"] == expected_id
                )
                if expected_result else None
            )

        else:

            irrelevant_cases += 1

            expected_accepted = (
                response["sufficient_documentation_found"]
            )

            rejected = not expected_accepted

            if rejected:
                rejected_irrelevant += 1

            status = (
                "PASS"
                if rejected
                else "FAIL"
            )

            expected_score = None
            expected_rank = None

        record = {
            "query": query,
            "expected_id": expected_id,
            "top1_id": top1_id,
            "top1_score": top1_score,
            "expected_rank": expected_rank,
            "expected_score": expected_score,
            "threshold": SELECTED_THRESHOLD,
            "passed": status == "PASS",
            "latency_ms": round(latency_ms, 3)
        }

        report.append(record)

        print("\n" + "-" * 75)
        print("QUERY:", query)
        print("EXPECTED:", expected_id or "NO MATCH")
        print("TOP-1:", top1_id)
        print("TOP-1 SCORE:", round(top1_score, 4) if top1_score is not None else None)
        print("EXPECTED SCORE:", round(expected_score, 4) if expected_score is not None else None)
        print("EXPECTED RANK:", expected_rank)
        print("RESULT:", status)

    # --------------------------------------------------
    # CALCULATE METRICS
    # --------------------------------------------------

    relevant_acceptance = (
        accepted_relevant / relevant_cases
        if relevant_cases else 0
    )

    unrelated_rejection = (
        rejected_irrelevant / irrelevant_cases
        if irrelevant_cases else 0
    )

    top1_accuracy = (
        correct_top1 / relevant_cases
        if relevant_cases else 0
    )

    average_latency = (
        total_latency / len(HOLDOUT_CASES)
        if HOLDOUT_CASES else 0
    )

    summary = {
        "total_queries": len(HOLDOUT_CASES),
        "relevant_queries": relevant_cases,
        "irrelevant_queries": irrelevant_cases,
        "selected_threshold": SELECTED_THRESHOLD,
        "relevant_query_acceptance_rate": round(relevant_acceptance, 4),
        "unrelated_query_rejection_rate": round(unrelated_rejection, 4),
        "top1_accuracy": round(top1_accuracy, 4),
        "average_retrieval_latency_ms": round(average_latency, 3)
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

    # --------------------------------------------------
    # DISPLAY SUMMARY
    # --------------------------------------------------

    print("\n" + "=" * 75)
    print("HOLDOUT VALIDATION SUMMARY")
    print("=" * 75)

    print("Total queries:", len(HOLDOUT_CASES))

    print(
        "Relevant query acceptance:",
        f"{accepted_relevant}/{relevant_cases}",
        f"({relevant_acceptance:.2%})"
    )

    print(
        "Unrelated query rejection:",
        f"{rejected_irrelevant}/{irrelevant_cases}",
        f"({unrelated_rejection:.2%})"
    )

    print(f"Top-1 accuracy: {top1_accuracy:.2%}")

    print(
        f"Average retrieval latency: "
        f"{average_latency:.3f} ms"
    )

    print("\nReport saved to:")
    print(REPORT_PATH)

    print("\nHoldout validation completed!")


if __name__ == "__main__":
    validate()
