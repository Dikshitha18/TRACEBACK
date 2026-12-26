import { useRef, useState } from "react";
import {
  Accordion,
  AccordionDetails,
  AccordionSummary,
  Alert,
  Box,
  Button,
  Chip,
  CircularProgress,
  Divider,
  Paper,
  Stack,
  TextField,
  ToggleButton,
  ToggleButtonGroup,
  Typography,
} from "@mui/material";
import UploadFileOutlinedIcon from "@mui/icons-material/UploadFileOutlined";
import ContentPasteOutlinedIcon from "@mui/icons-material/ContentPasteOutlined";
import SearchOutlinedIcon from "@mui/icons-material/SearchOutlined";
import { investigateLog } from "../services/api";

const COLORS = {
  background: "#09090B",
  panel: "#111114",
  border: "#27272A",
  muted: "#A1A1AA",
  subtle: "#71717A",
  text: "#F4F4F5",
  blue: "#60A5FA",
  red: "#FCA5A5",
  green: "#86EFAC",
  amber: "#FCD34D",
};

const panelSx = {
  bgcolor: COLORS.panel,
  border: `1px solid ${COLORS.border}`,
  borderRadius: 3,
  backgroundImage: "none",
  boxShadow: "0 10px 30px rgba(0,0,0,0.12)",
};

const sectionSx = { ...panelSx, p: { xs: 2.25, md: 3 }, borderRadius: 3 };

function pluralize(value, singular, plural = `${singular}s`) {
  return `${value} ${value === 1 ? singular : plural}`;
}

function SectionTitle({ title, subtitle, count, action }) {
  return (
    <Stack
      direction={{ xs: "column", sm: "row" }}
      justifyContent="space-between"
      alignItems={{ xs: "flex-start", sm: "center" }}
      spacing={1.2}
      sx={{ mb: 2 }}
    >
      <Box>
        <Typography fontSize={14} fontWeight={700} color={COLORS.text}>
          {title}
        </Typography>
        {subtitle && (
          <Typography fontSize={11} color={COLORS.subtle} sx={{ mt: 0.55 }}>
            {subtitle}
          </Typography>
        )}
      </Box>
      <Stack direction="row" alignItems="center" spacing={1}>
        {action}
        {count !== undefined && (
          <Chip
            label={count}
            size="small"
            variant="outlined"
            sx={{ height: 23, fontSize: 10, color: COLORS.muted, borderColor: "#3F3F46" }}
          />
        )}
      </Stack>
    </Stack>
  );
}

function MetricCard({ label, value, description, accent }) {
  return (
    <Paper sx={{ ...panelSx, p: 2, minWidth: 0 }}>
      <Typography fontSize={11} color={COLORS.muted}>
        {label}
      </Typography>
      <Typography
        sx={{
          mt: 1,
          fontSize: { xs: 25, md: 29 },
          lineHeight: 1.15,
          fontWeight: 750,
          letterSpacing: "-0.8px",
          color: accent || COLORS.text,
          fontVariantNumeric: "tabular-nums",
        }}
      >
        {value ?? 0}
      </Typography>
      <Typography fontSize={10} color={COLORS.subtle} sx={{ mt: 0.65 }}>
        {description}
      </Typography>
    </Paper>
  );
}

function SeverityChip({ severity }) {
  const styles = {
    ERROR: { color: COLORS.red, bgcolor: "rgba(239,68,68,0.12)" },
    CRITICAL: { color: COLORS.red, bgcolor: "rgba(239,68,68,0.16)" },
    FATAL: { color: COLORS.red, bgcolor: "rgba(239,68,68,0.16)" },
    WARNING: { color: COLORS.amber, bgcolor: "rgba(245,158,11,0.10)" },
    INFO: { color: "#93C5FD", bgcolor: "rgba(59,130,246,0.10)" },
    DEBUG: { color: "#C4B5FD", bgcolor: "rgba(139,92,246,0.10)" },
  };
  const style = styles[String(severity || "UNKNOWN").toUpperCase()] || {
    color: COLORS.muted,
    bgcolor: "#27272A",
  };
  return (
    <Chip
      label={severity || "UNKNOWN"}
      size="small"
      sx={{ height: 22, fontSize: 9, fontWeight: 750, letterSpacing: 0.25, ...style }}
    />
  );
}

// Some parser versions include the timestamp in both `timestamp` and `message`.
// Remove only an exact leading duplicate; preserve the rest of the original line.
function getEventMessage(event) {
  const message = String(event?.message || event?.error_message || "No message recorded");
  const timestamp = String(event?.timestamp || "").trim();
  if (timestamp && message.startsWith(timestamp)) {
    return message.slice(timestamp.length).trimStart();
  }
  return message;
}

function safeNumber(value) {
  return Number.isFinite(Number(value)) ? Number(value) : 0;
}

function Investigate() {
  const inputRef = useRef(null);
  const [file, setFile] = useState(null);
  const [pastedLogs, setPastedLogs] = useState("");
  const [inputMode, setInputMode] = useState("paste");
  const [dragging, setDragging] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);

  const selectFile = (selectedFile) => {
    setError("");
    setResult(null);
    if (!selectedFile) return;

    if (!/\.(log|txt)$/i.test(selectedFile.name)) {
      setFile(null);
      setError("Please choose a .log or .txt file.");
      return;
    }
    if (selectedFile.size > 1024 * 1024) {
      setFile(null);
      setError("This file is larger than the 1 MB upload limit.");
      return;
    }
    setFile(selectedFile);
  };

  const handleDrop = (event) => {
    event.preventDefault();
    setDragging(false);
    selectFile(event.dataTransfer.files?.[0]);
  };

  const handleInvestigate = async () => {
    if ((inputMode === "upload" ? !file : !pastedLogs.trim()) || loading) return;
    const inputFile = inputMode === "upload" ? file : new File([pastedLogs], "pasted-logs.txt", { type: "text/plain" });
    if (inputFile.size > 1024 * 1024) {
      setError("The supplied logs exceed the 1 MB limit. Please shorten them or upload a smaller file.");
      return;
    }
    setLoading(true);
    setError("");
    setResult(null);
    try {
      const data = await investigateLog(inputFile);
      if (data?.status !== "success") {
        throw new Error(data?.error || data?.message || "The investigation could not be completed.");
      }
      setResult(data);
    } catch (err) {
      setError(
        err.response?.data?.error ||
          err.response?.data?.message ||
          err.message ||
          "Unable to investigate the uploaded file."
      );
    } finally {
      setLoading(false);
    }
  };

  const resetInvestigation = () => {
    setFile(null);
    setPastedLogs("");
    setInputMode("paste");
    setResult(null);
    setError("");
    if (inputRef.current) inputRef.current.value = "";
  };

  const downloadReport = () => {
    if (!result) return;
    const report = new Blob([JSON.stringify(result, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(report);
    const link = document.createElement("a");
    link.href = url;
    link.download = `${(result.filename || "traceback-report").replace(/\.[^.]+$/, "")}.json`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  };

  const summary = result?.summary || {};
  const events = result?.events || [];
  const failure = result?.failure_analysis || {};
  const firstFailure = failure.first_observed_failure;
  const sequence = failure.failure_sequence || [];
  const recommendations = result?.recommendations || [];
  const redaction = result?.redaction || {};
  const totalDocuments = recommendations.reduce(
    (total, item) => total + (item.documents?.length || 0),
    0
  );

  return (
    <Box sx={{ width: "100%", maxWidth: 1120, mx: "auto" }}>
      <Stack
        direction={{ xs: "column", sm: "row" }}
        justifyContent="space-between"
        alignItems={{ xs: "flex-start", sm: "center" }}
        spacing={2}
        sx={{ mb: 3 }}
      >
        <Box>
          <Typography fontSize={11} fontWeight={800} color={COLORS.blue} letterSpacing={1.7}>
            LOG ANALYSIS
          </Typography>
          <Typography sx={{ mt: 0.7, fontSize: { xs: 27, md: 32 }, fontWeight: 800, letterSpacing: "-1.1px", lineHeight: 1.15 }}>
            Investigate logs
          </Typography>
          <Typography color={COLORS.muted} fontSize={13} sx={{ mt: 0.8, maxWidth: 620, lineHeight: 1.7 }}>
            Analyze application failures and discover troubleshooting evidence.
          </Typography>
        </Box>
        {result && (
          <Button variant="outlined" size="small" onClick={downloadReport}>
            Download JSON report
          </Button>
        )}
      </Stack>

      {!result && (
        <Paper sx={{ ...panelSx, p: { xs: 2, md: 3 } }}>
          <Stack
            direction={{ xs: "column", sm: "row" }}
            justifyContent="space-between"
            alignItems={{ xs: "flex-start", sm: "center" }}
            spacing={1.5}
            sx={{ mb: 2.5 }}
          >
            <Box>
              <Typography fontSize={15} fontWeight={750}>Add application logs</Typography>
              <Typography color={COLORS.subtle} fontSize={11} sx={{ mt: 0.55 }}>
                Choose how you want to provide your log data.
              </Typography>
            </Box>
            <Chip size="small" label="MAX 1 MB" sx={{ bgcolor: "#1B1B20", color: COLORS.muted, border: "1px solid #35353D", fontSize: 9, fontWeight: 750 }} />
          </Stack>

          <Box sx={{ p: 0.55, bgcolor: "#09090B", border: "1px solid #303038", borderRadius: 2.5, mb: 2 }}>
            <ToggleButtonGroup
              exclusive
              fullWidth
              value={inputMode}
              onChange={(_, value) => {
                if (!value) return;
                setInputMode(value);
                setError("");
                setResult(null);
                if (value === "paste") setFile(null);
                else setPastedLogs("");
              }}
              sx={{
                "& .MuiToggleButton-root": {
                  border: 0,
                  borderRadius: "8px !important",
                  color: COLORS.muted,
                  textTransform: "none",
                  fontSize: 12,
                  fontWeight: 650,
                  py: 1.1,
                  gap: 0.9,
                  "&.Mui-selected": { bgcolor: "#202B3D", color: "#BFDBFE", "&:hover": { bgcolor: "#26364D" } },
                  "&:hover": { bgcolor: "#18181B" },
                },
              }}
            >
              <ToggleButton value="paste"><ContentPasteOutlinedIcon sx={{ fontSize: 17 }} />Paste logs</ToggleButton>
              <ToggleButton value="upload"><UploadFileOutlinedIcon sx={{ fontSize: 17 }} />Upload file</ToggleButton>
            </ToggleButtonGroup>
          </Box>

          {inputMode === "paste" ? (
            <Box>
              <TextField
                fullWidth
                multiline
                minRows={9}
                maxRows={16}
                value={pastedLogs}
                onChange={(event) => {
                  setPastedLogs(event.target.value);
                  setError("");
                  setResult(null);
                }}
                placeholder={"Paste your application logs here...\n\nExample:\n2026-12-26 10:15:01 INFO Application starting\n2026-12-26 10:15:02 ERROR Database connection failed"}
                disabled={loading}
                sx={{
                  "& .MuiOutlinedInput-root": {
                    alignItems: "flex-start", bgcolor: "#09090B", color: COLORS.text,
                    borderRadius: 2, fontFamily: "ui-monospace, SFMono-Regular, Menlo, monospace",
                    fontSize: 11.5, lineHeight: 1.75,
                    "& fieldset": { borderColor: "#35353D" },
                    "&:hover fieldset": { borderColor: "#52525B" },
                    "&.Mui-focused fieldset": { borderColor: COLORS.blue },
                  },
                  "& textarea": { overflowWrap: "anywhere" },
                }}
              />
              <Stack direction="row" justifyContent="space-between" alignItems="center" sx={{ mt: 0.8 }}>
                <Typography fontSize={10} color={COLORS.subtle}>
                  {pastedLogs ? `${pastedLogs.length.toLocaleString()} characters · ${(new Blob([pastedLogs]).size / 1024).toFixed(1)} KB` : "Plain-text application logs are supported."}
                </Typography>
                {pastedLogs && <Button size="small" onClick={() => setPastedLogs("")} sx={{ color: COLORS.muted, textTransform: "none", fontSize: 10 }}>Clear</Button>}
              </Stack>
            </Box>
          ) : (
            <Box
              role="button"
              tabIndex={0}
              onKeyDown={(event) => {
                if (event.key === "Enter" || event.key === " ") inputRef.current?.click();
              }}
              onDragOver={(event) => { event.preventDefault(); setDragging(true); }}
              onDragLeave={() => setDragging(false)}
              onDrop={handleDrop}
              onClick={() => inputRef.current?.click()}
              sx={{
                minHeight: 250, border: "1px dashed", borderColor: dragging ? COLORS.blue : "#454550",
                borderRadius: 2.5, bgcolor: dragging ? "rgba(59,130,246,0.08)" : "#09090B",
                display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center",
                textAlign: "center", p: 3, cursor: "pointer",
                transition: "border-color 160ms ease, background 160ms ease",
                "&:hover": { borderColor: COLORS.blue, bgcolor: "#0D1119" },
                outline: "none", "&:focus-visible": { outline: `2px solid ${COLORS.blue}`, outlineOffset: 3 },
              }}
            >
              <Box sx={{ width: 48, height: 48, borderRadius: 2.5, bgcolor: "#17243A", color: "#93C5FD", display: "grid", placeItems: "center", mb: 1.5 }}>
                <UploadFileOutlinedIcon sx={{ fontSize: 25 }} />
              </Box>
              {file ? (
                <>
                  <Typography fontSize={13} fontWeight={700} sx={{ maxWidth: "100%", overflowWrap: "anywhere" }}>{file.name}</Typography>
                  <Typography fontSize={10} color={COLORS.subtle} sx={{ mt: 0.5 }}>{(file.size / 1024).toFixed(2)} KB · Ready to analyze</Typography>
                  <Button size="small" color="error" sx={{ mt: 1 }} onClick={(event) => { event.stopPropagation(); setFile(null); }}>Remove file</Button>
                </>
              ) : (
                <>
                  <Typography fontSize={13} fontWeight={700}>Drag and drop your log file here</Typography>
                  <Typography fontSize={11} color={COLORS.subtle} sx={{ mt: 0.6 }}>or browse your computer</Typography>
                  <Button variant="outlined" size="small" sx={{ mt: 2, borderColor: "#454550", color: "#D4D4D8", textTransform: "none" }}
                    onClick={(event) => { event.stopPropagation(); inputRef.current?.click(); }}>
                    Browse files
                  </Button>
                  <Typography fontSize={10} color={COLORS.subtle} sx={{ mt: 1.5 }}>.log and .txt files · UTF-8 text</Typography>
                </>
              )}
              <input ref={inputRef} type="file" accept=".log,.txt,text/plain" hidden
                onClick={(event) => event.stopPropagation()}
                onChange={(event) => { selectFile(event.target.files?.[0]); event.target.value = ""; }} />
            </Box>
          )}

          {error && <Alert severity="error" sx={{ mt: 2 }}>{error}</Alert>}
          {loading && (
            <Stack direction="row" spacing={1.2} alignItems="center" sx={{ mt: 2 }}>
              <CircularProgress size={18} />
              <Typography fontSize={11} color={COLORS.muted}>
                Processing log file and retrieving troubleshooting evidence. The first run may take longer while the model loads.
              </Typography>
            </Stack>
          )}

          <Stack
            direction={{ xs: "column", sm: "row" }}
            justifyContent="space-between"
            alignItems={{ xs: "stretch", sm: "center" }}
            spacing={1.8}
            sx={{ mt: 3 }}
          >
            <Typography color={COLORS.subtle} fontSize={10}>
              Sensitive information is redacted by the analysis engine.
            </Typography>
            <Button
              variant="contained"
              disabled={(inputMode === "upload" ? !file : !pastedLogs.trim()) || loading}
              onClick={handleInvestigate}
              startIcon={loading ? <CircularProgress size={15} color="inherit" /> : <SearchOutlinedIcon />}
            >
              {loading ? "Investigating..." : "Start investigation"}
            </Button>
          </Stack>
        </Paper>
      )}

      {result && (
        <Stack spacing={2}>
          <Paper sx={{ ...panelSx, p: { xs: 2, md: 2.5 } }}>
            <Stack
              direction={{ xs: "column", sm: "row" }}
              justifyContent="space-between"
              alignItems={{ xs: "flex-start", sm: "center" }}
              spacing={1.5}
            >
              <Box sx={{ minWidth: 0 }}>
                <Stack direction="row" spacing={1} alignItems="center" flexWrap="wrap">
                  <Typography fontWeight={700} fontSize={14} sx={{ overflowWrap: "anywhere" }}>
                    {result.filename || "Investigation report"}
                  </Typography>
                  <Chip
                    label="Completed"
                    size="small"
                    sx={{ height: 22, color: COLORS.green, bgcolor: "rgba(34,197,94,0.10)", fontSize: 10 }}
                  />
                </Stack>
                <Typography color={COLORS.subtle} fontSize={11} sx={{ mt: 0.7 }}>
                  Investigation completed · Results are based on the uploaded log.
                </Typography>
              </Box>
              <Button size="small" variant="outlined" onClick={resetInvestigation}>New investigation</Button>
            </Stack>
          </Paper>

          <Box sx={{ display: "grid", gridTemplateColumns: { xs: "repeat(2, 1fr)", md: "repeat(4, 1fr)" }, gap: 1.5 }}>
            <MetricCard label="Total lines" value={summary.total_lines} description="Lines processed" />
            <MetricCard label="Events" value={summary.total_events} description="Structured events" />
            <MetricCard label="Errors" value={summary.total_errors} description="Failure-level events" accent={COLORS.red} />
            <MetricCard label="Unique errors" value={summary.unique_errors} description="Distinct error groups" />
          </Box>

          <Paper sx={sectionSx}>
            <SectionTitle title="First observed failure" subtitle="The earliest failure-level event detected in the supplied log." />
            {firstFailure ? (
              <Box sx={{ borderLeft: `3px solid ${COLORS.red}`, pl: 2, py: 0.4 }}>
                <Stack direction="row" alignItems="center" spacing={1} flexWrap="wrap" useFlexGap>
                  <Typography fontWeight={700} fontSize={14}>
                    {firstFailure.exception || firstFailure.error_type || "Unclassified failure"}
                  </Typography>
                  <SeverityChip severity={firstFailure.severity || "ERROR"} />
                  {firstFailure.line_number != null && (
                    <Chip label={`Line ${firstFailure.line_number}`} size="small" variant="outlined" sx={{ fontSize: 10 }} />
                  )}
                </Stack>
                <Box sx={{ mt: 1.3, p: 1.4, bgcolor: COLORS.background, border: `1px solid ${COLORS.border}`, borderRadius: 1.5, fontFamily: "monospace", fontSize: 13, color: COLORS.red, overflowWrap: "anywhere", lineHeight: 1.75 }}>
                  {firstFailure.error_message || firstFailure.message || "No error message recorded."}
                </Box>
                <Typography color={COLORS.muted} fontSize={11} sx={{ mt: 1.2 }}>
                  Category: {firstFailure.category || "Unclassified"}
                </Typography>
                <Typography color={COLORS.subtle} fontSize={10} sx={{ mt: 0.7 }}>
                  This is the first observed failure, not necessarily the confirmed root cause.
                </Typography>
              </Box>
            ) : (
              <Alert severity="info">No failure-level event was identified in this log.</Alert>
            )}
          </Paper>

          <Paper sx={sectionSx}>
            <SectionTitle title="Evidence Explorer" subtitle="Inspect the exact redacted source lines behind each detected failure and how the engine classified its relationship." count={pluralize(sequence.length, "failure")} />
            {sequence.length ? (
              <Stack spacing={1.2}>
                {sequence.map((item, index) => (
                  <Box key={`${item.line_number ?? "line"}-${index}`} sx={{ p: 1.6, bgcolor: COLORS.background, borderRadius: 1.5, border: `1px solid ${COLORS.border}` }}>
                    <Stack direction="row" justifyContent="space-between" alignItems="center" spacing={1}>
                      <Typography fontSize={12} fontWeight={700} sx={{ overflowWrap: "anywhere" }}>
                        {item.exception || item.error_type || "Unclassified failure"}
                      </Typography>
                      {item.line_number != null && <Chip label={`Line ${item.line_number}`} size="small" sx={{ fontSize: 9 }} />}
                    </Stack>
                    <Typography fontSize={11} color="#D4D4D8" sx={{ mt: 1, overflowWrap: "anywhere" }}>
                      {item.error_message || item.message || "No message recorded."}
                    </Typography>
                    <Stack direction="row" spacing={0.8} alignItems="center" flexWrap="wrap" useFlexGap sx={{ mt: 1 }}>
                      <Chip
                        size="small"
                        label={item.classification || "Relationship unknown"}
                        sx={{ height: 21, fontSize: 9, color: COLORS.blue, bgcolor: "rgba(59,130,246,0.10)" }}
                      />
                      <Typography fontSize={10} color={COLORS.subtle}>
                        {item.relationship || "No stronger relationship was established."}
                      </Typography>
                    </Stack>

                    {(item.source_lines || []).length > 0 && (
                      <Box sx={{ mt: 1.5, border: `1px solid ${COLORS.border}`, borderRadius: 1.5, overflow: "hidden" }}>
                        <Stack direction="row" justifyContent="space-between" alignItems="center" sx={{ px: 1.3, py: 0.9, bgcolor: "#15151A", borderBottom: `1px solid ${COLORS.border}` }}>
                          <Typography fontSize={10} fontWeight={700} color={COLORS.muted}>SOURCE EVIDENCE</Typography>
                          <Typography fontSize={9} color={COLORS.subtle}>Redacted log excerpt</Typography>
                        </Stack>
                        <Stack spacing={0} sx={{ bgcolor: "#09090B", py: 0.5 }}>
                          {item.source_lines.map((sourceLine, sourceIndex) => (
                            <Box key={`${sourceLine.line_number}-${sourceIndex}`} sx={{ display: "grid", gridTemplateColumns: "48px minmax(0,1fr)", gap: 1, px: 1.3, py: 0.55, bgcolor: sourceLine.line_number === item.line_number ? "rgba(239,68,68,0.08)" : "transparent", borderLeft: sourceLine.line_number === item.line_number ? `2px solid ${COLORS.red}` : "2px solid transparent" }}>
                              <Typography fontSize={10} color={sourceLine.line_number === item.line_number ? COLORS.red : COLORS.subtle} sx={{ fontFamily: "monospace", textAlign: "right", fontVariantNumeric: "tabular-nums" }}>
                                {sourceLine.line_number}
                              </Typography>
                              <Typography component="pre" fontSize={10} color="#D4D4D8" sx={{ m: 0, whiteSpace: "pre-wrap", overflowWrap: "anywhere", fontFamily: "ui-monospace, SFMono-Regular, Menlo, monospace", lineHeight: 1.65 }}>
                                {sourceLine.content}
                              </Typography>
                            </Box>
                          ))}
                        </Stack>
                      </Box>
                    )}
                    {item.traceback_frames?.length > 0 && (
                      <Box sx={{ mt: 1.3 }}>
                        <Typography fontSize={10} fontWeight={700} color={COLORS.muted} sx={{ mb: 0.7 }}>TRACEBACK FRAMES</Typography>
                        {item.traceback_frames.map((frame, frameIndex) => (
                          <Typography key={`${frame.file}-${frame.line}-${frameIndex}`} fontSize={10} color={COLORS.subtle} sx={{ fontFamily: "monospace", lineHeight: 1.7 }}>
                            {frame.file}:{frame.line}{frame.function ? ` · ${frame.function}()` : ""}
                          </Typography>
                        ))}
                      </Box>
                    )}
                  </Box>
                ))}
              </Stack>
            ) : (
              <Typography color={COLORS.subtle} fontSize={12}>No failure sequence is available.</Typography>
            )}
            {failure.repeated_errors?.length > 0 && (
              <Box sx={{ mt: 2 }}>
                <Divider sx={{ borderColor: COLORS.border, mb: 1.5 }} />
                <Typography fontSize={12} fontWeight={700} sx={{ mb: 1 }}>Repeated errors</Typography>
                {failure.repeated_errors.map((item, index) => (
                  <Typography key={index} fontSize={11} color={COLORS.muted} sx={{ mb: 0.7, overflowWrap: "anywhere" }}>
                    {item.message || item.error_message || JSON.stringify(item)}
                  </Typography>
                ))}
              </Box>
            )}
          </Paper>

          <Paper sx={sectionSx}>
            <SectionTitle title="Event timeline" subtitle="Structured events extracted from the uploaded log, in source order." count={pluralize(events.length, "event")} />
            {events.length ? (
              <Stack spacing={0}>
                {events.map((event, index) => (
                  <Box key={`${event.line_number ?? "line"}-${index}`} sx={{ py: 1.35, borderBottom: index === events.length - 1 ? "none" : `1px solid ${COLORS.border}` }}>
                    <Stack direction={{ xs: "column", md: "row" }} alignItems={{ xs: "flex-start", md: "center" }} spacing={1.2}>
                      <Typography fontSize={10} color={COLORS.subtle} sx={{ minWidth: 62, fontVariantNumeric: "tabular-nums" }}>
                        Line {event.line_number ?? "—"}
                      </Typography>
                      <SeverityChip severity={event.severity} />
                      <Typography fontSize={10} color={COLORS.subtle} sx={{ minWidth: { md: 145 }, fontVariantNumeric: "tabular-nums" }}>
                        {event.timestamp || "Timestamp unavailable"}
                      </Typography>
                      <Typography fontSize={11} color="#D4D4D8" sx={{ flex: 1, minWidth: 0, overflowWrap: "anywhere", lineHeight: 1.65 }}>
                        {getEventMessage(event)}
                      </Typography>
                    </Stack>
                  </Box>
                ))}
              </Stack>
            ) : (
              <Typography fontSize={12} color={COLORS.subtle}>No structured events were returned.</Typography>
            )}
          </Paper>

          <Paper sx={sectionSx}>
            <SectionTitle title="Troubleshooting recommendations" subtitle="Knowledge-base documents retrieved for the detected failures." count={pluralize(totalDocuments, "document")} />
            {recommendations.length === 0 ? (
              <Alert severity="info">No supported troubleshooting recommendations were found. This does not mean the log contains no issue.</Alert>
            ) : (
              <Stack spacing={2}>
                {recommendations.map((recommendation, index) => (
                  <Box key={`${recommendation.exception || recommendation.error_type || "recommendation"}-${index}`}>
                    <Stack direction="row" alignItems="center" spacing={1} flexWrap="wrap" useFlexGap sx={{ mb: 1 }}>
                      <Typography fontSize={12} fontWeight={700}>
                        {recommendation.exception || recommendation.error_type || "Detected issue"}
                      </Typography>
                      <Chip
                        label={recommendation.sufficient_documentation_found ? "Documentation found" : "Limited documentation"}
                        size="small"
                        sx={{ height: 21, fontSize: 9, color: recommendation.sufficient_documentation_found ? COLORS.green : COLORS.amber, bgcolor: recommendation.sufficient_documentation_found ? "rgba(34,197,94,0.08)" : "rgba(245,158,11,0.08)" }}
                      />
                    </Stack>
                    {(recommendation.documents || []).length ? (
                      (recommendation.documents || []).map((doc, docIndex) => (
                        <Accordion key={doc.id || `${index}-${docIndex}`} disableGutters sx={{ bgcolor: COLORS.background, border: `1px solid ${COLORS.border}`, borderRadius: "9px !important", mb: 1, color: COLORS.text, "&:before": { display: "none" }, "&.Mui-expanded": { mt: 0, mb: 1 } }}>
                          <AccordionSummary expandIcon={<Typography color={COLORS.muted} fontSize={17}>+</Typography>} sx={{ px: 2, minHeight: 58, "& .MuiAccordionSummary-content": { my: 1.2 } }}>
                            <Box sx={{ minWidth: 0 }}>
                              <Typography fontSize={12} fontWeight={650}>{doc.title || doc.id || "Troubleshooting reference"}</Typography>
                              <Typography fontSize={10} color={COLORS.subtle} sx={{ mt: 0.5 }}>
                                {doc.id || "Knowledge base"} · {doc.category || "General"} · Similarity score: {typeof doc.similarity_score === "number" ? doc.similarity_score.toFixed(3) : "N/A"}
                              </Typography>
                            </Box>
                          </AccordionSummary>
                          <AccordionDetails sx={{ px: 2, pb: 2 }}>
                            <Typography fontSize={11} color="#D4D4D8" lineHeight={1.8}>
                              {doc.explanation || "No explanation is available for this document."}
                            </Typography>
                            <Alert severity="info" icon={false} sx={{ mt: 1.5, py: 0, bgcolor: "rgba(59,130,246,0.07)", color: COLORS.muted, "& .MuiAlert-message": { fontSize: 10, py: 0.8 } }}>
                              Similarity is a retrieval-ranking score, not a probability or confidence percentage.
                            </Alert>
                            {(doc.common_causes || []).length > 0 && (
                              <>
                                <Typography fontSize={11} fontWeight={700} sx={{ mt: 2, mb: 1 }}>Common causes</Typography>
                                <Stack spacing={0.7}>
                                  {doc.common_causes.map((cause, causeIndex) => (
                                    <Typography key={causeIndex} fontSize={11} color={COLORS.muted} sx={{ lineHeight: 1.65 }}>• {cause}</Typography>
                                  ))}
                                </Stack>
                              </>
                            )}
                            {(doc.investigation_steps || []).length > 0 && (
                              <>
                                <Typography fontSize={11} fontWeight={700} sx={{ mt: 2, mb: 1 }}>Investigation steps</Typography>
                                <Stack spacing={0.7}>
                                  {doc.investigation_steps.map((step, stepIndex) => (
                                    <Typography key={stepIndex} fontSize={11} color={COLORS.muted} sx={{ lineHeight: 1.65 }}>
                                      <Box component="span" sx={{ color: COLORS.blue, mr: 0.8 }}>{stepIndex + 1}.</Box>{step}
                                    </Typography>
                                  ))}
                                </Stack>
                              </>
                            )}
                            {doc.source_url && (
                              <Button component="a" href={doc.source_url} target="_blank" rel="noopener noreferrer" size="small" sx={{ mt: 1.5, px: 0 }}>
                                Open reference documentation ↗
                              </Button>
                            )}
                          </AccordionDetails>
                        </Accordion>
                      ))
                    ) : (
                      <Typography fontSize={12} color={COLORS.subtle}>No matching documents were returned for this issue.</Typography>
                    )}
                  </Box>
                ))}
              </Stack>
            )}
          </Paper>

          <Paper sx={sectionSx}>
            <SectionTitle title="Privacy and redaction" subtitle="Sensitive-information detection counters returned by the backend." />
            <Box sx={{ display: "grid", gridTemplateColumns: { xs: "repeat(2, 1fr)", sm: "repeat(4, 1fr)" }, gap: 2 }}>
              {[
                ["Secret assignments", redaction.secret_assignments],
                ["Authorization headers", redaction.authorization_headers],
                ["Credential URLs", redaction.credential_urls],
                ["Email addresses", redaction.email_addresses],
              ].map(([label, value]) => (
                <Box key={label}>
                  <Typography fontSize={10} color={COLORS.subtle}>{label}</Typography>
                  <Typography fontSize={22} fontWeight={750} sx={{ mt: 0.65, fontVariantNumeric: "tabular-nums" }}>{safeNumber(value)}</Typography>
                </Box>
              ))}
            </Box>
            <Typography fontSize={10} color={COLORS.subtle} sx={{ mt: 2 }}>
              These counters describe detected redactions; they do not guarantee that every possible secret has been identified.
            </Typography>
          </Paper>

          <Paper sx={sectionSx}>
            <SectionTitle title="Additional log information" subtitle="Input lines not represented in the structured event timeline." />
            <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
              <Typography fontSize={11} color={COLORS.muted}>Unrecognized lines: <Box component="span" sx={{ color: COLORS.text, fontWeight: 700 }}>{summary.unrecognized_lines ?? 0}</Box></Typography>
              <Typography fontSize={11} color={COLORS.muted}>Blank lines: <Box component="span" sx={{ color: COLORS.text, fontWeight: 700 }}>{summary.blank_lines ?? 0}</Box></Typography>
            </Stack>
            {(result.unrecognized_lines || []).length > 0 && (
              <Box sx={{ mt: 1.5, p: 1.5, bgcolor: COLORS.background, border: `1px solid ${COLORS.border}`, borderRadius: 1.5 }}>
                <Stack spacing={0.8}>
                  {result.unrecognized_lines.map((line, index) => (
                    <Typography key={index} fontSize={10} color={COLORS.muted} sx={{ fontFamily: "monospace", overflowWrap: "anywhere" }}>
                      {typeof line === "string" ? line : JSON.stringify(line)}
                    </Typography>
                  ))}
                </Stack>
              </Box>
            )}
          </Paper>

          <Stack direction="row" justifyContent="flex-end" sx={{ pb: 2 }}>
            <Button variant="contained" startIcon={<UploadFileOutlinedIcon />} onClick={resetInvestigation}>
              Start another investigation
            </Button>
          </Stack>
        </Stack>
      )}
    </Box>
  );
}

export default Investigate;
