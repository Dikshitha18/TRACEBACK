
import json
from pathlib import Path

from retriever import KnowledgeRetriever


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

ROOT_DIR = Path(__file__).resolve().parent
REPORT_PATH = ROOT_DIR / "threshold_calibration.json"

TOP_K = 3

CANDIDATE_THRESHOLDS = [
    0.10,
    0.15,
    0.20,
    0.25,
    0.30,
    0.35,
    0.375,
    0.40,
    0.45,
    0.50
]


# --------------------------------------------------
# NEW CALIBRATION QUERIES
# These are separate from evaluate_retrieval.py
# --------------------------------------------------

CALIBRATION_CASES = [

    # ModuleNotFoundError
    {"query": "Python reports that the installed package cannot be found", "expected_id": "PY_001"},
    {"query": "Importing the numpy library fails because the module is unavailable", "expected_id": "PY_001"},

    # ImportError
    {"query": "An import statement fails because a requested class is not exported", "expected_id": "PY_002"},
    {"query": "Python finds the package but cannot import the requested function", "expected_id": "PY_002"},

    # FileNotFoundError
    {"query": "The program crashes because a required data file is missing", "expected_id": "PY_003"},
    {"query": "Cannot open the application configuration file because the path is invalid", "expected_id": "PY_003"},

    # PermissionError
    {"query": "The operating system refuses permission to modify a file", "expected_id": "PY_004"},
    {"query": "Python cannot access a directory due to insufficient permissions", "expected_id": "PY_004"},

    # TypeError
    {"query": "A function received an argument of an unsupported data type", "expected_id": "PY_005"},
    {"query": "The program tries to combine incompatible objects using an operator", "expected_id": "PY_005"},

    # ValueError
    {"query": "The input string cannot be converted into a valid floating point number", "expected_id": "PY_006"},
    {"query": "A function received the correct type but an invalid value", "expected_id": "PY_006"},

    # KeyError
    {"query": "Trying to access a dictionary entry using a missing key", "expected_id": "PY_007"},
    {"query": "The requested configuration key is absent from the dictionary", "expected_id": "PY_007"},

    # IndexError
    {"query": "Code attempts to access an element beyond the list boundaries", "expected_id": "PY_008"},
    {"query": "The requested sequence position is outside the valid range", "expected_id": "PY_008"},

    # AttributeError
    {"query": "An object does not provide the requested method or property", "expected_id": "PY_009"},
    {"query": "Trying to call a method on an object that does not support it", "expected_id": "PY_009"},

    # General network connection refused
    {"query": "The application cannot establish a TCP socket connection to the server", "expected_id": "NET_001"},
    {"query": "A remote host actively refuses the application's network connection", "expected_id": "NET_001"},

    # Database connection timeout
    {"query": "The database connection attempt exceeds its configured timeout", "expected_id": "DB_001"},
    {"query": "The application waits too long for the database to respond", "expected_id": "DB_001"},

    # Missing environment variables
    {"query": "The application cannot read its required API key from the environment", "expected_id": "CFG_001"},
    {"query": "A required database URL environment setting has not been configured", "expected_id": "CFG_001"},

    # FastAPI validation
    {"query": "FastAPI rejects a submitted payload because a field has the wrong type", "expected_id": "API_001"},
    {"query": "An API request body does not satisfy the endpoint's required schema", "expected_id": "API_001"},

    # HTTP 401/403
    {"query": "The server denies access because the request lacks valid authentication", "expected_id": "HTTP_001"},
    {"query": "An authenticated user is not authorized to access a protected resource", "expected_id": "HTTP_001"},

    # HTTP 500
    {"query": "The web server encounters an unexpected internal failure while processing a request", "expected_id": "HTTP_002"},
    {"query": "An application endpoint returns a server-side error with status code 500", "expected_id": "HTTP_002"},

    # Database connection refused
    {"query": "The PostgreSQL service is not accepting incoming client connections", "expected_id": "DB_002"},
    {"query": "The application cannot establish a connection because the database server refuses it", "expected_id": "DB_002"},

    # Unrelated queries: no troubleshooting document should match
    {"query": "How can I improve my public speaking skills?", "expected_id": None},
    {"query": "Explain the process of photosynthesis in plants", "expected_id": None},
    {"query": "What are some good recipes for homemade pizza?", "expected_id": None},
    {"query": "Describe the history of the Roman Empire", "expected_id": None},
    {"query": "How do I prepare for a marathon?", "expected_id": None},
    {"query": "Explain how solar panels generate electricity", "expected_id": None},
    {"query": "What are the best places to visit in Switzerland?", "expected_id": None},
    {"query": "Write a short story about a magical forest", "expected_id": None}
]


# --------------------------------------------------
# RUN CALIBRATION
# --------------------------------------------------

def calibrate():

    print("=" * 75)
    print("TRACEBACK - THRESHOLD CALIBRATION")
    print("=" * 75)

    retriever = KnowledgeRetriever(top_k=TOP_K)

    detailed_results = []

    relevant_cases = []
    irrelevant_cases = []

    for case in CALIBRATION_CASES:

        query = case["query"]
        expected_id = case["expected_id"]

        # Search the entire index so we can inspect the
        # expected document's score and ranking.
        response = retriever.search(
            query,
            top_k=retriever.index.ntotal
        )

        ranked = response["ranked_results"]

        top_k_results = ranked[:TOP_K]

        top_k_ids = [
            item["id"] for item in top_k_results
        ]

        expected_result = next(
            (
                item for item in ranked
                if item["id"] == expected_id
            ),
            None
        ) if expected_id is not None else None

        top_score = (
            ranked[0]["similarity_score"]
            if ranked else None
        )

        record = {
            "query": query,
            "expected_id": expected_id,
            "top1_id": ranked[0]["id"] if ranked else None,
            "top1_score": top_score,
            "expected_rank": (
                ranked.index(expected_result) + 1
                if expected_result else None
            ),
            "expected_score": (
                expected_result["similarity_score"]
                if expected_result else None
            ),
            "expected_in_top3": (
                expected_id in top_k_ids
                if expected_id is not None else None
            )
        }

        detailed_results.append(record)

        if expected_id is not None:
            relevant_cases.append(record)
        else:
            irrelevant_cases.append(record)

    # --------------------------------------------------
    # SCORE DISTRIBUTION
    # --------------------------------------------------

    relevant_top3 = [
        item for item in relevant_cases
        if item["expected_in_top3"]
    ]

    irrelevant_top1_scores = [
        item["top1_score"]
        for item in irrelevant_cases
        if item["top1_score"] is not None
    ]

    print("\nCALIBRATION DATASET")
    print("-" * 75)
    print("Total queries:", len(CALIBRATION_CASES))
    print("Relevant queries:", len(relevant_cases))
    print("Unrelated queries:", len(irrelevant_cases))
    print(
        "Expected document found in top 3:",
        f"{len(relevant_top3)}/{len(relevant_cases)}"
    )

    if relevant_top3:
        minimum_relevant_score = min(
            item["expected_score"]
            for item in relevant_top3
        )
        print(
            "Lowest expected-document score in top 3:",
            round(minimum_relevant_score, 4)
        )
    else:
        minimum_relevant_score = None

    if irrelevant_top1_scores:
        maximum_irrelevant_score = max(
            irrelevant_top1_scores
        )
        print(
            "Highest unrelated-query top-1 score:",
            round(maximum_irrelevant_score, 4)
        )
    else:
        maximum_irrelevant_score = None

    # --------------------------------------------------
    # TEST CANDIDATE THRESHOLDS
    # --------------------------------------------------

    print("\nTHRESHOLD COMPARISON")
    print("-" * 75)

    threshold_results = []

    print(
        f"{'Threshold':<12}"
        f"{'Relevant accepted':<22}"
        f"{'False rejections':<20}"
        f"{'Unrelated rejected':<22}"
    )

    for threshold in CANDIDATE_THRESHOLDS:

        accepted_relevant = 0
        false_rejections = 0
        rejected_irrelevant = 0

        for item in relevant_cases:

            accepted = (
                item["expected_in_top3"]
                and item["expected_score"] is not None
                and item["expected_score"] >= threshold
            )

            if accepted:
                accepted_relevant += 1
            else:
                false_rejections += 1

        for item in irrelevant_cases:

            rejected = (
                item["top1_score"] is None
                or item["top1_score"] < threshold
            )

            if rejected:
                rejected_irrelevant += 1

        result = {
            "threshold": threshold,
            "relevant_accepted": accepted_relevant,
            "false_rejections": false_rejections,
            "unrelated_rejected": rejected_irrelevant,
            "relevant_total": len(relevant_cases),
            "unrelated_total": len(irrelevant_cases)
        }

        threshold_results.append(result)

        print(
            f"{threshold:<12.3f}"
            f"{accepted_relevant}/{len(relevant_cases):<20}"
            f"{false_rejections:<20}"
            f"{rejected_irrelevant}/{len(irrelevant_cases)}"
        )

    # --------------------------------------------------
    # SAVE REPORT
    # --------------------------------------------------

    final_report = {
        "summary": {
            "total_queries": len(CALIBRATION_CASES),
            "relevant_queries": len(relevant_cases),
            "irrelevant_queries": len(irrelevant_cases),
            "top3_expected_document_coverage": (
                len(relevant_top3) / len(relevant_cases)
                if relevant_cases else 0
            ),
            "minimum_relevant_score": minimum_relevant_score,
            "maximum_irrelevant_score": maximum_irrelevant_score,
            "original_threshold": retriever.similarity_threshold
        },
        "threshold_comparison": threshold_results,
        "query_results": detailed_results
    }

    with REPORT_PATH.open("w", encoding="utf-8") as file:
        json.dump(
            final_report,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("\nCalibration report saved to:")
    print(REPORT_PATH)

    print("\nCalibration complete.")
    print("Do not change the production threshold yet.")
    print("Review the results before selecting a threshold.")


if __name__ == "__main__":
    calibrate()
