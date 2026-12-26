
import re
from typing import Dict, List, Optional, Tuple

SEVERITY_RE = re.compile(
    r"\b(DEBUG|INFO|NOTICE|WARN|WARNING|ERROR|CRITICAL|FATAL)\b", re.I
)

TIMESTAMP_RES = (
    re.compile(
        r"\b\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2}"
        r"(?:[.,]\d+)?(?:Z|[+-]\d{2}:?\d{2})?\b"
    ),
    re.compile(r"\b\d{2}/\d{2}/\d{4}[ T]\d{2}:\d{2}:\d{2}\b"),
)

EXCEPTION_RE = re.compile(
    r"\b([A-Z][A-Za-z0-9]*(?:Error|Exception))\b"
)

EXCEPTION_LINE_RE = re.compile(
    r"^\s*(?:[A-Za-z_]\w*\.)*([A-Z][A-Za-z0-9]*(?:Error|Exception))\s*:\s*(.*)$"
)

TRACEBACK_HEADER_RE = re.compile(
    r"^\s*Traceback \(most recent call last\):\s*$"
)

TRACEBACK_FRAME_RE = re.compile(
    r"""^\s*File ["'](?P<file>.+?)["'], line (?P<line>\d+)(?:, in (?P<function>.+))?\s*$"""
)

REDACTED_RE = re.compile(
    r"\[REDACTED(?:_[A-Z_]+)?\]", re.I
)

DB_TERMS = (
    "postgres", "postgresql", "mysql", "mariadb",
    "mongodb", "redis", "sqlalchemy", "sqlite",
    "jdbc", "database", "db connection", "db pool"
)

NETWORK_TERMS = (
    "dns", "socket", "network unreachable",
    "host unreachable", "connection reset",
    "connection refused", "connection timed out",
    "no route to host", "connection error"
)

AUTH_TERMS = (
    "authentication failed", "unauthorized",
    "forbidden", "login failed", "invalid credentials",
    "401 unauthorized", "403 forbidden"
)

API_TERMS = (
    "http", "api", "get /", "post /", "put /",
    "delete /", "status 4", "status 5",
    "returned 4", "returned 5"
)

IMPORT_TERMS = ("import", "module", "package")

FILE_TERMS = (
    "file", "directory", "no such file",
    "permission denied"
)


def _timestamp(line: str) -> Optional[str]:
    for pattern in TIMESTAMP_RES:
        match = pattern.search(line)
        if match:
            return match.group(0)
    return None


def _exception_details(text: str) -> Tuple[Optional[str], Optional[str]]:
    cleaned = text.strip()

    cleaned = SEVERITY_RE.sub("", cleaned, count=1)
    cleaned = cleaned.strip(" :-|")

    for pattern in TIMESTAMP_RES:
        cleaned = pattern.sub("", cleaned, count=1)

    cleaned = cleaned.strip(" :-|")

    match = EXCEPTION_LINE_RE.match(cleaned)

    if match:
        return match.group(1), match.group(2).strip()

    match = EXCEPTION_RE.search(text)

    if match:
        # Structured log prefixes (timestamp, severity, component) may appear
        # before the exception name, so recover the message from its position.
        tail = text[match.end():]
        if tail.lstrip().startswith(":"):
            return match.group(1), tail.lstrip()[1:].strip()
        return match.group(1), None

    return None, None


def _error_type(exception: Optional[str], message: str) -> str:
    msg = message.lower()

    if exception in {
        "ConnectionError",
        "ConnectionRefusedError",
        "ConnectionResetError",
        "BrokenPipeError"
    } or any(x in msg for x in (
        "connection refused",
        "connection reset",
        "connection error",
        "failed to connect",
        "connection failed",
        "connection failure",
        "failed after",
        "could not connect"
    )):
        return "Connection error"

    if exception in {
        "TimeoutError",
        "DeadlineExceededError"
    } or "timed out" in msg or "timeout" in msg:
        return "Timeout error"

    if exception == "FileNotFoundError" or "no such file" in msg:
        return "File not found error"

    if exception in {
        "PermissionError",
        "PermissionDenied"
    } or "permission denied" in msg:
        return "Permission error"

    if exception in {
        "ModuleNotFoundError",
        "ImportError"
    }:
        return "Dependency/import error"

    if exception == "ValueError" or "invalid input" in msg or "validation" in msg:
        return "Input validation error"

    if exception == "TypeError":
        return "Type error"

    if any(term in msg for term in (
        "initialization failed", "initialisation failed",
        "startup failed", "failed to initialize", "failed to initialise",
        "service failed to start"
    )):
        return "Startup/initialization error"

    if "retry failed" in msg or "operation failed" in msg:
        return "Application operation error"

    if exception:
        return exception

    if any(x in msg for x in AUTH_TERMS):
        return "Authentication error"

    if any(x in msg for x in API_TERMS):
        return "HTTP/API error"

    if any(x in msg for x in NETWORK_TERMS):
        return "Connection error"

    if any(x in msg for x in IMPORT_TERMS):
        return "Dependency/import error"

    if any(x in msg for x in FILE_TERMS):
        return "File system error"

    return "Unknown error"



def _category(
    exception: Optional[str],
    message: str,
    context: List[str],
    allow_context_fallback: bool = False
) -> str:

    own = message.lower()
    surrounding = " ".join(context).lower()

    if exception in {
        "ModuleNotFoundError",
        "ImportError"
    } or any(phrase in own for phrase in (
        "no module named",
        "module not found",
        "cannot import",
        "can't import",
        "failed to import",
        "import error",
        "package not found",
        "dependency missing"
    )):
        return "Dependency"

    if exception in {
        "FileNotFoundError",
        "PermissionError",
        "IsADirectoryError",
        "NotADirectoryError"
    } or any(x in own for x in FILE_TERMS):
        return "File system"

    if (
        exception == "ValueError"
        or "invalid input" in own
        or "validation" in own
    ):
        return "Input validation"

    if any(x in own for x in AUTH_TERMS):
        return "Authentication"

    if any(x in own for x in API_TERMS):
        return "API"

    if any(term in own for term in (
        "initialization failed", "initialisation failed",
        "startup failed", "failed to initialize", "failed to initialise",
        "service failed to start"
    )):
        return "Application startup"

    if "retry failed" in own or "operation failed" in own:
        return "Application operation"

    has_db_in_message = any(
        x in own for x in DB_TERMS
    )

    has_db_in_context = any(
        x in surrounding for x in DB_TERMS
    )

    connection_problem = (
        exception in {
            "ConnectionError",
            "ConnectionRefusedError",
            "ConnectionResetError",
            "TimeoutError"
        }
        or any(
            x in own
            for x in (
                "connection",
                "refused",
                "timeout",
                "timed out",
                "unavailable",
                "connect"
            )
        )
    )

    # Explicit database evidence in the error itself.
    if has_db_in_message:
        return "Database"

    # Database evidence only in surrounding log context.
    if allow_context_fallback and has_db_in_context and connection_problem:
        return "Database connectivity"

    # Generic connection errors without database evidence.
    if (
        exception in {
            "ConnectionError",
            "ConnectionRefusedError",
            "ConnectionResetError",
            "TimeoutError"
        }
        or any(x in own for x in NETWORK_TERMS)
    ):
        return "Network"

    if exception:
        return "Python"

    return "General"


def _is_traceback_continuation(line: str) -> bool:
    stripped = line.strip()

    return (
        not stripped
        or TRACEBACK_FRAME_RE.match(line) is not None
        or line[:1].isspace()
        or stripped.startswith("During handling of the above exception")
        or stripped.startswith("The above exception was the direct cause")
        or stripped.startswith("...")
        or EXCEPTION_LINE_RE.match(stripped) is not None
    )


def parse_logs(
    log_text: str,
    context_window: int = 2
) -> Dict[str, object]:

    if not isinstance(log_text, str):
        raise TypeError("log_text must be a string")

    if context_window < 0:
        raise ValueError("context_window must be non-negative")

    # Ignore accidental blank padding around pasted/uploaded logs, while
    # preserving internal blank lines. Line numbers are relative to the
    # normalized log content, matching the existing parser contract.
    lines = log_text.splitlines()
    while lines and not lines[0].strip():
        lines.pop(0)
    while lines and not lines[-1].strip():
        lines.pop()

    events = []
    unrecognized = []
    consumed = set()
    blocks = []

    # -----------------------------
    # STEP 1: Find traceback blocks
    # -----------------------------

    i = 0

    while i < len(lines):

        if not TRACEBACK_HEADER_RE.match(lines[i]):
            i += 1
            continue

        start = i
        j = i + 1
        frames = []
        terminal = None

        while j < len(lines):

            terminal_match = EXCEPTION_LINE_RE.match(
                lines[j].strip()
            )

            if terminal_match:
                terminal = terminal_match
                j += 1
                break

            if not _is_traceback_continuation(lines[j]):
                break

            frame = TRACEBACK_FRAME_RE.match(lines[j])

            if frame:
                frames.append({
                    "file": frame.group("file"),
                    "line": int(frame.group("line")),
                    "function": frame.group("function")
                })

            j += 1

        indices = list(range(start, j))

        blocks.append({
            "start": start,
            "end": j,
            "indices": indices,
            "text": "\n".join(lines[start:j]),
            "frames": frames,
            "exception": terminal.group(1) if terminal else None,
            "exception_message": terminal.group(2).strip() if terminal else None
        })

        consumed.update(indices)
        i = max(j, i + 1)

    # -----------------------------
    # STEP 2: Attach tracebacks
    # -----------------------------

    block_for_event = {}
    standalone_blocks = []

    for block in blocks:

        target = None

        for candidate in range(block["start"] - 1, -1, -1):

            if candidate in consumed:
                continue

            line = lines[candidate]
            severity = SEVERITY_RE.search(line)
            exception = EXCEPTION_RE.search(line)

            if (
                severity
                and severity.group(1).upper() in {
                    "ERROR", "CRITICAL", "FATAL"
                }
            ) or exception:

                target = candidate
                break

            if line.strip():
                break

        if target is None:
            standalone_blocks.append(block)
        else:
            block_for_event[target] = block

    # -----------------------------
    # STEP 3: Parse normal events
    # -----------------------------

    for index, line in enumerate(lines):

        if index in consumed:
            continue

        severity_match = SEVERITY_RE.search(line)

        severity = (
            severity_match.group(1).upper()
            if severity_match else None
        )

        if severity == "WARN":
            severity = "WARNING"

        exception, exception_message = _exception_details(line)

        block = block_for_event.get(index)
        # If the attached traceback ends with the same exception type, retain
        # its more detailed terminal message as exception_message. Do not
        # replace the exception parsed from the log event's own line.
        if (
            block
            and block.get("exception")
            and exception == block.get("exception")
            and block.get("exception_message")
        ):
            exception_message = block["exception_message"]

        if severity is None and exception is None:

            unrecognized.append({
                "line_number": index + 1,
                "content": line,
                "kind": (
                    "redacted_sensitive_line"
                    if REDACTED_RE.search(line)
                    else "unstructured_text"
                )
            })

            continue

        start = max(0, index - context_window)
        end = min(len(lines), index + context_window + 1)

        context = lines[start:end]

        if block:

            context = lines[start:block["end"]]

            # The traceback terminal exception is evidence about the
            # attached failure, but must not overwrite an exception parsed
            # from the log event's own line. This prevents a generic
            # "initialization failed" event from becoming a duplicate
            # ModuleNotFoundError event.

        message = line.strip()

        # Only failure-level events or events containing an actual
        # exception should receive error details. INFO and WARNING
        # events remain visible without being mislabeled as errors.
        is_failure_event = (
            severity in {"ERROR", "CRITICAL", "FATAL"}
            or exception is not None
            or block is not None
        )

        if is_failure_event:
            error_message = exception_message or message
            error_type = _error_type(exception, error_message)
            if (
                error_type == "Unknown error"
                and block
                and block.get("exception")
            ):
                # Keep the event's own classification, but use a
                # traceback-derived classification only as supporting
                # metadata for downstream analysis.
                error_type = _error_type(
                    block["exception"], block.get("exception_message") or ""
                )
        else:
            error_message = None
            error_type = None

        # Informational and warning records provide context, but should not
        # inherit a failure category merely because nearby lines mention one.
        if not is_failure_event:
            category = "General"
        else:
            traceback_evidence = (
                (block.get("exception_message") or "") if block else ""
            )
            category = _category(
                exception or (block.get("exception") if block else None),
                " ".join((message, exception_message or "", traceback_evidence)),
                context,
                allow_context_fallback=True
            )

        event = {
            "line_number": index + 1,
            "timestamp": _timestamp(line),
            "severity": severity or ("ERROR" if block else None),
            "exception": exception,
            "exception_message": exception_message,
            "error_type": error_type,
            "error_message": error_message,
            "message": message,
            "category": category,
            "context": context,
            # Exact, line-numbered source excerpt from the redacted input.
            # Keep this separate from `context` for backwards compatibility.
            "source_lines": [
                {"line_number": line_index + 1, "content": lines[line_index]}
                for line_index in range(start, (block["end"] if block else end))
            ]
        }

        if block:

            event.update({
                "traceback": block["text"],
                "traceback_exception": block["exception"],
                "traceback_exception_message": block["exception_message"],
                "traceback_line_numbers": [
                    x + 1 for x in block["indices"]
                ],
                "traceback_line_range": [
                    block["start"] + 1,
                    block["end"]
                ],
                "traceback_frames": block["frames"]
            })

            if block["frames"]:

                last = block["frames"][-1]

                event.update({
                    "traceback_file": last["file"],
                    "traceback_function": last["function"],
                    "traceback_code_line": last["line"]
                })

        events.append(event)

    # -----------------------------
    # STEP 4: Standalone tracebacks
    # -----------------------------

    for block in standalone_blocks:

        exception = block["exception"]

        message = (
            block["exception_message"]
            or block["text"].splitlines()[-1]
        )

        context = lines[
            max(0, block["start"] - context_window):block["end"]
        ]

        event = {
            "line_number": block["start"] + 1,
            "timestamp": None,
            "severity": "ERROR",
            "exception": exception,
            "exception_message": block["exception_message"],
            "error_type": _error_type(exception, message),
            "error_message": message,
            "message": message,
            "category": _category(
                exception, message, context,
                allow_context_fallback=True
            ),
            "context": context,
            "source_lines": [
                {"line_number": line_index + 1, "content": lines[line_index]}
                for line_index in range(max(0, block["start"] - context_window), block["end"])
            ],
            "traceback": block["text"],
            "traceback_exception": block["exception"],
            "traceback_exception_message": block["exception_message"],
            "traceback_line_numbers": [
                x + 1 for x in block["indices"]
            ],
            "traceback_line_range": [
                block["start"] + 1,
                block["end"]
            ],
            "traceback_frames": block["frames"]
        }

        if block["frames"]:

            last = block["frames"][-1]

            event.update({
                "traceback_file": last["file"],
                "traceback_function": last["function"],
                "traceback_code_line": last["line"]
            })

        events.append(event)

    events.sort(key=lambda e: e["line_number"])

    blank_lines = [
        n + 1
        for n, line in enumerate(lines)
        if not line.strip()
    ]

    return {
        "total_lines": len(lines),
        "events": events,
        "unrecognized_lines": unrecognized,
        "blank_line_numbers": blank_lines
    }
