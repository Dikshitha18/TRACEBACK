
import json
import streamlit as st

from redact import redact_secrets
from log_parser import parse_logs
from failure_chain import analyze_failure_chain
from retriever import KnowledgeRetriever

MAX_FILE_BYTES = 1024 * 1024
FAILURE_LEVELS = {"ERROR", "CRITICAL", "FATAL"}
@st.cache_resource
def load_retriever():
    """Load and cache the TRACEBACK knowledge retriever."""
    return KnowledgeRetriever(top_k=3)
    
def is_supported_error_event(event):
    """Return whether an event matches an error family covered by the KB.

    This is a conservative MVP gate, not proof that a retrieved document
    explains the specific incident. The retriever's similarity threshold
    still determines whether documentation is returned.
    """
    supported_exceptions = {
        "ModuleNotFoundError",
        "ImportError",
        "FileNotFoundError",
        "PermissionError",
        "TypeError",
        "ValueError",
        "KeyError",
        "IndexError",
        "AttributeError",
        "ConnectionRefusedError",
    }

    exception = event.get("exception")
    if exception in supported_exceptions:
        return True

    message = (
        event.get("exception_message")
        or event.get("error_message")
        or event.get("message")
        or ""
    ).lower()

    supported_signals = (
        "no module named",
        "cannot import name",
        "file not found",
        "no such file",
        "permission denied",
        "access is denied",
        "unsupported operand",
        "invalid literal",
        "keyerror",
        "list index out of range",
        "has no attribute",
        "connection refused",
        "connection timed out",
        "database connection",
        "secret_key",
        "environment variable",
        "401",
        "403",
        "500",
        "validation error",
        "field required",
    )
    return any(signal in message for signal in supported_signals)


def build_error_query(event):
    """Build a focused retrieval query from a parsed error event."""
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


def get_unique_error_queries(error_events):
    """Group identical errors while preserving source line numbers."""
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
            # If any occurrence in an identical group is recognized, retain
            # that classification for the grouped recommendation.
            grouped[signature]["supported_error"] = (
                grouped[signature]["supported_error"] or supported
            )

        line_number = event.get("line_number")
        if line_number is not None:
            grouped[signature]["line_numbers"].append(line_number)

    return list(grouped.values())


def retrieve_troubleshooting_docs(retriever, unique_errors):
    """Retrieve KB documents only for events passing the support gate."""
    recommendations = []

    for error in unique_errors:
        supported = error.get("supported_error", False)

        if supported:
            response = retriever.search(error["query"])
            documents = response.get("results", [])
            sufficient_found = response.get(
                "sufficient_documentation_found", bool(documents)
            )
        else:
            documents = []
            sufficient_found = False

        recommendations.append({
            "query": error["query"],
            "line_numbers": error["line_numbers"],
            "error_type": error["error_type"],
            "exception": error["exception"],
            "category": error["category"],
            "message": error["message"],
            "documents": documents,
            "sufficient_documentation_found": sufficient_found,
            "supported_error": supported,
        })

    return recommendations

st.set_page_config(
    page_title="TRACEBACK | AI Log Investigator",
    layout="wide"
)

st.title("🔍 TRACEBACK")

st.subheader("Evidence-Grounded AI Log Investigator")

st.caption(
    "Investigate application logs, preserve line-level evidence, "
    "and distinguish observations from hypotheses."
)

st.info(
    "Redaction is pattern-based and not exhaustive. "
    "Use dummy credentials for testing, review the redacted preview, "
    "and upload only logs you are authorized to share."
)


with st.container(border=True):

    st.header("📂 Log input")

    pasted_logs = st.text_area(
        "Paste application logs",
        height=220,
        placeholder="Paste Python or application logs here..."
    )

    uploaded_file = st.file_uploader(
        "Or upload a .log or .txt file (maximum 1 MB)",
        type=["log", "txt"]
    )

    analyze = st.button(
        "Analyze logs",
        type="primary",
        use_container_width=True
    )
if analyze:

    raw_logs = None

    if uploaded_file is not None:

        data = uploaded_file.getvalue()

        if len(data) > MAX_FILE_BYTES:

            st.error(
                "The uploaded file exceeds the 1 MB limit."
            )

        else:

            try:
                raw_logs = data.decode("utf-8-sig")

            except UnicodeDecodeError:

                st.error(
                    "The file is not valid UTF-8 text."
                )

    elif pasted_logs.strip():

        raw_logs = pasted_logs

    else:

        st.warning(
            "Paste logs or upload a file first."
        )

    if raw_logs is not None:

        if not raw_logs.strip():

            st.warning(
                "The supplied log is empty or contains only whitespace."
            )

        else:

            # -----------------------------
            # STEP 1: REDACTION
            # -----------------------------

            safe_logs, redaction_counts = redact_secrets(
                raw_logs
            )

            # -----------------------------
            # STEP 2: PARSING
            # -----------------------------

            parsed = parse_logs(safe_logs)

            events = parsed["events"]

            failures = analyze_failure_chain(events)

            error_events = [
                e for e in events
                if e.get("severity") in FAILURE_LEVELS
            ]
            troubleshooting_recommendations = []
            retrieval_error = None

            if error_events:
                try:
                    retriever = load_retriever()
                    unique_errors = get_unique_error_queries(error_events)
                    troubleshooting_recommendations = (
                        retrieve_troubleshooting_docs(
                            retriever,
                            unique_errors
                        )
                    )
                except Exception as exc:
                    import traceback
                    retrieval_error = type(exc).__name__
                    print(traceback.format_exc())


            warning_events = [
                e for e in events
                if e.get("severity") == "WARNING"
            ]

            info_events = [
                e for e in events
                if e.get("severity") == "INFO"
            ]

            # -----------------------------
            # PRIVACY AND SECURITY
            # -----------------------------

            st.divider()

            st.header("🔐 Privacy & redaction")

            total_redacted = sum(
                redaction_counts.values()
            )

            c1, c2, c3 = st.columns(3)

            c1.metric(
                "Values redacted",
                total_redacted
            )

            c2.metric(
                "Categories matched",
                sum(
                    value > 0
                    for value in redaction_counts.values()
                )
            )

            c3.metric(
                "Input lines",
                parsed["total_lines"]
            )

            nonzero = {
                key: value
                for key, value in redaction_counts.items()
                if value
            }

            if nonzero:

                for key, count in nonzero.items():

                    st.write(
                        f"**{key.replace('_', ' ').title()}:** {count}"
                    )

            else:

                st.caption(
                    "No configured redaction pattern matched this log."
                )

            st.caption(
                "A zero count does not prove that a log contains no secrets. "
                "Review the preview manually."
            )

            with st.expander(
                "View redacted log preview",
                expanded=True
            ):

                st.code(
                    safe_logs,
                    language="text"
                )

            st.download_button(
                "Download redacted log",
                safe_logs,
                "traceback_redacted.log",
                "text/plain"
            )

            # -----------------------------
            # LOG INTELLIGENCE
            # -----------------------------

            st.divider()

            st.header("📊 Log intelligence")

            metrics = st.columns(6)

            metric_values = [
                ("Total lines", parsed["total_lines"]),
                ("Structured events", len(events)),
                ("INFO", len(info_events)),
                ("Warnings", len(warning_events)),
                ("Errors", len(error_events)),
                (
                    "Unstructured",
                    len(parsed["unrecognized_lines"])
                )
            ]

            for col, (label, value) in zip(
                metrics,
                metric_values
            ):

                col.metric(label, value)

            if parsed["blank_line_numbers"]:

                st.caption(
                    "Blank lines preserved at: "
                    + ", ".join(
                        map(str, parsed["blank_line_numbers"])
                    )
                )

            # -----------------------------
            # EVENT DETAILS
            # -----------------------------

            if events:

                st.subheader("Structured events")

                for event in events:

                    severity = (
                        event.get("severity") or "EXCEPTION"
                    )

                    title = (
                        f"Line {event['line_number']} · "
                        f"{severity} · "
                        f"{event.get('message', '')[:90]}"
                    )

                    with st.expander(title):

                        st.write(
                            "**Timestamp:**",
                            event.get("timestamp") or "Not detected"
                        )

                        st.write(
                            "**Exception:**",
                            event.get("exception") or "Not identified"
                        )

                        st.write(
                            "**Exception message:**",
                            event.get("exception_message")
                            or "Not separately identified"
                        )

                        st.write(
                            "**Error type:**",
                            event.get("error_type") or "Unknown error"
                        )

                        st.write(
                            "**Category:**",
                            event.get("category") or "General"
                        )

                        st.write(
                            "**Error message:**",
                            event.get("error_message")
                            or event.get("message")
                        )

                        if event.get("traceback"):

                            st.write(
                                "**Traceback source:**",
                                (
                                    f"Log lines "
                                    f"{event['traceback_line_range'][0]}–"
                                    f"{event['traceback_line_range'][1]}"
                                )
                            )

                            st.write(
                                "**File:**",
                                event.get("traceback_file") or "Not identified"
                            )

                            st.write(
                                "**Function:**",
                                event.get("traceback_function") or "Not identified"
                            )

                            st.write(
                                "**Code line:**",
                                event.get("traceback_code_line") or "Not identified"
                            )

                            st.code(
                                event["traceback"],
                                language="python"
                            )

                        st.write("**Context:**")

                        st.code(
                            "\n".join(event.get("context", [])),
                            language="text"
                        )

            else:

                st.info(
                    "No structured events were recognized. "
                    "Unstructured lines remain available below."
                )

            # -----------------------------
            # FAILURE ANALYSIS
            # -----------------------------

            st.divider()

            st.header("🔗 Failure analysis")

            first = failures["first_observed_failure"]

            if first:

                st.subheader("First observed failure")

                st.error(
                    first.get("message")
                    or first.get("error_message")
                    or "Error"
                )

                st.write(
                    f"**Original log line:** {first['line_number']}"
                )

                st.write(
                    "**Exception:**",
                    first.get("exception") or "Not identified"
                )

                st.write(
                    "**Error type:**",
                    first.get("error_type") or "Unknown error"
                )

                st.write(
                    "**Category:**",
                    first.get("category") or "General"
                )

                st.caption(
                    "First observed failure is not necessarily the root cause."
                )

                # Timeline

                st.subheader("Failure timeline")

                for item in failures["failure_sequence"]:

                    with st.container(border=True):

                        st.write(
                            f"**Line {item['line_number']} · "
                            f"{item['classification']}**"
                        )

                        st.write(
                            item.get("message")
                            or item.get("error_message")
                        )

                        st.caption(
                            item["relationship"]
                        )

                # Repeated errors

                st.subheader("Repeated errors")

                repeated = failures["repeated_errors"]

                if repeated:

                    for item in repeated:

                        st.warning(
                            f"{item['error_type']} · "
                            f"{item['category']} · "
                            f"{item['count']} occurrences"
                        )

                        st.write(
                            "**Message:**",
                            item["error_message"]
                        )

                        st.write(
                            "**Lines:**",
                            item["line_numbers"]
                        )

                        st.write(
                            "**First occurrence:**",
                            item["first_occurrence"]
                        )

                        st.write(
                            "**Last occurrence:**",
                            item["last_occurrence"]
                        )

                else:

                    st.success(
                        "No repeated error signatures found."
                    )

            else:

                st.info(
                    "No ERROR, CRITICAL or FATAL events were detected."
                )

            # -----------------------------
            # TROUBLESHOOTING RECOMMENDATIONS
            # -----------------------------

            st.divider()

            st.header("📚 Evidence-based troubleshooting")

            st.caption(
                "Recommendations are retrieved from the TRACEBACK knowledge base. "
                "They are supporting documentation, not confirmed diagnoses."
            )

            if retrieval_error:

                st.warning(
                    "Documentation retrieval could not be completed. "
                    "The rest of the log investigation is still available."
                )

                st.caption(f"Error type: {retrieval_error}")

            elif not error_events:

                st.info(
                    "No errors were detected. Troubleshooting recommendations "
                    "are therefore not required."
                )

            elif not troubleshooting_recommendations:

                st.info("No searchable error queries could be constructed.")

            else:

                for index, recommendation in enumerate(
                    troubleshooting_recommendations,
                    start=1
                ):

                    lines = ", ".join(
                        str(number)
                        for number in recommendation["line_numbers"]
                    )

                    title = (
                        f"Error {index} · "
                        f"Lines {lines} · "
                        f"{recommendation['error_type'] or 'Unknown error'}"
                    )

                    with st.expander(title):

                        st.write("**Search query:**")
                        st.code(recommendation["query"])

                        documents = recommendation["documents"]

                        if not documents:
                            if not recommendation["supported_error"]:
                                st.info(
                                    "This exception type is not currently covered by "
                                    "the TRACEBACK knowledge base. No troubleshooting "
                                    "documents have been recommended."
                                    )
                            else:
                                st.info(
                                    "No sufficiently relevant documentation was found "
                                    "for this error."
                                    )

                            

                        else:

                            for rank, document in enumerate(
                                documents,
                                start=1
                            ):

                                st.markdown(
                                    f"### {rank}. {document['title']}"
                                )

                                st.caption(
                                    f"Document ID: {document['id']} · "
                                    f"Category: {document['category']} · "
                                    f"Similarity: "
                                    f"{document['similarity_score']:.4f}"
                                )

                                st.write("**Explanation**")
                                st.write(
                                    document.get("explanation")
                                    or "No explanation available."
                                )

                                st.write("**Common causes**")
                                st.write(
                                    document.get("common_causes")
                                    or "Not documented."
                                )

                                st.write("**Investigation steps**")
                                st.write(
                                    document.get("investigation_steps")
                                    or "Not documented."
                                )

                                source_url = document.get("source_url")

                                if source_url:
                                    st.markdown(
                                        f"[Open official documentation]({source_url})"
                                    )

                                if rank < len(documents):
                                    st.divider()

            st.caption(
                "Similarity scores measure text relevance, not the probability "
                "that a document explains the actual failure. "
                "The configured retrieval threshold is 0.30."
            )

            # -----------------------------
            # OTHER LOG LINES
            # -----------------------------

            st.divider()

            st.header("📝 Other log lines")

            unrecognized = parsed["unrecognized_lines"]

            redacted_lines = [
                item for item in unrecognized
                if item.get("kind") == "redacted_sensitive_line"
            ]

            plain_lines = [
                item for item in unrecognized
                if item.get("kind") != "redacted_sensitive_line"
            ]

            a, b = st.columns(2)

            a.metric(
                "Redacted sensitive lines",
                len(redacted_lines)
            )

            b.metric(
                "Other unstructured lines",
                len(plain_lines)
            )

            if redacted_lines:

                with st.expander(
                    "View redacted sensitive-value lines"
                ):

                    for item in redacted_lines:

                        st.text(
                            f"Line {item['line_number']}: "
                            f"{item['content']}"
                        )

            if plain_lines:

                with st.expander(
                    "View other unstructured lines"
                ):

                    for item in plain_lines:

                        st.text(
                            f"Line {item['line_number']}: "
                            f"{item['content']}"
                        )

            # -----------------------------
            # EXPORT REPORT
            # -----------------------------

            report = {
                "redaction_summary": redaction_counts,
                "total_lines": parsed["total_lines"],
                "blank_line_numbers": parsed["blank_line_numbers"],
                "events": events,
                "failure_analysis": failures,
                "unrecognized_lines": unrecognized,
                "troubleshooting_recommendations": (
                    troubleshooting_recommendations
                )
            }

            st.download_button(
                "Download investigation report (JSON)",
                json.dumps(
                    report,
                    indent=2,
                    ensure_ascii=False
                ),
                "traceback_report.json",
                "application/json"
            )

            st.success(
                "Log investigation completed. "
                "Review evidence before drawing conclusions."
            )
