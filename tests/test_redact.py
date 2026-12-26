from redact import redact_secrets


def test_redacts_common_assignments_and_email():
    text = "password=hunter2 api_key=abc123 user=a@example.com"
    redacted, counts = redact_secrets(text)
    assert "hunter2" not in redacted
    assert "abc123" not in redacted
    assert "a@example.com" not in redacted
    assert counts["secret_assignments"] == 2
    assert counts["email_addresses"] == 1


def test_redacts_bearer_and_url_credentials():
    text = "Authorization: Bearer abc.def https://alice:pw@example.com/db"
    redacted, counts = redact_secrets(text)
    assert "abc.def" not in redacted
    assert "alice:pw" not in redacted
    assert counts["authorization_headers"] == 1
    assert counts["credential_urls"] == 1


def test_empty_input():
    assert redact_secrets("")[0] == ""


def test_non_string_rejected():
    import pytest
    with pytest.raises(TypeError):
        redact_secrets(None)
