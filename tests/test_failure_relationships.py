from failure_chain import analyze_failure_chain


def ev(line, message, category, timestamp):
    return {"line_number": line, "message": message, "error_message": message,
            "severity": "ERROR", "exception": None, "category": category,
            "timestamp": timestamp, "error_type": "Connection failure"}


def test_generic_connection_refusal_does_not_count_as_database_evidence():
    events = [
        ev(4, "Connection refused", "Network", "2026-12-25 09:15:04"),
        ev(5, "Database connection failed", "Database connectivity", "2026-12-25 09:15:05"),
        ev(6, "GET /api/users returned 500", "API", "2026-12-25 09:15:06"),
        ev(7, "Connection refused", "Network", "2026-12-25 09:15:07"),
    ]
    result = analyze_failure_chain(events)
    labels = [item["classification"] for item in result["failure_sequence"]]
    assert labels == [
        "First observed failure",
        "Temporally nearby; relationship unknown",
        "Possible downstream symptom",
        "Repeated error",
    ]
