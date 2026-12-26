
import re
from collections import defaultdict
from datetime import datetime


FAILURE_LEVELS = {"ERROR", "CRITICAL", "FATAL"}

REQUEST_ID_RE = re.compile(
    r"\b(?:request[_-]?id|correlation[_-]?id|trace[_-]?id)\s*[=:]\s*([A-Za-z0-9._-]+)",
    re.I
)

TIMESTAMP_RE = re.compile(
    r"\b\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2}\b"
)

DB_TERMS = (
    "database", "postgres", "postgresql", "mysql",
    "mariadb", "mongodb", "redis", "sqlalchemy",
    "sqlite", "jdbc"
)

API_TERMS = (
    "api", "http", "get /", "post /",
    "returned 500", "status 500"
)


def extract_request_id(message):

    match = REQUEST_ID_RE.search(message or "")

    return match.group(1) if match else None


def normalize_message(message):

    text = TIMESTAMP_RE.sub("", message or "")

    text = re.sub(
        r"\b(DEBUG|INFO|NOTICE|WARNING|WARN|ERROR|CRITICAL|FATAL)\b",
        "",
        text,
        flags=re.I
    )

    text = re.sub(
        r"\b[A-Z][A-Za-z0-9]*(?:Error|Exception):\s*",
        "",
        text
    )

    return " ".join(text.lower().split()).strip(" :-|")


def _message(event):
    # Keep the original log message available for request-ID correlation,
    # even when error_message contains only the extracted exception text.
    return " ".join(
        str(event.get(key) or "")
        for key in ("message", "error_message", "exception_message")
    )


def _signature(event):

    return (
        str(event.get("exception") or "").lower(),
        normalize_message(_message(event))
    )


def _has_db_evidence(event):

    category = str(
        event.get("category") or ""
    ).lower()

    message = _message(event).lower()

    return (
        category in {"database", "database connectivity"}
        or any(term in message for term in DB_TERMS)
        or (
            "connection" in message
            and any(term in message for term in ("database", "db ", "postgres", "mysql"))
        )
    )


def _is_api(event):

    category = str(
        event.get("category") or ""
    ).lower()

    message = _message(event).lower()

    return (
        category == "api"
        or any(term in message for term in API_TERMS)
    )


def _time(event):

    value = event.get("timestamp")

    if not value:
        return None

    try:
        return datetime.fromisoformat(
            str(value).replace("Z", "+00:00")
        )
    except ValueError:
        return None


def _relationship(first, current):

    if _signature(first) == _signature(current):

        return (
            "Repeated error",
            "Same normalized error signature as the first observed failure."
        )

    first_id = extract_request_id(_message(first))
    current_id = extract_request_id(_message(current))

    if first_id and current_id and first_id == current_id:

        return (
            "Shared request ID",
            "Shares a request/correlation ID; this is correlation evidence, not causation."
        )

    if (
        _has_db_evidence(first)
        and _has_db_evidence(current)
    ):

        return (
            "Potentially related",
            "Both events contain explicit database indicators; causation is not established."
        )

    if _has_db_evidence(first) and _is_api(current):

        return (
            "Possible downstream symptom",
            "An API failure follows a database-indicated failure and could be affected by it; causation is not proven."
        )

    first_cat = str(first.get("category") or "")
    current_cat = str(current.get("category") or "")

    if (
        first_cat == current_cat
        and first_cat.lower() not in {
            "", "general", "network", "database/network"
        }
    ):

        return (
            "Potentially related",
            f"Both events are categorized as {first_cat}; verify the relationship."
        )

    t1 = _time(first)
    t2 = _time(current)

    if t1 and t2:

        try:

            if 0 <= (t2 - t1).total_seconds() <= 5:

                return (
                    "Temporally nearby; relationship unknown",
                    "Close in time, but timing alone does not establish a relationship."
                )

        except TypeError:
            pass

    return (
        "Relationship unknown",
        "No duplicate signature, shared request ID, or stronger relationship was established."
    )


def group_repeated_errors(events):

    groups = defaultdict(list)

    for event in events:

        if event.get("severity") in FAILURE_LEVELS or event.get("exception"):

            groups[_signature(event)].append(event)

    output = []

    for members in groups.values():

        if len(members) < 2:
            continue

        members.sort(
            key=lambda e: e.get("line_number", 0)
        )

        lines = [
            e.get("line_number")
            for e in members
        ]

        first = members[0]

        output.append({

            "exception": first.get("exception"),

            "error_type": (
                first.get("error_type") or "Unknown error"
            ),

            "category": (
                first.get("category") or "General"
            ),

            "error_message": (
                first.get("error_message")
                or first.get("message")
                or ""
            ),

            "message": normalize_message(
                _message(first)
            ),

            "count": len(members),

            "occurrences": len(members),

            "line_numbers": lines,

            "first_occurrence": f"Line {lines[0]}",

            "last_occurrence": f"Line {lines[-1]}"

        })

    return output


def analyze_failure_chain(events):

    failures = sorted(
        (
            dict(event)
            for event in events
            if (
                event.get("severity") in FAILURE_LEVELS
                or event.get("exception")
            )
        ),
        key=lambda event: event.get("line_number", 0)
    )

    if not failures:

        return {
            "first_observed_failure": None,
            "failure_sequence": [],
            "repeated_errors": []
        }

    first = failures[0]

    sequence = []

    prior_db = None

    for index, event in enumerate(failures):

        if index == 0:

            classification = "First observed failure"

            relationship = (
                "Earliest failure-level event in the supplied log; "
                "not necessarily the root cause."
            )

        else:

            shared_request = next(
                (
                    prior for prior in reversed(failures[:index])
                    if (
                        extract_request_id(_message(prior))
                        and extract_request_id(_message(prior))
                        == extract_request_id(_message(event))
                    )
                ),
                None
            )

            traceback_match = next(
                (
                    prior for prior in reversed(failures[:index])
                    if (
                        event.get("traceback_exception")
                        and str(prior.get("exception") or "")
                        == str(event.get("traceback_exception"))
                    )
                ),
                None
            )

            if traceback_match is not None:
                classification = "Traceback corroborates earlier failure"
                relationship = (
                    "The attached traceback ends with "
                    f"{event.get('traceback_exception')}, matching the exception "
                    f"already recorded at line {traceback_match.get('line_number')}. "
                    "This corroborates the same failure context; it is not a separate exception."
                )
            elif shared_request is not None:
                classification = "Shared request ID"
                relationship = (
                    "Shares request ID "
                    f"{extract_request_id(_message(event))} with an earlier failure; "
                    "this links the events to the same request; it is correlation evidence, not causation."
                )
            else:
                classification, relationship = _relationship(first, event)

            # A traceback attached to an earlier startup failure can
            # provide a stronger, explicit link to a later API failure.
            # This remains a possible downstream relationship, not proof.
            prior_startup_traceback = next(
                (
                    prior for prior in reversed(failures[:index])
                    if (
                        prior.get("traceback_exception")
                        and str(prior.get("category") or "").lower()
                        in {"application startup", "dependency"}
                    )
                ),
                None
            )

            if (
                classification in {
                    "Relationship unknown",
                    "Temporally nearby; relationship unknown"
                }
                and prior_startup_traceback is not None
                and _is_api(event)
            ):
                classification = "Possible downstream symptom"
                relationship = (
                    "An API failure follows a startup failure whose attached "
                    "traceback identifies "
                    f"{prior_startup_traceback.get('traceback_exception')}; "
                    "this supports a possible dependency-related link, "
                    "but causation is not proven."
                )

            # Check earlier explicit database evidence.
            # A generic connection refusal is never enough.

            if (
                classification in {
                    "Relationship unknown",
                    "Temporally nearby; relationship unknown"
                }
                and prior_db is not None
                and _is_api(event)
            ):

                classification = "Possible downstream symptom"

                relationship = (
                    "An API failure follows an earlier event with "
                    "explicit database indicators; it could be affected, "
                    "but causation is not proven."
                )

        sequence.append({

            "line_number": event.get("line_number"),

            "message": event.get("message"),

            "error_message": (
                event.get("error_message")
                or event.get("message")
            ),

            "exception": event.get("exception"),

            "error_type": (
                event.get("error_type") or "Unknown error"
            ),

            "category": (
                event.get("category") or "General"
            ),

            # Preserve parser-provided source excerpts for evidence display.
            "source_lines": event.get("source_lines", []),
            "traceback": event.get("traceback"),
            "traceback_exception": event.get("traceback_exception"),
            "traceback_exception_message": event.get("traceback_exception_message"),
            "traceback_line_numbers": event.get("traceback_line_numbers", []),
            "traceback_frames": event.get("traceback_frames", []),

            "classification": classification,

            "relationship": relationship

        })

        if (
            prior_db is None
            and _has_db_evidence(event)
        ):

            prior_db = event

    return {

        "first_observed_failure": {

            "line_number": first.get("line_number"),

            "message": first.get("message"),

            "error_message": (
                first.get("error_message")
                or first.get("message")
            ),

            "exception": first.get("exception"),

            "error_type": (
                first.get("error_type") or "Unknown error"
            ),

            "category": (
                first.get("category") or "General"
            ),
            "source_lines": first.get("source_lines", []),
            "traceback": first.get("traceback"),
            "traceback_line_numbers": first.get("traceback_line_numbers", []),
            "traceback_frames": first.get("traceback_frames", [])

        },

        "failure_sequence": sequence,

        "repeated_errors": group_repeated_errors(events)

    }
