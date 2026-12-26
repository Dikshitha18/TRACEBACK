from failure_chain import analyze_failure_chain, extract_request_id, group_repeated_errors


def event(line, message, severity="ERROR", exception=None):
    return {
        "line_number": line,
        "message": message,
        "severity": severity,
        "exception": exception,
        "category": "general",
    }


def test_first_failure_and_duplicate_group():
    events = [
        event(4, "ERROR ConnectionRefusedError: refused", exception="ConnectionRefusedError"),
        event(5, "ERROR Authentication failed"),
        event(6, "ERROR ConnectionRefusedError: refused", exception="ConnectionRefusedError"),
    ]
    result = analyze_failure_chain(events)
    assert result["first_observed_failure"]["line_number"] == 4
    assert result["failure_sequence"][1]["classification"] == "Relationship unknown"
    assert result["failure_sequence"][2]["classification"] == "Repeated error"
    assert result["repeated_errors"][0]["line_numbers"] == [4, 6]


def test_shared_request_id_is_explicit_not_causal():
    events = [
        event(1, "ERROR request_id=abc database failed"),
        event(2, "ERROR request_id=abc API failed"),
    ]
    result = analyze_failure_chain(events)
    assert result["failure_sequence"][1]["classification"] == "Shared request ID"
    assert "not causation" in result["failure_sequence"][1]["relationship"]


def test_no_failures():
    assert analyze_failure_chain([event(1, "INFO started", "INFO")])["first_observed_failure"] is None


def test_request_id_variants():
    assert extract_request_id("trace-id: xyz") == "xyz"
