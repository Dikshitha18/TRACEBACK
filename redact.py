
import re
from collections import Counter


SECRET_ASSIGNMENT_RE = re.compile(
    r'(?i)\b(password|passwd|pwd|secret|api[_-]?key|access[_-]?token|refresh[_-]?token)\b(\s*[=:]\s*)(["\']?)([^\s,;"\']+)'
)

EMAIL_FIELD_RE = re.compile(
    r'(?i)\b(user[_-]?email|email)\b(\s*[=:]\s*)(["\']?)([^\s,;"\']+@[^\s,;"\']+)(["\']?)'
)

BEARER_RE = re.compile(
    r'(?i)(\bAuthorization\s*:\s*Bearer\s+)([A-Za-z0-9._~+/=-]+)'
)

CREDENTIAL_URL_RE = re.compile(
    r'(?i)\b(https?://)([^/@\s:]+):([^/@\s]+)@([^\s)\]]+)'
)

EMAIL_RE = re.compile(
    r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b'
)


def redact_secrets(log_text: str):

    if not isinstance(log_text, str):
        raise TypeError("log_text must be a string")

    text = log_text

    counts = Counter({
        "secret_assignments": 0,
        "authorization_headers": 0,
        "credential_urls": 0,
        "email_addresses": 0
    })

    # Passwords, API keys, tokens and secrets.

    text, counts["secret_assignments"] = (
        SECRET_ASSIGNMENT_RE.subn(
            lambda m:
                f"{m.group(1)}{m.group(2)}{m.group(3)}[REDACTED]",
            text
        )
    )

    # Authorization bearer tokens.

    text, counts["authorization_headers"] = (
        BEARER_RE.subn(
            lambda m: m.group(1) + "[REDACTED]",
            text
        )
    )

    # Credentials embedded inside URLs.
    # Count identical URLs once, but redact every occurrence.

    found_urls = [
        m.group(0)
        for m in CREDENTIAL_URL_RE.finditer(text)
    ]

    counts["credential_urls"] = len(set(found_urls))

    text = CREDENTIAL_URL_RE.sub(
        lambda m:
            f"{m.group(1)}[REDACTED]@{m.group(4)}",
        text
    )

    # Email fields such as user_email=test@example.com.

    text, field_count = EMAIL_FIELD_RE.subn(
        lambda m:
            f"{m.group(1)}{m.group(2)}{m.group(3)}[REDACTED]{m.group(5)}",
        text
    )

    # Other email addresses.

    text, remaining_email_count = EMAIL_RE.subn(
        "[REDACTED]",
        text
    )

    counts["email_addresses"] = (
        field_count + remaining_email_count
    )

    return text, dict(counts)

