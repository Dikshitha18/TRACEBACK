import pytest
from log_parser import parse_logs
from failure_chain import analyze_failure_chain

def test_preserves_line_numbers_and_detects_event():
    result = parse_logs("startup\n2026-12-25 10:01:03 ERROR ConnectionRefusedError: refused\nplain line")
    event = result["events"][0]
    assert result["total_lines"] == 3
    assert event["line_number"] == 2
    assert event["severity"] == "ERROR"
    assert event["exception"] == "ConnectionRefusedError"
    assert event["error_type"] == "Connection error"
    assert event["category"] == "Network"
    assert result["unrecognized_lines"][0]["line_number"] == 1

def test_warn_normalized_to_warning():
    result = parse_logs("WARN cache is slow")
    assert result["events"][0]["severity"] == "WARNING"

def test_multiline_traceback_attached_to_event():
    text = "ERROR ValueError: bad value\nTraceback (most recent call last):\n  File 'main.py', line 2\nValueError: bad value"
    result = parse_logs(text)
    assert result["events"][0]["line_number"] == 1
    assert "Traceback (most recent call last):" in result["events"][0]["traceback"]
    assert result["events"][0]["exception"] == "ValueError"
    assert result["unrecognized_lines"] == []

def test_generic_connection_refused_is_network_not_database():
    event = parse_logs("ERROR Connection refused")["events"][0]
    assert event["exception"] is None
    assert event["error_type"] == "Connection error"
    assert event["category"] == "Network"

def test_explicit_postgres_connection_refused_is_database():
    event = parse_logs("ERROR PostgreSQL connection refused")["events"][0]
    assert event["error_type"] == "Connection error"
    assert event["category"] == "Database"

def test_http_connection_refused_is_api():
    event = parse_logs("ERROR HTTP request failed: connection refused")["events"][0]
    assert event["category"] == "API"

def test_repeated_errors_include_occurrence_bounds():
    parsed = parse_logs("ERROR Connection refused\nERROR Connection refused\nERROR Connection refused")
    report = analyze_failure_chain(parsed["events"])
    repeated = report["repeated_errors"][0]
    assert repeated["count"] == 3
    assert repeated["first_occurrence"] == "Line 1"
    assert repeated["last_occurrence"] == "Line 3"
    assert repeated["error_type"] == "Connection error"
    assert repeated["category"] == "Network"

def test_empty_input():
    result = parse_logs("")
    assert result["total_lines"] == 0
    assert result["events"] == []

def test_invalid_context_window():
    with pytest.raises(ValueError):
        parse_logs("ERROR failed", context_window=-1)
