from log_parser import parse_logs
from redact import redact_secrets
from failure_chain import group_repeated_errors


def test_leading_padding_removed_but_internal_blank_lines_counted():
    text = "\n2026-12-25 09:15:01 INFO Application started\n\n2026-12-25 09:15:02 ERROR Connection refused\n"
    result = parse_logs(text)
    assert result["total_lines"] == 3
    assert result["events"][0]["line_number"] == 1
    assert result["events"][1]["line_number"] == 3
    assert result["blank_line_numbers"] == [2]


def test_traceback_attached_with_frames_and_terminal_exception_not_duplicate():
    text = """2026-12-25 09:15:11 ERROR ValueError: Invalid user input
Traceback (most recent call last):
  File "app.py", line 42, in process_user
    age = int(user_input)
ValueError: invalid literal for int() with base 10: 'twenty'
2026-12-25 09:15:12 INFO Request processing completed"""
    result = parse_logs(text)
    errors = [e for e in result["events"] if e["severity"] == "ERROR"]
    assert len(errors) == 1
    event = errors[0]
    assert event["exception"] == "ValueError"
    assert "invalid literal for int()" in event["exception_message"]
    assert event["traceback_file"] == "app.py"
    assert event["traceback_function"] == "process_user"
    assert event["traceback_code_line"] == 42
    assert event["traceback_line_range"] == [2, 5]
    assert result["unrecognized_lines"] == []


def test_exception_names_extracted_for_common_errors():
    result = parse_logs("ERROR FileNotFoundError: config.yaml not found\nERROR ValueError: Invalid user input")
    assert result["events"][0]["exception"] == "FileNotFoundError"
    assert result["events"][0]["category"] == "File system"
    assert result["events"][1]["exception"] == "ValueError"
    assert result["events"][1]["category"] == "Input validation"


def test_database_context_refines_generic_connection_refusal():
    result = parse_logs("""2026-12-25 09:15:02 INFO Connecting to PostgreSQL database
2026-12-25 09:15:03 ERROR Connection refused""")
    event = result["events"][1]
    assert event["category"] == "Database connectivity"
    assert event["error_type"] == "Connection error"
    assert event["exception"] is None


def test_generic_connection_refusal_without_database_context_is_network():
    event = parse_logs("ERROR Connection refused")["events"][0]
    assert event["category"] == "Network"
    assert event["exception"] is None


def test_api_error_classification():
    event = parse_logs("ERROR GET /api/users returned 500")["events"][0]
    assert event["category"] == "API"


def test_redaction_dummy_values():
    text = """2026-12-25 09:15:01 INFO Application started
password=TestPassword123
api_key=example_test_key_12345
user_email=test@example.com
Authorization: Bearer example_token_12345"""
    redacted, summary = redact_secrets(text)
    assert "password=[REDACTED]" in redacted
    assert "api_key=[REDACTED]" in redacted
    assert "user_email=[REDACTED]" in redacted
    assert "Authorization: Bearer [REDACTED]" in redacted
    assert sum(summary.values()) == 4


def test_repeated_grouping_keeps_original_line_evidence():
    events = [
        {"line_number": 3, "severity": "ERROR", "message": "Connection refused", "error_message": "Connection refused", "exception": None, "error_type": "Connection failure", "category": "Network"},
        {"line_number": 6, "severity": "ERROR", "message": "Connection refused", "error_message": "Connection refused", "exception": None, "error_type": "Connection failure", "category": "Network"},
        {"line_number": 8, "severity": "ERROR", "message": "Connection refused", "error_message": "Connection refused", "exception": None, "error_type": "Connection failure", "category": "Network"},
    ]
    group = group_repeated_errors(events)[0]
    assert group["count"] == 3
    assert group["first_occurrence"] == "Line 3"
    assert group["last_occurrence"] == "Line 8"


def test_empty_and_unrecognized_logs():
    assert parse_logs("")["events"] == []
    result = parse_logs("just some ordinary text\nanother plain line")
    assert result["events"] == []
    assert len(result["unrecognized_lines"]) == 2
