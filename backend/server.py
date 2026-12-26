import json
import logging
import os
import sqlite3
from datetime import datetime, timezone

from flask import Flask, jsonify, request
from flask_cors import CORS
from werkzeug.exceptions import RequestEntityTooLarge

from redact import redact_secrets
from log_parser import parse_logs
from failure_chain import analyze_failure_chain
from retriever import KnowledgeRetriever


# --------------------------------------------------
# APPLICATION CONFIGURATION
# --------------------------------------------------

app = Flask(__name__)
MAX_FILE_BYTES = 1024 * 1024
FAILURE_LEVELS = {"ERROR", "CRITICAL", "FATAL"}
app.config["MAX_CONTENT_LENGTH"] = MAX_FILE_BYTES
CORS(app)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("traceback")

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "traceback_history.db")
_retriever = None


# --------------------------------------------------
# DATABASE
# --------------------------------------------------

def get_db_connection():
    connection = sqlite3.connect(DB_PATH, timeout=10)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database():
    with get_db_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS investigations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL,
                created_at TEXT NOT NULL,
                status TEXT NOT NULL,
                total_lines INTEGER NOT NULL DEFAULT 0,
                total_events INTEGER NOT NULL DEFAULT 0,
                total_errors INTEGER NOT NULL DEFAULT 0,
                unique_errors INTEGER NOT NULL DEFAULT 0,
                primary_error TEXT,
                report_json TEXT NOT NULL
            )
        """)
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_investigations_created "
            "ON investigations(created_at DESC)"
        )


def save_investigation(report):
    summary = report.get("summary", {})
    failure_analysis = report.get("failure_analysis", {})
    first_failure = (
        failure_analysis.get("first_observed_failure")
        if isinstance(failure_analysis, dict)
        else None
    )
    if not first_failure and isinstance(failure_analysis, dict):
        failures = failure_analysis.get("failures", [])
        first_failure = failures[0] if failures else None

    primary_error = None
    if isinstance(first_failure, dict):
        primary_error = (
            first_failure.get("error_type")
            or first_failure.get("exception")
            or first_failure.get("error_message")
        )

    created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with get_db_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO investigations (
                filename, created_at, status, total_lines, total_events,
                total_errors, unique_errors, primary_error, report_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                report.get("filename") or "uploaded-log",
                created_at,
                "Completed",
                int(summary.get("total_lines", 0)),
                int(summary.get("total_events", 0)),
                int(summary.get("total_errors", 0)),
                int(summary.get("unique_errors", 0)),
                primary_error,
                json.dumps(report, ensure_ascii=False),
            ),
        )
        return cursor.lastrowid, created_at


def row_to_summary(row):
    return {
        "id": row["id"],
        "filename": row["filename"],
        "created_at": row["created_at"],
        "status": row["status"],
        "total_lines": row["total_lines"],
        "total_events": row["total_events"],
        "total_errors": row["total_errors"],
        "unique_errors": row["unique_errors"],
        "primary_error": row["primary_error"],
    }


initialize_database()


# --------------------------------------------------
# RETRIEVAL HELPERS
# --------------------------------------------------

def get_retriever():
    global _retriever
    if _retriever is None:
        logger.info("Loading TRACEBACK knowledge retriever...")
        _retriever = KnowledgeRetriever(top_k=3)
    return _retriever


def is_supported_error_event(event):
    supported_exceptions = {
        "ModuleNotFoundError", "ImportError", "FileNotFoundError",
        "PermissionError", "TypeError", "ValueError", "KeyError",
        "IndexError", "AttributeError", "ConnectionRefusedError",
    }
    if event.get("exception") in supported_exceptions:
        return True

    message = (
        event.get("exception_message")
        or event.get("error_message")
        or event.get("message")
        or ""
    ).lower()
    supported_signals = (
        "no module named", "cannot import name", "file not found",
        "no such file", "permission denied", "access is denied",
        "unsupported operand", "invalid literal", "keyerror",
        "list index out of range", "has no attribute",
        "connection refused", "connection timed out",
        "database connection", "secret_key", "environment variable",
        "401", "403", "500", "validation error", "field required",
    )
    return any(signal in message for signal in supported_signals)


def build_error_query(event):
    parts = []
    exception = event.get("exception")
    error_type = event.get("error_type")
    error_message = (
        event.get("exception_message")
        or event.get("error_message")
        or event.get("message")
    )
    category = event.get("category")

    if exception:
        parts.append(exception)
    if error_type and error_type != exception:
        parts.append(error_type)
    if error_message:
        parts.append(error_message)
    if category:
        parts.append(f"Category: {category}")
    return " ".join(str(part) for part in parts if part).strip()


def get_corroborating_line_numbers(failure_analysis):
    """Find failure entries explicitly corroborated by an earlier exception."""
    if not isinstance(failure_analysis, dict):
        return set()
    sequence = failure_analysis.get("failure_sequence", [])
    if not isinstance(sequence, list):
        return set()
    return {
        item.get("line_number")
        for item in sequence
        if isinstance(item, dict)
        and str(item.get("classification", "")).strip().lower()
        == "traceback corroborates earlier failure"
        and item.get("line_number") is not None
    }


def get_unique_error_queries(error_events):
    grouped = {}
    for event in error_events:
        query = build_error_query(event)
        if not query:
            continue

        signature = " ".join(query.lower().split())
        supported = is_supported_error_event(event)
        if signature not in grouped:
            grouped[signature] = {
                "query": query,
                "line_numbers": [],
                "error_type": event.get("error_type"),
                "exception": event.get("exception"),
                "category": event.get("category"),
                "message": (
                    event.get("exception_message")
                    or event.get("error_message")
                    or event.get("message")
                ),
                "supported_error": supported,
            }
        else:
            grouped[signature]["supported_error"] = (
                grouped[signature]["supported_error"] or supported
            )

        line_number = event.get("line_number")
        if line_number is not None:
            grouped[signature]["line_numbers"].append(line_number)

    return list(grouped.values())


def get_recommendation_queries(unique_errors):
    """
    Group closely related database-connection events for documentation lookup.

    This affects recommendation presentation only. It does not change the
    independent-error count or the failure-chain events and line numbers.
    """
    grouped = []
    database_connection_group = None

    for error in unique_errors:
        category = str(error.get("category") or "").strip().lower()
        query = str(error.get("query") or "")
        query_lower = query.lower()

        is_database_connection = (
            category == "database"
            and any(signal in query_lower for signal in (
                "connection refused",
                "connectionrefusederror",
                "database connection",
                "connection failed",
                "connection timeout",
                "connection timed out",
                "retry",
                "retries",
            ))
        )

        if not is_database_connection:
            grouped.append(dict(error))
            continue

        if database_connection_group is None:
            database_connection_group = dict(error)
            database_connection_group["line_numbers"] = list(
                error.get("line_numbers", [])
            )
            database_connection_group["query_parts"] = [query]
            database_connection_group["messages"] = [
                str(error.get("message"))
            ] if error.get("message") else []
            grouped.append(database_connection_group)
        else:
            if query and query not in database_connection_group["query_parts"]:
                database_connection_group["query_parts"].append(query)
            for line_number in error.get("line_numbers", []):
                if line_number not in database_connection_group["line_numbers"]:
                    database_connection_group["line_numbers"].append(line_number)
            message = error.get("message")
            if message and str(message) not in database_connection_group["messages"]:
                database_connection_group["messages"].append(str(message))
            database_connection_group["supported_error"] = (
                database_connection_group["supported_error"]
                or error.get("supported_error", False)
            )

    for error in grouped:
        if "query_parts" in error:
            error["query"] = " Related database connection evidence: ".join(
                error.pop("query_parts")
            )
            messages = error.pop("messages")
            if messages:
                error["message"] = " | ".join(messages)
            error["line_numbers"] = sorted(
                error["line_numbers"],
                key=lambda value: (not isinstance(value, (int, float)), value)
            )

    return grouped


def retrieve_troubleshooting_docs(unique_errors):
    """Return only recommendations backed by sufficiently relevant KB docs."""
    recommendations = []
    for error in unique_errors:
        if not error["supported_error"]:
            continue
        response = get_retriever().search(error["query"])
        documents = response.get("results", [])
        sufficient_found = response.get(
            "sufficient_documentation_found", bool(documents)
        )
        if not sufficient_found or not documents:
            continue
        recommendations.append({
            "query": error["query"],
            "line_numbers": error["line_numbers"],
            "error_type": error["error_type"],
            "exception": error["exception"],
            "category": error["category"],
            "message": error["message"],
            "documents": documents,
            "sufficient_documentation_found": True,
            "supported_error": True,
        })
    return recommendations


# --------------------------------------------------
# BASIC ENDPOINTS
# --------------------------------------------------

@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "application": "TRACEBACK",
        "message": "TRACEBACK backend is running!",
        "status": "success",
    })


@app.route("/api/health", methods=["GET"])
def health_check():
    return jsonify({"status": "healthy", "service": "TRACEBACK API"})


# --------------------------------------------------
# INVESTIGATION HISTORY API
# --------------------------------------------------

@app.route("/api/investigations", methods=["GET"])
def list_investigations():
    search = request.args.get("search", "").strip().lower()
    limit = min(max(request.args.get("limit", default=100, type=int), 1), 250)

    query = """
        SELECT id, filename, created_at, status, total_lines, total_events,
               total_errors, unique_errors, primary_error
        FROM investigations
    """
    params = []
    if search:
        query += " WHERE LOWER(filename) LIKE ? OR LOWER(COALESCE(primary_error, '')) LIKE ?"
        params.extend([f"%{search}%", f"%{search}%"])
    query += " ORDER BY created_at DESC, id DESC LIMIT ?"
    params.append(limit)

    with get_db_connection() as connection:
        rows = connection.execute(query, params).fetchall()

    return jsonify({"status": "success", "investigations": [row_to_summary(r) for r in rows]})


@app.route("/api/investigations/<int:investigation_id>", methods=["GET"])
def get_investigation(investigation_id):
    with get_db_connection() as connection:
        row = connection.execute(
            "SELECT id, filename, created_at, report_json FROM investigations WHERE id = ?",
            (investigation_id,),
        ).fetchone()

    if row is None:
        return jsonify({"status": "error", "message": "Investigation not found."}), 404

    return jsonify({
        "status": "success",
        "id": row["id"],
        "filename": row["filename"],
        "created_at": row["created_at"],
        "report": json.loads(row["report_json"]),
    })


@app.route("/api/investigations/<int:investigation_id>", methods=["DELETE"])
def delete_investigation(investigation_id):
    with get_db_connection() as connection:
        cursor = connection.execute(
            "DELETE FROM investigations WHERE id = ?", (investigation_id,)
        )
        deleted = cursor.rowcount

    if not deleted:
        return jsonify({"status": "error", "message": "Investigation not found."}), 404
    return jsonify({"status": "success", "message": "Investigation deleted."})


@app.route("/api/stats", methods=["GET"])
def investigation_stats():
    with get_db_connection() as connection:
        row = connection.execute("""
            SELECT COUNT(*) AS investigations,
                   COALESCE(SUM(total_errors), 0) AS errors_detected,
                   COALESCE(SUM(unique_errors), 0) AS unique_errors,
                   COALESCE(SUM(total_lines), 0) AS lines_processed
            FROM investigations
        """).fetchone()

    return jsonify({"status": "success", "stats": dict(row)})


@app.route("/api/analytics", methods=["GET"])
def investigation_analytics():
    """Build dashboard aggregates from the reports already stored in SQLite."""
    with get_db_connection() as connection:
        rows = connection.execute("""
            SELECT id, filename, created_at, total_lines, total_events,
                   total_errors, report_json
            FROM investigations
            ORDER BY created_at DESC, id DESC
        """).fetchall()

    severity_counts = {"CRITICAL": 0, "FATAL": 0, "ERROR": 0, "WARNING": 0, "INFO": 0, "OTHER": 0}
    error_types = {}
    categories = {}
    daily = {}
    files = []

    for row in rows:
        created_at = row["created_at"] or ""
        day = created_at[:10] if len(created_at) >= 10 else "Unknown"
        if day != "Unknown":
            bucket = daily.setdefault(day, {"date": day, "investigations": 0, "errors": 0, "lines": 0})
            bucket["investigations"] += 1
            bucket["errors"] += int(row["total_errors"] or 0)
            bucket["lines"] += int(row["total_lines"] or 0)

        files.append({
            "id": row["id"],
            "filename": row["filename"],
            "created_at": created_at,
            "total_errors": int(row["total_errors"] or 0),
            "total_lines": int(row["total_lines"] or 0),
        })

        try:
            report = json.loads(row["report_json"] or "{}")
        except (TypeError, json.JSONDecodeError):
            report = {}

        for event in report.get("events", []) if isinstance(report, dict) else []:
            if not isinstance(event, dict):
                continue

            severity = str(event.get("severity") or "OTHER").upper()
            if severity not in severity_counts:
                severity = "OTHER"
            severity_counts[severity] += 1

            if severity in FAILURE_LEVELS:
                error_name = (
                    event.get("exception")
                    or event.get("error_type")
                    or event.get("error_message")
                    or event.get("message")
                    or "Unclassified error"
                )
                error_name = str(error_name).strip()[:120] or "Unclassified error"
                error_types[error_name] = error_types.get(error_name, 0) + 1

                category = str(event.get("category") or "Uncategorized").strip()
                categories[category] = categories.get(category, 0) + 1

    daily_activity = sorted(daily.values(), key=lambda item: item["date"])[-14:]
    top_errors = [
        {"name": name, "count": count}
        for name, count in sorted(error_types.items(), key=lambda item: (-item[1], item[0]))[:8]
    ]
    top_categories = [
        {"name": name, "count": count}
        for name, count in sorted(categories.items(), key=lambda item: (-item[1], item[0]))[:8]
    ]

    totals = {
        "investigations": len(rows),
        "errors_detected": sum(int(row["total_errors"] or 0) for row in rows),
        "lines_processed": sum(int(row["total_lines"] or 0) for row in rows),
        "events_processed": sum(int(row["total_events"] or 0) for row in rows),
        "unique_error_types": len(error_types),
    }

    return jsonify({
        "status": "success",
        "totals": totals,
        "severity": [{"name": name, "count": count} for name, count in severity_counts.items() if count],
        "daily_activity": daily_activity,
        "top_errors": top_errors,
        "top_categories": top_categories,
        "recent_files": files[:5],
        "data_note": "Aggregates are calculated from saved investigations. Days without investigations are omitted.",
    })


# --------------------------------------------------
# KNOWLEDGE BASE API
# --------------------------------------------------

@app.route("/api/knowledge-base", methods=["GET"])
def knowledge_base():
    """Return curated troubleshooting documents for the frontend browser."""
    # server.py lives in the backend/ folder; the curated knowledge_base/
    # directory lives at the project root beside backend/.
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    documents_path = os.path.join(
        project_root,
        "knowledge_base",
        "documents.json",
    )

    try:
        with open(documents_path, "r", encoding="utf-8") as file:
            payload = json.load(file)

        if isinstance(payload, list):
            documents = payload
        elif isinstance(payload, dict):
            documents = payload.get("documents", [])
        else:
            documents = []

        if not isinstance(documents, list):
            raise ValueError("documents.json must contain a list of documents.")

        return jsonify({
            "status": "success",
            "documents": documents,
            "total": len(documents),
        })

    except FileNotFoundError:
        logger.exception("Knowledge base file was not found: %s", documents_path)
        return jsonify({
            "status": "error",
            "message": "Knowledge base file not found. Expected knowledge_base/documents.json.",
        }), 500
    except (json.JSONDecodeError, ValueError):
        logger.exception("Knowledge base file is invalid.")
        return jsonify({
            "status": "error",
            "message": "Knowledge base file contains invalid JSON or an unsupported structure.",
        }), 500



# --------------------------------------------------
# LOG INVESTIGATION ENDPOINT
# --------------------------------------------------

@app.route("/api/investigate", methods=["POST"])
def investigate():
    uploaded_file = request.files.get("file")
    if uploaded_file is None:
        return jsonify({
            "status": "error",
            "message": "Please upload a log file using the 'file' field.",
        }), 400

    filename = uploaded_file.filename or ""
    if not filename.lower().endswith((".log", ".txt")):
        return jsonify({
            "status": "error",
            "message": "Only .log and .txt files are supported.",
        }), 400

    file_bytes = uploaded_file.read(MAX_FILE_BYTES + 1)
    if len(file_bytes) > MAX_FILE_BYTES:
        return jsonify({
            "status": "error",
            "message": "File exceeds the 1 MB upload limit.",
        }), 413
    if not file_bytes:
        return jsonify({"status": "error", "message": "The uploaded file is empty."}), 400

    try:
        log_text = file_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        return jsonify({
            "status": "error",
            "message": "File must use UTF-8 text encoding.",
        }), 400

    try:
        redacted_text, redaction_summary = redact_secrets(log_text)
        parsed = parse_logs(redacted_text)
        events = parsed["events"]
        failure_analysis = analyze_failure_chain(events)
        error_events = [
            event for event in events
            if event.get("severity") in FAILURE_LEVELS
        ]

        # Preserve corroborating events, but exclude them from independent
        # error counts and duplicate knowledge-base retrieval.
        corroborating_line_numbers = get_corroborating_line_numbers(
            failure_analysis
        )
        independent_error_events = [
            event for event in error_events
            if event.get("line_number") not in corroborating_line_numbers
        ]
        unique_errors = get_unique_error_queries(independent_error_events)
        recommendation_queries = get_recommendation_queries(unique_errors)
        recommendations = retrieve_troubleshooting_docs(recommendation_queries)

        report = {
            "status": "success",
            "filename": filename,
            "summary": {
                "total_lines": parsed["total_lines"],
                "total_events": len(events),
                # Raw ERROR-level log entries, including corroborating events.
                "total_errors": len(error_events),
                # Independent unique errors, excluding corroborating events.
                "unique_errors": len(unique_errors),
                "corroborating_events": len(corroborating_line_numbers),
                "unrecognized_lines": len(parsed["unrecognized_lines"]),
                "blank_lines": len(parsed["blank_line_numbers"]),
            },
            "redaction": redaction_summary,
            "events": events,
            "unrecognized_lines": parsed["unrecognized_lines"],
            "blank_line_numbers": parsed["blank_line_numbers"],
            "failure_analysis": failure_analysis,
            "recommendations": recommendations,
        }

        investigation_id, created_at = save_investigation(report)
        report["investigation_id"] = investigation_id
        report["created_at"] = created_at

        # Update stored JSON with its generated ID and timestamp.
        with get_db_connection() as connection:
            connection.execute(
                "UPDATE investigations SET report_json = ? WHERE id = ?",
                (json.dumps(report, ensure_ascii=False), investigation_id),
            )

        return jsonify(report), 200

    except Exception:
        logger.exception("Investigation failed")
        return jsonify({
            "status": "error",
            "message": "The investigation could not be completed. Check the backend logs.",
        }), 500


# --------------------------------------------------
# ERROR HANDLERS
# --------------------------------------------------

@app.errorhandler(RequestEntityTooLarge)
def handle_large_file(error):
    return jsonify({
        "status": "error",
        "message": "File exceeds the 1 MB upload limit.",
    }), 413


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
