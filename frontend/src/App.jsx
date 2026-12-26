import { useCallback, useEffect, useState } from "react";

import {
  Avatar,
  Box,
  Button,
  Chip,
  CircularProgress,
  Divider,
  IconButton,
  Paper,
  Stack,
  TextField,
  Typography,
  Card,
  CardContent,
  Alert,
  Drawer,
  Menu,
  MenuItem,
  useMediaQuery,
  useTheme,
} from "@mui/material";

import DashboardOutlinedIcon from "@mui/icons-material/DashboardOutlined";
import SearchOutlinedIcon from "@mui/icons-material/SearchOutlined";
import HistoryOutlinedIcon from "@mui/icons-material/HistoryOutlined";
import MenuBookOutlinedIcon from "@mui/icons-material/MenuBookOutlined";
import BarChartOutlinedIcon from "@mui/icons-material/BarChartOutlined";
import SettingsOutlinedIcon from "@mui/icons-material/SettingsOutlined";
import HelpOutlineOutlinedIcon from "@mui/icons-material/HelpOutlineOutlined";
import ShieldOutlinedIcon from "@mui/icons-material/ShieldOutlined";
import AddIcon from "@mui/icons-material/Add";
import UploadFileOutlinedIcon from "@mui/icons-material/UploadFileOutlined";
import CheckCircleOutlinedIcon from "@mui/icons-material/CheckCircleOutlined";
import RefreshOutlinedIcon from "@mui/icons-material/RefreshOutlined";
import DeleteOutlineOutlinedIcon from "@mui/icons-material/DeleteOutlineOutlined";
import DescriptionOutlinedIcon from "@mui/icons-material/DescriptionOutlined";
import ArrowBackOutlinedIcon from "@mui/icons-material/ArrowBackOutlined";
import ErrorOutlineOutlinedIcon from "@mui/icons-material/ErrorOutlineOutlined";
import MenuOutlinedIcon from "@mui/icons-material/MenuOutlined";
import CloseOutlinedIcon from "@mui/icons-material/CloseOutlined";
import KeyboardArrowDownOutlinedIcon from "@mui/icons-material/KeyboardArrowDownOutlined";

import Investigate from "./pages/Investigate";
import api, { checkBackendHealth } from "./services/api";

const navigation = [
  { label: "Overview", icon: <DashboardOutlinedIcon /> },
  { label: "Investigate Logs", icon: <SearchOutlinedIcon /> },
  { label: "Investigation History", icon: <HistoryOutlinedIcon /> },
  { label: "Knowledge Base", icon: <MenuBookOutlinedIcon /> },
  { label: "Analytics", icon: <BarChartOutlinedIcon /> },
];

const secondaryNavigation = [
  { label: "Settings", icon: <SettingsOutlinedIcon /> },
  { label: "Help & Support", icon: <HelpOutlineOutlinedIcon /> },
];

const pageDescriptions = {
  "Investigate Logs": "Analyze a new application log.",
  "Investigation History": "Review and reopen your previous log investigations.",
  "Knowledge Base": "Explore troubleshooting documentation indexed by TRACEBACK.",
  Analytics: "Understand error patterns and investigation activity.",
  Settings: "Manage your workspace and application preferences.",
  "Help & Support": "Learn how to use TRACEBACK and understand its capabilities.",
};

// Module-level caches survive page component unmounts during sidebar navigation.
const historyCache = new Map();
let overviewCache = null;
let knowledgeBaseCache = null;

function SectionHeading({ eyebrow, title, description, action }) {
  return (
    <Stack
      direction={{ xs: "column", sm: "row" }}
      alignItems={{ xs: "flex-start", sm: "center" }}
      justifyContent="space-between"
      spacing={2}
      sx={{ mb: 3.5 }}
    >
      <Box>
        <Typography sx={{ color: "#71717A", fontSize: 11, fontWeight: 700, letterSpacing: 1.3, mb: 1 }}>
          {eyebrow}
        </Typography>
        <Typography sx={{ fontSize: { xs: 25, md: 28 }, fontWeight: 700, letterSpacing: "-0.8px", color: "#F4F4F5" }}>
          {title}
        </Typography>
        <Typography sx={{ mt: 0.8, color: "#A1A1AA", fontSize: 13 }}>
          {description}
        </Typography>
      </Box>
      {action}
    </Stack>
  );
}

function MetricCard({ label, value, description, icon }) {
  return (
    <Paper sx={{ p: 2.5, bgcolor: "#111114", borderColor: "#27272A" }}>
      <Stack direction="row" alignItems="center" justifyContent="space-between">
        <Typography fontSize={12} color="#A1A1AA">{label}</Typography>
        <Box sx={{ color: "#60A5FA" }}>{icon}</Box>
      </Stack>
      <Typography sx={{ mt: 2, fontSize: 30, fontWeight: 700, letterSpacing: "-1px" }}>
        {value}
      </Typography>
      <Typography sx={{ mt: 0.5, fontSize: 11, color: "#71717A" }}>{description}</Typography>
    </Paper>
  );
}

function formatDate(value) {
  if (!value) return "Date unavailable";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
}

function SeverityChip({ count }) {
  if (!count) return <Chip size="small" label="No errors" sx={{ color: "#86EFAC", bgcolor: "rgba(34,197,94,0.09)" }} />;
  return <Chip size="small" label={`${count} error${count === 1 ? "" : "s"}`} sx={{ color: "#FCA5A5", bgcolor: "rgba(239,68,68,0.10)" }} />;
}

function OverviewPage({ onInvestigate, stats, recent, loading, onHistory }) {
  const metrics = [
    { label: "Investigations", value: stats?.investigations ?? "—", description: "Saved reports", icon: <SearchOutlinedIcon /> },
    { label: "Errors detected", value: stats?.errors_detected ?? "—", description: "Across saved reports", icon: <ErrorOutlineOutlinedIcon /> },
    { label: "Lines processed", value: stats?.lines_processed ?? "—", description: "Total log lines analyzed", icon: <BarChartOutlinedIcon /> },
  ];

  return (
    <>
      <SectionHeading
        eyebrow="WORKSPACE"
        title="Overview"
        description="A central view of your application log investigations."
        action={<Button variant="contained" startIcon={<AddIcon />} onClick={onInvestigate} sx={{ px: 2.2, py: 1.1 }}>New investigation</Button>}
      />

      <Box sx={{ display: "grid", gridTemplateColumns: { xs: "1fr", sm: "repeat(3, 1fr)" }, gap: 2, mb: 3 }}>
        {metrics.map((metric) => <MetricCard key={metric.label} {...metric} />)}
      </Box>

      <Paper sx={{ p: 2.5, bgcolor: "#111114" }}>
        <Stack direction="row" alignItems="center" justifyContent="space-between">
          <Box>
            <Typography fontWeight={650} fontSize={14}>Recent investigations</Typography>
            <Typography color="#71717A" fontSize={11} sx={{ mt: 0.5 }}>Your latest saved investigation reports</Typography>
          </Box>
          <Button size="small" onClick={onHistory}>View history</Button>
        </Stack>
        <Divider sx={{ my: 2 }} />
        {loading ? (
          <Stack alignItems="center" py={4}><CircularProgress size={24} /></Stack>
        ) : recent.length ? (
          <Stack divider={<Divider flexItem />}>
            {recent.slice(0, 4).map((item) => (
              <Stack key={item.id} direction={{ xs: "column", sm: "row" }} alignItems={{ sm: "center" }} justifyContent="space-between" spacing={1} sx={{ py: 1.5 }}>
                <Box>
                  <Typography fontSize={13} fontWeight={600}>{item.filename}</Typography>
                  <Typography fontSize={11} color="#71717A">{formatDate(item.created_at)} · {item.total_lines} lines</Typography>
                </Box>
                <SeverityChip count={item.total_errors} />
              </Stack>
            ))}
          </Stack>
        ) : (
          <Stack alignItems="center" justifyContent="center" sx={{ minHeight: 180, textAlign: "center" }}>
            <UploadFileOutlinedIcon sx={{ color: "#71717A", fontSize: 30, mb: 1 }} />
            <Typography fontSize={13} fontWeight={600}>No investigations yet</Typography>
            <Typography color="#71717A" fontSize={11} sx={{ mt: 0.7 }}>Upload your first log file to create a saved report.</Typography>
            <Button size="small" onClick={onInvestigate} sx={{ mt: 1.5 }}>Start investigating</Button>
          </Stack>
        )}
      </Paper>
    </>
  );
}

function HistoryPage({ onInvestigate }) {
  const [items, setItems] = useState(() => historyCache.get("") || []);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(() => !historyCache.has(""));
  const [error, setError] = useState("");
  const [selected, setSelected] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);

  const loadHistory = useCallback(async (force = false) => {
    if (!force && historyCache.has(search)) {
      setItems(historyCache.get(search));
      setLoading(false);
      setError("");
      return;
    }
    setLoading(true);
    setError("");
    try {
      const response = await api.get("/investigations", { params: { search, limit: 100 } });
      const investigations = response.data.investigations || [];
      historyCache.set(search, investigations);
      setItems(investigations);
    } catch (err) {
      setError(err.response?.data?.message || "Could not load investigation history. Check that the Flask backend is running.");
    } finally {
      setLoading(false);
    }
  }, [search]);

  useEffect(() => {
    if (historyCache.has(search)) {
      setItems(historyCache.get(search));
      setLoading(false);
      setError("");
      return;
    }
    const timer = setTimeout(() => loadHistory(), 250);
    return () => clearTimeout(timer);
  }, [loadHistory, search]);

  const openReport = async (id) => {
    setDetailLoading(true);
    setError("");
    try {
      const response = await api.get(`/investigations/${id}`);
      setSelected(response.data);
    } catch (err) {
      setError(err.response?.data?.message || "Could not open this report.");
    } finally {
      setDetailLoading(false);
    }
  };

  const deleteReport = async (id) => {
    if (!window.confirm("Delete this saved investigation permanently?")) return;
    try {
      await api.delete(`/investigations/${id}`);
      if (selected?.id === id) setSelected(null);
      historyCache.delete(search);
      overviewCache = null;
      await loadHistory(true);
    } catch (err) {
      setError(err.response?.data?.message || "Could not delete this report.");
    }
  };

  const reportCount = items.length;

  if (selected) {
    const report = selected.report || {};
    const summary = report.summary || {};
    const events = report.events || [];
    const recommendations = report.recommendations || [];
    const firstFailure = report.failure_analysis?.first_observed_failure;

    return (
      <Stack spacing={2.5}>
        <Button startIcon={<ArrowBackOutlinedIcon />} onClick={() => setSelected(null)} sx={{ alignSelf: "flex-start" }}>
          Back to history
        </Button>
        <SectionHeading
          eyebrow="SAVED INVESTIGATION"
          title={selected.filename || "Investigation report"}
          description={`Report #${selected.id} · ${formatDate(selected.created_at)}`}
          action={<Chip label="Saved report" size="small" color="success" variant="outlined" />}
        />
        <Box sx={{ display: "grid", gridTemplateColumns: { xs: "1fr 1fr", md: "repeat(3, minmax(0, 1fr))" }, gap: 1.5 }}>
          <MetricCard label="Total lines" value={summary.total_lines ?? 0} description="Lines processed" icon={<BarChartOutlinedIcon />} />
          <MetricCard label="Events" value={summary.total_events ?? 0} description="Structured events" icon={<SearchOutlinedIcon />} />
          <MetricCard label="Errors" value={summary.total_errors ?? 0} description="Failure-level events" icon={<ErrorOutlineOutlinedIcon />} />
        </Box>

        {firstFailure && (
          <Paper sx={{ p: { xs: 2, md: 2.7 }, bgcolor: "#111114", border: "1px solid #27272A", borderRadius: 3 }}>
            <Typography fontSize={14} fontWeight={700}>First observed failure</Typography>
            <Typography fontSize={12} color="#A1A1AA" sx={{ mt: 0.5 }}>
              {firstFailure.exception || firstFailure.error_type || "Unclassified failure"}
              {firstFailure.line_number != null ? ` · Line ${firstFailure.line_number}` : ""}
            </Typography>
            <Box sx={{ mt: 1.5, p: 1.5, borderRadius: 2, bgcolor: "#09090B", border: "1px solid #27272A" }}>
              <Typography fontSize={12} color="#FCA5A5" sx={{ fontFamily: "monospace", overflowWrap: "anywhere", lineHeight: 1.7 }}>
                {firstFailure.error_message || firstFailure.message || "No error message recorded."}
              </Typography>
            </Box>
            <Typography fontSize={10} color="#71717A" sx={{ mt: 1 }}>
              First observed does not necessarily mean confirmed root cause.
            </Typography>
          </Paper>
        )}

        <Paper sx={{ p: { xs: 2, md: 2.7 }, bgcolor: "#111114", border: "1px solid #27272A", borderRadius: 3 }}>
          <Stack direction="row" justifyContent="space-between" alignItems="center" sx={{ mb: 1.5 }}>
            <Box>
              <Typography fontSize={14} fontWeight={700}>Event timeline</Typography>
              <Typography fontSize={11} color="#71717A" sx={{ mt: 0.4 }}>Structured events preserved from this saved report</Typography>
            </Box>
            <Chip size="small" label={`${events.length} events`} />
          </Stack>
          {events.length ? (
            <Stack divider={<Divider flexItem />}>
              {events.map((event, index) => (
                <Stack key={`${event.line_number ?? "line"}-${index}`} direction={{ xs: "column", sm: "row" }} spacing={1.2} alignItems={{ sm: "flex-start" }} sx={{ py: 1.5 }}>
                  <Typography color="#71717A" fontSize={10} sx={{ minWidth: 62, pt: 0.25 }}>Line {event.line_number ?? "—"}</Typography>
                  <Chip size="small" label={event.severity || "EVENT"} sx={{ height: 22, fontSize: 9, alignSelf: "flex-start" }} />
                  <Box sx={{ minWidth: 0, flex: 1 }}>
                    <Typography fontSize={12} sx={{ overflowWrap: "anywhere", lineHeight: 1.7 }}>
                      {event.message || event.error_message || event.exception_message || event.error_type || "Log event"}
                    </Typography>
                    {event.timestamp && <Typography fontSize={10} color="#71717A" sx={{ mt: 0.4 }}>{event.timestamp}</Typography>}
                  </Box>
                </Stack>
              ))}
            </Stack>
          ) : (
            <Typography color="#71717A" fontSize={12} sx={{ py: 3 }}>No structured events were saved.</Typography>
          )}
        </Paper>

        <Paper sx={{ p: { xs: 2, md: 2.7 }, bgcolor: "#111114", border: "1px solid #27272A", borderRadius: 3 }}>
          <Typography fontSize={14} fontWeight={700}>Troubleshooting recommendations</Typography>
          <Typography fontSize={11} color="#71717A" sx={{ mt: 0.4, mb: 1.5 }}>Knowledge-base references stored with this investigation</Typography>
          {recommendations.length ? recommendations.map((group, index) => (
            <Box key={`${group.query || group.error_type || "recommendation"}-${index}`} sx={{ py: 1.5, borderTop: "1px solid #27272A" }}>
              <Typography fontSize={12} fontWeight={650}>{group.error_type || group.exception || "Detected error"}</Typography>
              {group.query && <Typography fontSize={11} color="#A1A1AA" sx={{ mt: 0.5 }}>{group.query}</Typography>}
              {(group.documents || []).map((doc, docIndex) => (
                <Box key={doc.id || doc.document_id || doc.title || docIndex} sx={{ mt: 1, p: 1.3, bgcolor: "#09090B", borderRadius: 1.5 }}>
                  <Typography fontSize={11} color="#93C5FD">{doc.title || doc.id || "Retrieved knowledge-base document"}</Typography>
                  {typeof doc.score === "number" && <Typography fontSize={10} color="#71717A" sx={{ mt: 0.4 }}>Similarity score: {doc.score.toFixed(3)}</Typography>}
                </Box>
              ))}
            </Box>
          )) : <Typography color="#71717A" fontSize={12} sx={{ py: 2 }}>No recommendations were stored for this report.</Typography>}
        </Paper>
      </Stack>
    );
  }

  return (
    <Stack spacing={2.5}>
      <SectionHeading
        eyebrow="REPORT LIBRARY"
        title="Investigation History"
        description="Search, reopen and manage your previously completed log investigations."
        action={<Button variant="contained" startIcon={<AddIcon />} onClick={onInvestigate}>New investigation</Button>}
      />

      <Paper sx={{ p: { xs: 1.5, md: 2 }, bgcolor: "#111114", border: "1px solid #27272A", borderRadius: 3 }}>
        <Stack direction={{ xs: "column", sm: "row" }} spacing={1.5} alignItems={{ sm: "center" }}>
          <TextField
            fullWidth
            size="small"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Search by filename or detected error..."
            InputProps={{ startAdornment: <SearchOutlinedIcon sx={{ color: "#71717A", mr: 1, fontSize: 19 }} /> }}
            sx={{ "& .MuiOutlinedInput-root": { bgcolor: "#09090B" } }}
          />
          <Button variant="outlined" startIcon={<RefreshOutlinedIcon />} onClick={() => loadHistory(true)} disabled={loading} sx={{ minWidth: 112, height: 40 }}>
            Refresh
          </Button>
        </Stack>
        <Stack direction="row" spacing={1} alignItems="center" sx={{ mt: 1.5 }}>
          <Chip size="small" label={`${reportCount} saved ${reportCount === 1 ? "report" : "reports"}`} />
          <Typography fontSize={10} color="#71717A">Search updates automatically</Typography>
        </Stack>
      </Paper>

      {error && <Alert severity="error">{error}</Alert>}

      <Paper sx={{ p: { xs: 1.5, md: 2.5 }, bgcolor: "#111114", border: "1px solid #27272A", borderRadius: 3 }}>
        <Stack direction="row" alignItems="center" justifyContent="space-between" sx={{ mb: 1.5 }}>
          <Box>
            <Typography fontWeight={700} fontSize={14}>Saved reports</Typography>
            <Typography fontSize={11} color="#71717A" sx={{ mt: 0.4 }}>Select a report to inspect its stored results.</Typography>
          </Box>
          <HistoryOutlinedIcon sx={{ color: "#52525B" }} />
        </Stack>

        {loading || detailLoading ? (
          <Stack alignItems="center" py={6} spacing={1.5}>
            <CircularProgress size={26} />
            <Typography fontSize={11} color="#71717A">{detailLoading ? "Opening saved report..." : "Loading investigation history..."}</Typography>
          </Stack>
        ) : items.length ? (
          <Stack divider={<Divider flexItem sx={{ borderColor: "#27272A" }} />}>
            {items.map((item) => (
              <Box key={item.id} sx={{ py: 2 }}>
                <Stack direction={{ xs: "column", md: "row" }} alignItems={{ xs: "stretch", md: "center" }} spacing={1.5}>
                  <Box sx={{ width: 38, height: 38, flexShrink: 0, display: "grid", placeItems: "center", borderRadius: 2, bgcolor: "rgba(59,130,246,0.10)", color: "#60A5FA" }}>
                    <HistoryOutlinedIcon fontSize="small" />
                  </Box>
                  <Box sx={{ flex: 1, minWidth: 0 }}>
                    <Typography fontSize={13} fontWeight={700} sx={{ overflowWrap: "anywhere" }}>{item.filename || "Untitled log"}</Typography>
                    <Typography fontSize={10} color="#71717A" sx={{ mt: 0.5 }}>
                      {formatDate(item.created_at)} · {item.total_lines ?? 0} lines · {item.total_events ?? 0} events
                    </Typography>
                    <Typography fontSize={11} color="#A1A1AA" sx={{ mt: 0.55, overflowWrap: "anywhere" }}>
                      {item.primary_error || (item.total_errors ? "Failure detected" : "No failure-level events")}
                    </Typography>
                  </Box>
                  <Stack direction="row" alignItems="center" spacing={1} justifyContent="space-between">
                    <SeverityChip count={item.total_errors} />
                    <Button size="small" variant="outlined" onClick={() => openReport(item.id)}>View report</Button>
                    <IconButton size="small" color="error" onClick={() => deleteReport(item.id)} aria-label={`Delete ${item.filename}`}>
                      <DeleteOutlineOutlinedIcon fontSize="small" />
                    </IconButton>
                  </Stack>
                </Stack>
              </Box>
            ))}
          </Stack>
        ) : (
          <Stack alignItems="center" py={7} px={2} textAlign="center">
            <Box sx={{ width: 54, height: 54, borderRadius: 3, bgcolor: "#09090B", border: "1px solid #27272A", display: "grid", placeItems: "center", mb: 1.5 }}>
              <HistoryOutlinedIcon sx={{ color: "#71717A", fontSize: 25 }} />
            </Box>
            <Typography fontSize={14} fontWeight={700}>{search ? "No matching investigations" : "No saved investigations yet"}</Typography>
            <Typography color="#71717A" fontSize={11} sx={{ mt: 0.7, maxWidth: 340, lineHeight: 1.7 }}>
              {search ? "Try another filename or error keyword." : "Completed log analyses will automatically appear here, so you can revisit them later."}
            </Typography>
            {search ? (
              <Button size="small" onClick={() => setSearch("")} sx={{ mt: 1.2 }}>Clear search</Button>
            ) : (
              <Button size="small" variant="contained" onClick={onInvestigate} sx={{ mt: 1.5 }}>Create your first report</Button>
            )}
          </Stack>
        )}
      </Paper>
    </Stack>
  );
}

function KnowledgeBasePage() {
  const [documents, setDocuments] = useState(() => knowledgeBaseCache || []);
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("All");
  const [selected, setSelected] = useState(null);
  const [loading, setLoading] = useState(() => knowledgeBaseCache === null);
  const [error, setError] = useState("");

  const loadDocuments = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const response = await api.get("/knowledge-base");
      const loadedDocuments = response.data.documents || [];
      knowledgeBaseCache = loadedDocuments;
      setDocuments(loadedDocuments);
    } catch (err) {
      setError(err.response?.data?.message || "Could not load the knowledge base. Check that the backend is running on port 5001.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (knowledgeBaseCache !== null) return;
    loadDocuments();
  }, [loadDocuments]);

  const categories = ["All", ...Array.from(new Set(documents.map((doc) => doc.category).filter(Boolean))).sort()];
  const filteredDocuments = documents.filter((doc) => {
    const matchesCategory = category === "All" || doc.category === category;
    const searchable = [
      doc.id, doc.title, doc.category, doc.explanation,
      ...(doc.common_causes || []), ...(doc.investigation_steps || []),
    ].join(" ").toLowerCase();
    return matchesCategory && searchable.includes(search.toLowerCase().trim());
  });

  if (selected) {
    return (
      <Stack spacing={2.5}>
        <Button startIcon={<ArrowBackOutlinedIcon />} onClick={() => setSelected(null)} sx={{ alignSelf: "flex-start" }}>
          Back to library
        </Button>
        <SectionHeading
          eyebrow="KNOWLEDGE BASE DOCUMENT"
          title={selected.title || "Reference document"}
          description="A curated troubleshooting reference available to TRACEBACK's retrieval engine."
          action={<Chip label={selected.category || "Uncategorized"} size="small" color="primary" variant="outlined" />}
        />
        <Paper sx={{ p: { xs: 2.2, md: 3 }, bgcolor: "#111114", border: "1px solid #27272A", borderRadius: 3 }}>
          <Stack direction="row" spacing={1} alignItems="center" flexWrap="wrap" sx={{ mb: 2 }}>
            <Chip label={selected.id} size="small" color="primary" variant="outlined" />
            <Chip label={selected.category || "Uncategorized"} size="small" />
          </Stack>
          <Typography fontSize={14} fontWeight={750} sx={{ mb: 1 }}>Overview</Typography>
          <Typography fontSize={13} color="#A1A1AA" lineHeight={1.9}>
            {selected.explanation || "No explanation is available for this document."}
          </Typography>
          <Divider sx={{ my: 2.5, borderColor: "#27272A" }} />

          <Box sx={{ display: "grid", gridTemplateColumns: { xs: "1fr", md: "repeat(2, minmax(0, 1fr))" }, gap: 3 }}>
            <Box>
              <Stack direction="row" spacing={1} alignItems="center" sx={{ mb: 1.5 }}>
                <ErrorOutlineOutlinedIcon sx={{ color: "#FBBF24", fontSize: 18 }} />
                <Typography fontSize={13} fontWeight={700}>Common causes</Typography>
              </Stack>
              {selected.common_causes?.length ? (
                <Stack spacing={1.2}>
                  {selected.common_causes.map((item, index) => (
                    <Stack key={index} direction="row" spacing={1.2} alignItems="flex-start">
                      <Box sx={{ width: 6, height: 6, borderRadius: "50%", bgcolor: "#60A5FA", mt: "7px", flexShrink: 0 }} />
                      <Typography fontSize={12} color="#D4D4D8" lineHeight={1.75}>{item}</Typography>
                    </Stack>
                  ))}
                </Stack>
              ) : <Typography color="#71717A" fontSize={12}>No causes listed.</Typography>}
            </Box>

            <Box>
              <Stack direction="row" spacing={1} alignItems="center" sx={{ mb: 1.5 }}>
                <CheckCircleOutlinedIcon sx={{ color: "#86EFAC", fontSize: 18 }} />
                <Typography fontSize={13} fontWeight={700}>Investigation steps</Typography>
              </Stack>
              {selected.investigation_steps?.length ? (
                <Stack spacing={1.2}>
                  {selected.investigation_steps.map((item, index) => (
                    <Stack key={index} direction="row" spacing={1.2} alignItems="flex-start">
                      <Box sx={{ width: 23, height: 23, borderRadius: 1.3, bgcolor: "rgba(59,130,246,0.13)", color: "#93C5FD", display: "grid", placeItems: "center", fontSize: 10, fontWeight: 750, flexShrink: 0 }}>
                        {index + 1}
                      </Box>
                      <Typography fontSize={12} color="#D4D4D8" lineHeight={1.75}>{item}</Typography>
                    </Stack>
                  ))}
                </Stack>
              ) : <Typography color="#71717A" fontSize={12}>No investigation steps listed.</Typography>}
            </Box>
          </Box>

          {selected.source_url && (
            <Box sx={{ mt: 3, pt: 2, borderTop: "1px solid #27272A" }}>
              <Typography fontSize={10} color="#71717A" fontWeight={750} letterSpacing={1}>REFERENCE SOURCE</Typography>
              <Typography component="a" href={selected.source_url} target="_blank" rel="noopener noreferrer"
                sx={{ display: "inline-block", mt: 0.8, color: "#93C5FD", fontSize: 12, overflowWrap: "anywhere" }}>
                {selected.source_url}
              </Typography>
            </Box>
          )}
        </Paper>
      </Stack>
    );
  }

  return (
    <Stack spacing={2.5}>
      <SectionHeading
        eyebrow="TROUBLESHOOTING LIBRARY"
        title="Knowledge Base"
        description="Explore the curated technical references used by TRACEBACK to retrieve troubleshooting guidance."
        action={<Button variant="outlined" startIcon={<RefreshOutlinedIcon />} onClick={loadDocuments} disabled={loading}>Refresh library</Button>}
      />

      {error && <Alert severity="error">{error}</Alert>}

      <Box sx={{ display: "grid", gridTemplateColumns: { xs: "1fr 1fr", md: "repeat(3, minmax(0, 1fr))" }, gap: 1.5 }}>
        <MetricCard label="Documents" value={loading && documents.length === 0 ? "…" : documents.length} description="Curated references" icon={<MenuBookOutlinedIcon />} />
        <MetricCard label="Categories" value={categories.length - 1} description="Technical areas covered" icon={<BarChartOutlinedIcon />} />
        <MetricCard label="Matching results" value={filteredDocuments.length} description="Current search and filter" icon={<SearchOutlinedIcon />} />
      </Box>

      <Paper sx={{ p: { xs: 1.5, md: 2 }, bgcolor: "#111114", border: "1px solid #27272A", borderRadius: 3 }}>
        <TextField
          fullWidth
          size="small"
          value={search}
          onChange={(event) => setSearch(event.target.value)}
          placeholder="Search titles, error IDs, causes or investigation steps..."
          InputProps={{ startAdornment: <SearchOutlinedIcon sx={{ color: "#71717A", mr: 1, fontSize: 19 }} /> }}
          sx={{ "& .MuiOutlinedInput-root": { bgcolor: "#09090B" } }}
        />
        <Stack direction="row" alignItems="center" justifyContent="space-between" sx={{ mt: 1.8, mb: 1 }}>
          <Typography fontSize={11} fontWeight={700} color="#A1A1AA">FILTER BY CATEGORY</Typography>
          <Button size="small" onClick={() => { setSearch(""); setCategory("All"); }} disabled={!search && category === "All"}>Clear filters</Button>
        </Stack>
        <Box sx={{ width: "100%", overflowX: "auto", pb: 0.5, scrollbarWidth: "thin" }}>
          <Stack direction="row" spacing={0.8} sx={{ width: "max-content", minWidth: "100%" }}>
            {categories.map((item) => (
              <Chip key={item} label={item} clickable onClick={() => setCategory(item)}
                color={category === item ? "primary" : "default"}
                variant={category === item ? "filled" : "outlined"}
                sx={{ flexShrink: 0, fontWeight: category === item ? 700 : 500 }} />
            ))}
          </Stack>
        </Box>
      </Paper>

      {loading && documents.length === 0 ? (
        <Stack alignItems="center" py={7} spacing={1.5}>
          <CircularProgress size={28} />
          <Typography fontSize={11} color="#71717A">Loading troubleshooting references...</Typography>
        </Stack>
      ) : filteredDocuments.length ? (
        <Box sx={{ display: "grid", width: "100%", minWidth: 0, gridTemplateColumns: { xs: "minmax(0, 1fr)", md: "repeat(2, minmax(0, 1fr))" }, gap: 1.7 }}>
          {filteredDocuments.map((doc) => (
            <Card key={doc.id} sx={{
              bgcolor: "#111114", border: "1px solid #27272A", borderRadius: 3,
              transition: "border-color 160ms ease, transform 160ms ease",
              "&:hover": { borderColor: "#3B82F6", transform: "translateY(-2px)" },
            }}>
              <CardContent sx={{ p: { xs: 2, md: 2.4 }, "&:last-child": { pb: { xs: 2, md: 2.4 } } }}>
                <Stack direction="row" alignItems="center" justifyContent="space-between" spacing={1} sx={{ mb: 1.5 }}>
                  <Chip size="small" label={doc.id} variant="outlined" color="primary" />
                  <Typography fontSize={10} color="#A1A1AA" sx={{ textAlign: "right" }}>{doc.category || "General"}</Typography>
                </Stack>
                <Typography fontSize={14} fontWeight={750} lineHeight={1.5}>{doc.title}</Typography>
                <Typography fontSize={12} color="#A1A1AA" lineHeight={1.8}
                  sx={{ mt: 1, minHeight: 64, display: "-webkit-box", WebkitLineClamp: 3, WebkitBoxOrient: "vertical", overflow: "hidden" }}>
                  {doc.explanation || "No overview is available for this document."}
                </Typography>
                <Divider sx={{ my: 1.6, borderColor: "#27272A" }} />
                <Stack direction="row" alignItems="center" justifyContent="space-between" spacing={1}>
                  <Stack direction="row" spacing={1.2}>
                    <Typography fontSize={10} color="#71717A">{(doc.common_causes || []).length} causes</Typography>
                    <Typography fontSize={10} color="#71717A">{(doc.investigation_steps || []).length} steps</Typography>
                  </Stack>
                  <Button size="small" onClick={() => setSelected(doc)} endIcon={<ArrowBackOutlinedIcon sx={{ transform: "rotate(180deg) !important" }} />}>
                    View details
                  </Button>
                </Stack>
              </CardContent>
            </Card>
          ))}
        </Box>
      ) : (
        <Paper sx={{ p: { xs: 3, md: 5 }, bgcolor: "#111114", border: "1px solid #27272A", borderRadius: 3, textAlign: "center" }}>
          <MenuBookOutlinedIcon sx={{ fontSize: 34, color: "#71717A", mb: 1 }} />
          <Typography fontSize={14} fontWeight={700}>No documents found</Typography>
          <Typography fontSize={11} color="#71717A" sx={{ mt: 0.7 }}>Try a different search term or category.</Typography>
          <Button size="small" sx={{ mt: 1.5 }} onClick={() => { setSearch(""); setCategory("All"); }}>Clear filters</Button>
        </Paper>
      )}
    </Stack>
  );
}

function AnalyticsPage() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadAnalytics = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const response = await api.get("/analytics");
      setData(response.data);
    } catch (err) {
      setError(err.response?.data?.message || "Could not load analytics. Check the backend connection.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { loadAnalytics(); }, [loadAnalytics]);

  const panelSx = {
    p: { xs: 2, sm: 2.5 }, bgcolor: "#111114", border: "1px solid #292930",
    borderRadius: 3, minWidth: 0, boxShadow: "0 8px 28px rgba(0,0,0,0.12)",
  };
  const daily = data?.daily_activity || [];
  const severity = data?.severity || [];
  const topErrors = data?.top_errors || [];
  const categories = data?.top_categories || [];
  const recentFiles = data?.recent_files || [];
  const number = (value) => Number(value || 0).toLocaleString();
  const totalSeverityEvents = severity.reduce((sum, item) => sum + Number(item.count || 0), 0);
  const totalTopErrorOccurrences = topErrors.reduce((sum, item) => sum + Number(item.count || 0), 0);
  const maxInvestigations = Math.max(1, ...daily.map((item) => Number(item.investigations || 0)));
  const maxDailyErrors = Math.max(1, ...daily.map((item) => Number(item.errors || 0)));
  const maxError = Math.max(1, ...topErrors.map((item) => Number(item.count || 0)));
  const maxCategory = Math.max(1, ...categories.map((item) => Number(item.count || 0)));

  const severityColor = (name) => {
    const value = String(name || "").toUpperCase();
    if (["CRITICAL", "FATAL"].includes(value)) return "#F87171";
    if (value === "ERROR") return "#FB923C";
    if (["WARNING", "WARN"].includes(value)) return "#FBBF24";
    if (value === "INFO") return "#60A5FA";
    if (value === "DEBUG") return "#A78BFA";
    return "#A1A1AA";
  };
  const PanelHeading = ({ eyebrow, title, subtitle, trailing }) => (
    <Stack direction="row" alignItems="flex-start" justifyContent="space-between" spacing={1.5} sx={{ mb: 2.4 }}>
      <Box sx={{ minWidth: 0 }}>
        {eyebrow && <Typography fontSize={9} color="#71717A" fontWeight={750} letterSpacing={1.1} sx={{ mb: 0.55 }}>{eyebrow}</Typography>}
        <Typography fontSize={14} fontWeight={700} color="#F4F4F5">{title}</Typography>
        {subtitle && <Typography fontSize={11} color="#81818B" sx={{ mt: 0.45, lineHeight: 1.55 }}>{subtitle}</Typography>}
      </Box>
      {trailing}
    </Stack>
  );
  const EmptyState = ({ children }) => (
    <Box sx={{ py: 4.5, px: 1.5, textAlign: "center", border: "1px dashed #34343C", borderRadius: 2.5, bgcolor: "#0D0D10" }}>
      <Box sx={{ width: 34, height: 34, borderRadius: 2, bgcolor: "#1B1B22", color: "#71717A", display: "grid", placeItems: "center", mx: "auto", mb: 1.2 }}>
        <BarChartOutlinedIcon fontSize="small" />
      </Box>
      <Typography color="#A1A1AA" fontSize={11.5}>{children}</Typography>
    </Box>
  );
  const StatCard = ({ label, value, caption, icon, accent = "#60A5FA" }) => (
    <Paper sx={{ ...panelSx, p: 2.1, position: "relative", overflow: "hidden" }}>
      <Box sx={{ position: "absolute", top: 0, left: 0, width: 3, height: "100%", bgcolor: accent }} />
      <Stack direction="row" justifyContent="space-between" alignItems="center" spacing={1}>
        <Typography fontSize={11} color="#A1A1AA" fontWeight={600}>{label}</Typography>
        <Box sx={{ width: 30, height: 30, borderRadius: 2, display: "grid", placeItems: "center", bgcolor: `${accent}18`, color: accent }}>{icon}</Box>
      </Stack>
      <Typography sx={{ mt: 1.6, fontSize: { xs: 25, md: 29 }, lineHeight: 1.1, fontWeight: 750, letterSpacing: "-0.8px", color: "#F4F4F5", fontVariantNumeric: "tabular-nums" }}>{value}</Typography>
      <Typography fontSize={10} color="#71717A" sx={{ mt: 0.75 }}>{caption}</Typography>
    </Paper>
  );

  return (
    <>
      <SectionHeading
        eyebrow="WORKSPACE INSIGHTS"
        title="Analytics"
        description="A clear view of saved investigations, detected failures, and recurring patterns in your analyzed logs."
        action={
          <Button variant="outlined" size="small"
            startIcon={loading ? <CircularProgress size={14} color="inherit" /> : <RefreshOutlinedIcon />}
            onClick={loadAnalytics} disabled={loading}
            sx={{ borderColor: "#3F3F46", color: "#D4D4D8", borderRadius: 2, textTransform: "none", px: 1.6 }}>
            {loading ? "Updating…" : "Refresh data"}
          </Button>
        }
      />

      {error && <Alert severity="error" action={<Button color="inherit" size="small" onClick={loadAnalytics}>Retry</Button>}
        sx={{ mb: 2.5, bgcolor: "#2A1518", color: "#FCA5A5", border: "1px solid #54252B" }}>{error}</Alert>}

      {loading && !data ? (
        <Stack alignItems="center" justifyContent="center" spacing={1.5} sx={{ py: 11 }}>
          <CircularProgress size={28} sx={{ color: "#60A5FA" }} />
          <Typography fontSize={12} color="#81818B">Loading workspace analytics…</Typography>
        </Stack>
      ) : data ? (
        <>
          <Stack direction="row" alignItems="center" spacing={1} sx={{ mb: 1.6 }}>
            <Box sx={{ width: 7, height: 7, borderRadius: "50%", bgcolor: "#4ADE80" }} />
            <Typography fontSize={10} color="#A1A1AA">Data returned by your TRACEBACK backend</Typography>
            <Typography fontSize={10} color="#52525B">·</Typography>
            <Typography fontSize={10} color="#71717A">Refresh to fetch the latest totals</Typography>
          </Stack>

          <Box sx={{ display: "grid", gridTemplateColumns: { xs: "repeat(2, minmax(0, 1fr))", md: "repeat(4, minmax(0, 1fr))" }, gap: 1.5, mb: 2.2 }}>
            <StatCard label="Investigations" value={number(data.totals?.investigations)} caption="Saved investigation reports" icon={<SearchOutlinedIcon fontSize="small" />} accent="#60A5FA" />
            <StatCard label="Errors detected" value={number(data.totals?.errors_detected)} caption="Failure-level events recorded" icon={<ErrorOutlineOutlinedIcon fontSize="small" />} accent="#FB923C" />
            <StatCard label="Lines processed" value={number(data.totals?.lines_processed)} caption="Across saved investigations" icon={<DescriptionOutlinedIcon fontSize="small" />} accent="#A78BFA" />
            <StatCard label="Unique error types" value={number(data.totals?.unique_error_types)} caption="Distinct error signatures" icon={<BarChartOutlinedIcon fontSize="small" />} accent="#34D399" />
          </Box>

          <Box sx={{ display: "grid", gridTemplateColumns: { xs: "1fr", lg: "minmax(0, 1.3fr) minmax(300px, 0.8fr)" }, gap: 2, mb: 2 }}>
            <Paper sx={panelSx}>
              <PanelHeading eyebrow="TREND" title="Investigation activity"
                subtitle="Daily investigations and detected errors reported by the backend."
                trailing={<Chip size="small" label={`${daily.length} data points`} sx={{ bgcolor: "#1B1B22", color: "#A1A1AA", border: "1px solid #33333B", fontSize: 9 }} />} />
              {daily.length ? (
                <Stack spacing={1.8}>
                  <Stack direction="row" spacing={2.2} flexWrap="wrap">
                    <Stack direction="row" alignItems="center" spacing={0.7}><Box sx={{ width: 8, height: 8, borderRadius: 1, bgcolor: "#60A5FA" }} /><Typography fontSize={10} color="#A1A1AA">Investigations</Typography></Stack>
                    <Stack direction="row" alignItems="center" spacing={0.7}><Box sx={{ width: 8, height: 8, borderRadius: 1, bgcolor: "#A78BFA" }} /><Typography fontSize={10} color="#A1A1AA">Errors</Typography></Stack>
                  </Stack>
                  <Stack spacing={1.8}>
                    {daily.map((day, index) => (
                      <Box key={`${day.date}-${index}`}>
                        <Stack direction="row" alignItems="center" justifyContent="space-between" sx={{ mb: 0.8 }}>
                          <Typography fontSize={11} color="#D4D4D8" fontWeight={600}>{day.date}</Typography>
                          <Stack direction="row" spacing={1.5}>
                            <Typography fontSize={10} color="#93C5FD" sx={{ fontVariantNumeric: "tabular-nums" }}>{number(day.investigations)} investigations</Typography>
                            <Typography fontSize={10} color="#C4B5FD" sx={{ fontVariantNumeric: "tabular-nums" }}>{number(day.errors)} errors</Typography>
                          </Stack>
                        </Stack>
                        <Stack spacing={0.55}>
                          <Box sx={{ height: 7, bgcolor: "#25252C", borderRadius: 10, overflow: "hidden" }} title={`${number(day.investigations)} investigations`}>
                            <Box sx={{ width: `${Math.max(day.investigations ? 1.5 : 0, (Number(day.investigations || 0) / maxInvestigations) * 100)}%`, height: "100%", bgcolor: "#60A5FA", borderRadius: 10 }} />
                          </Box>
                          <Box sx={{ height: 5, bgcolor: "#25252C", borderRadius: 10, overflow: "hidden" }} title={`${number(day.errors)} errors`}>
                            <Box sx={{ width: `${Math.max(day.errors ? 1.5 : 0, (Number(day.errors || 0) / maxDailyErrors) * 100)}%`, height: "100%", bgcolor: "#A78BFA", borderRadius: 10 }} />
                          </Box>
                        </Stack>
                      </Box>
                    ))}
                  </Stack>
                  <Typography fontSize={9.5} color="#656570" sx={{ pt: 0.6 }}>
                    Each series is scaled independently to show its day-to-day pattern; compare the displayed counts, not bar lengths between series.
                  </Typography>
                </Stack>
              ) : <EmptyState>No daily activity has been returned yet. Complete and save an investigation to populate this view.</EmptyState>}
            </Paper>

            <Paper sx={panelSx}>
              <PanelHeading eyebrow="EVENT BREAKDOWN" title="Severity distribution"
                subtitle="Severity counts returned for the saved investigation data."
                trailing={<Chip size="small" label={`${number(totalSeverityEvents)} events`} sx={{ bgcolor: "#1B1B22", color: "#A1A1AA", border: "1px solid #33333B", fontSize: 9 }} />} />
              {severity.length ? (
                <Stack spacing={2.1}>
                  {severity.map((item, index) => {
                    const tone = severityColor(item.name);
                    const share = totalSeverityEvents ? (Number(item.count || 0) / totalSeverityEvents) * 100 : 0;
                    return <Box key={`${item.name}-${index}`}>
                      <Stack direction="row" alignItems="center" justifyContent="space-between" sx={{ mb: 0.75 }}>
                        <Stack direction="row" alignItems="center" spacing={1}><Box sx={{ width: 8, height: 8, borderRadius: "50%", bgcolor: tone }} /><Typography fontSize={11.5} color="#E4E4E7" fontWeight={600}>{item.name}</Typography></Stack>
                        <Stack direction="row" spacing={1} alignItems="baseline"><Typography fontSize={12} color="#F4F4F5" fontWeight={700}>{number(item.count)}</Typography><Typography fontSize={9.5} color="#71717A">{share.toFixed(1)}%</Typography></Stack>
                      </Stack>
                      <Box sx={{ height: 7, bgcolor: "#25252C", borderRadius: 10, overflow: "hidden" }}><Box sx={{ width: `${share}%`, height: "100%", bgcolor: tone, borderRadius: 10 }} /></Box>
                    </Box>;
                  })}
                  <Typography fontSize={9.5} color="#656570" sx={{ pt: 0.5 }}>Percentages are calculated from the severity counts shown here.</Typography>
                </Stack>
              ) : <EmptyState>No severity breakdown is available in the returned analytics data.</EmptyState>}
            </Paper>
          </Box>

          <Box sx={{ display: "grid", gridTemplateColumns: { xs: "1fr", lg: "repeat(2, minmax(0, 1fr))" }, gap: 2, mb: 2 }}>
            <Paper sx={panelSx}>
              <PanelHeading eyebrow="REPEATED SIGNATURES" title="Most frequent errors"
                subtitle="Highest-count error signatures in the returned data."
                trailing={<Chip size="small" label={`${topErrors.length} patterns`} sx={{ bgcolor: "#1B1B22", color: "#A1A1AA", border: "1px solid #33333B", fontSize: 9 }} />} />
              {topErrors.length ? <Stack spacing={1.7}>
                {topErrors.map((item, index) => {
                  const share = totalTopErrorOccurrences ? (Number(item.count || 0) / totalTopErrorOccurrences) * 100 : 0;
                  return <Box key={`${item.name}-${index}`}>
                    <Stack direction="row" alignItems="flex-start" spacing={1.1} sx={{ mb: 0.75 }}>
                      <Typography fontSize={10} color="#71717A" sx={{ pt: 0.1, width: 19, flexShrink: 0 }}>{String(index + 1).padStart(2, "0")}</Typography>
                      <Typography fontSize={11} color="#D4D4D8" sx={{ flex: 1, minWidth: 0, overflowWrap: "anywhere", lineHeight: 1.5 }}>{item.name}</Typography>
                      <Box sx={{ textAlign: "right", flexShrink: 0 }}><Typography fontSize={11.5} fontWeight={700} color="#F4F4F5">{number(item.count)}</Typography><Typography fontSize={9} color="#71717A">{share.toFixed(1)}% of listed</Typography></Box>
                    </Stack>
                    <Box sx={{ ml: 3.7, height: 5, bgcolor: "#25252C", borderRadius: 10, overflow: "hidden" }}><Box sx={{ width: `${(Number(item.count || 0) / maxError) * 100}%`, height: "100%", bgcolor: "#60A5FA", borderRadius: 10 }} /></Box>
                  </Box>;
                })}
              </Stack> : <EmptyState>No recurring error signatures are available yet.</EmptyState>}
            </Paper>

            <Paper sx={panelSx}>
              <PanelHeading eyebrow="CLASSIFICATION" title="Error categories" subtitle="Category counts from the log parser."
                trailing={<Chip size="small" label={`${categories.length} categories`} sx={{ bgcolor: "#1B1B22", color: "#A1A1AA", border: "1px solid #33333B", fontSize: 9 }} />} />
              {categories.length ? <Stack spacing={1.6}>
                {categories.map((item, index) => <Box key={`${item.name}-${index}`}>
                  <Stack direction="row" alignItems="center" justifyContent="space-between" sx={{ mb: 0.7 }}>
                    <Stack direction="row" alignItems="center" spacing={1}>
                      <Box sx={{ width: 25, height: 25, borderRadius: 1.5, bgcolor: "#1B2433", color: "#93C5FD", display: "grid", placeItems: "center", fontSize: 9, fontWeight: 750 }}>{index + 1}</Box>
                      <Typography fontSize={11.5} color="#D4D4D8">{item.name}</Typography>
                    </Stack>
                    <Typography fontSize={11.5} color="#F4F4F5" fontWeight={700}>{number(item.count)}</Typography>
                  </Stack>
                  <Box sx={{ ml: 4.5, height: 5, bgcolor: "#25252C", borderRadius: 10, overflow: "hidden" }}><Box sx={{ width: `${(Number(item.count || 0) / maxCategory) * 100}%`, height: "100%", bgcolor: "#34D399", borderRadius: 10 }} /></Box>
                </Box>)}
              </Stack> : <EmptyState>No category information has been returned yet.</EmptyState>}
            </Paper>
          </Box>

          <Paper sx={panelSx}>
            <PanelHeading eyebrow="INVESTIGATION LOG" title="Recent analyzed files"
              subtitle="Most recent saved reports included in the analytics response."
              trailing={<Typography fontSize={10} color="#81818B">{recentFiles.length} records</Typography>} />
            {recentFiles.length ? <Stack spacing={0} divider={<Divider flexItem sx={{ borderColor: "#292930" }} />}>
              {recentFiles.map((item, index) => <Stack key={item.id ?? `${item.filename}-${index}`}
                direction={{ xs: "column", sm: "row" }} alignItems={{ xs: "flex-start", sm: "center" }}
                justifyContent="space-between" spacing={1.2} sx={{ py: 1.45 }}>
                <Stack direction="row" alignItems="center" spacing={1.3} sx={{ minWidth: 0 }}>
                  <Box sx={{ width: 36, height: 36, borderRadius: 2, display: "grid", placeItems: "center", bgcolor: "#1B2433", color: "#93C5FD", flexShrink: 0 }}><DescriptionOutlinedIcon fontSize="small" /></Box>
                  <Box sx={{ minWidth: 0 }}>
                    <Typography fontSize={11.5} fontWeight={650} color="#E4E4E7" sx={{ overflowWrap: "anywhere" }}>{item.filename || "Untitled log"}</Typography>
                    <Typography fontSize={10} color="#71717A">{formatDate(item.created_at)} · {number(item.total_lines)} lines processed</Typography>
                  </Box>
                </Stack>
                <Stack direction="row" alignItems="center" spacing={1} sx={{ pl: { xs: 5.5, sm: 0 } }}>
                  <Typography fontSize={10} color="#81818B">Detected errors</Typography>
                  <Chip size="small" label={number(item.total_errors)} sx={{ bgcolor: Number(item.total_errors) > 0 ? "#2A1B18" : "#1B1B22", color: Number(item.total_errors) > 0 ? "#FDBA74" : "#A1A1AA", fontWeight: 700, fontSize: 10 }} />
                </Stack>
              </Stack>)}
            </Stack> : <EmptyState>Saved investigation files will appear here after an analysis is completed and stored.</EmptyState>}
          </Paper>

          {data.data_note && <Box sx={{ mt: 1.3, px: 0.4 }}><Typography fontSize={10} color="#71717A" lineHeight={1.7}>{data.data_note}</Typography></Box>}
        </>
      ) : null}
    </>
  );
}

function PlaceholderPage({ page, onNavigate }) {
  const [expandedFaq, setExpandedFaq] = useState(0);
  const isSettings = page === "Settings";
  const panelSx = {
    p: { xs: 2, sm: 2.5 },
    bgcolor: "#111114",
    border: "1px solid #27272A",
    borderRadius: 3,
    boxShadow: "none",
    minWidth: 0,
  };

  const faqs = [
    {
      question: "What does TRACEBACK analyze?",
      answer: "TRACEBACK parses application logs, identifies structured events and error patterns, groups related failures where evidence supports the relationship, and builds an investigation report.",
    },
    {
      question: "Does TRACEBACK automatically know the root cause?",
      answer: "No. It surfaces evidence, likely explanations, and troubleshooting references. A suggested relationship is not proof of causation; verify it against the original logs and your system context.",
    },
    {
      question: "What happens to unrecognized log lines?",
      answer: "Unrecognized lines are retained as unstructured context rather than silently discarded. They may still help explain the events around a failure.",
    },
    {
      question: "How should I read a failure timeline?",
      answer: "Use the timeline to follow the observed order of events. The first observed failure is the earliest relevant failure found in the supplied log, not necessarily the first event that occurred in the wider system.",
    },
    {
      question: "Can I use the knowledge base as a definitive fix?",
      answer: "Treat retrieved documents as troubleshooting guidance. Check that the error signature and environment match your case before applying a suggested step.",
    },
  ];

  return (
    <>
      <SectionHeading
        eyebrow={isSettings ? "WORKSPACE" : "RESOURCES"}
        title={isSettings ? "Settings" : "Help & Support"}
        description={isSettings
          ? "Review how this TRACEBACK workspace is configured and how investigation data is handled."
          : "A practical guide to investigating logs, interpreting evidence, and using TRACEBACK safely."}
        action={!isSettings && (
          <Button
            variant="contained"
            size="small"
            startIcon={<SearchOutlinedIcon />}
            onClick={() => onNavigate?.("Investigate Logs")}
            sx={{ bgcolor: "#2563EB", "&:hover": { bgcolor: "#1D4ED8" }, borderRadius: 2, textTransform: "none", px: 1.7 }}
          >
            Start an investigation
          </Button>
        )}
      />

      {isSettings ? (
        <Stack spacing={2}>
          <Paper sx={panelSx}>
            <Stack direction="row" alignItems="center" spacing={1.5} sx={{ mb: 2.2 }}>
              <Box sx={{ width: 38, height: 38, borderRadius: 2, bgcolor: "#1D293B", color: "#93C5FD", display: "grid", placeItems: "center" }}>
                <ShieldOutlinedIcon fontSize="small" />
              </Box>
              <Box>
                <Typography fontSize={14} fontWeight={700}>Workspace overview</Typography>
                <Typography fontSize={11} color="#71717A">Current application configuration</Typography>
              </Box>
            </Stack>
            <Box sx={{ display: "grid", gridTemplateColumns: { xs: "1fr", sm: "repeat(2, minmax(0, 1fr))" }, gap: 1.2 }}>
              {[
                ["Application", "TRACEBACK"],
                ["Interface", "React + Material UI"],
                ["Analysis service", "Flask API"],
                ["API endpoint", "http://127.0.0.1:5001/api"],
                ["Workspace mode", "Local development"],
                ["Appearance", "Dark interface"],
              ].map(([label, value]) => (
                <Box key={label} sx={{ p: 1.5, bgcolor: "#0C0C0F", border: "1px solid #27272A", borderRadius: 2 }}>
                  <Typography fontSize={10} color="#71717A" sx={{ mb: 0.55 }}>{label}</Typography>
                  <Typography fontSize={12} fontWeight={600} sx={{ overflowWrap: "anywhere" }}>{value}</Typography>
                </Box>
              ))}
            </Box>
          </Paper>

          <Paper sx={panelSx}>
            <Stack direction="row" alignItems="center" spacing={1.2} sx={{ mb: 1.5 }}>
              <ShieldOutlinedIcon sx={{ color: "#60A5FA" }} fontSize="small" />
              <Typography fontSize={14} fontWeight={700}>Privacy & data handling</Typography>
            </Stack>
            <Stack spacing={1.5}>
              {[
                ["Sensitive-value redaction", "The project includes heuristic redaction for patterns such as passwords, API keys, email addresses, bearer tokens, and credential URLs. Review exported reports before sharing them."],
                ["Local API connection", "The frontend is configured to communicate with the Flask API at the local address shown above. This is a development configuration, not a statement about production hosting."],
                ["Investigation storage", "Saved investigation history is provided by the backend. Use the History page to review or delete individual saved reports."],
                ["AI-assisted guidance", "Treat classifications, related-event groupings, and retrieved troubleshooting suggestions as decision support. Validate important conclusions against source logs and system telemetry."],
              ].map(([heading, body]) => (
                <Box key={heading}>
                  <Typography fontSize={12} fontWeight={650} sx={{ mb: 0.45 }}>{heading}</Typography>
                  <Typography fontSize={11.5} color="#A1A1AA" lineHeight={1.75}>{body}</Typography>
                </Box>
              ))}
            </Stack>
          </Paper>

          <Paper sx={panelSx}>
            <Typography fontSize={14} fontWeight={700} sx={{ mb: 0.6 }}>Workspace shortcuts</Typography>
            <Typography fontSize={11} color="#71717A" sx={{ mb: 1.8 }}>Jump to the areas used most often during an investigation.</Typography>
            <Stack direction={{ xs: "column", sm: "row" }} spacing={1}>
              <Button variant="outlined" startIcon={<SearchOutlinedIcon />} onClick={() => onNavigate?.("Investigate Logs")} sx={{ borderColor: "#3F3F46", color: "#D4D4D8", textTransform: "none", borderRadius: 2 }}>Investigate logs</Button>
              <Button variant="outlined" startIcon={<HistoryOutlinedIcon />} onClick={() => onNavigate?.("Investigation History")} sx={{ borderColor: "#3F3F46", color: "#D4D4D8", textTransform: "none", borderRadius: 2 }}>View history</Button>
              <Button variant="outlined" startIcon={<MenuBookOutlinedIcon />} onClick={() => onNavigate?.("Knowledge Base")} sx={{ borderColor: "#3F3F46", color: "#D4D4D8", textTransform: "none", borderRadius: 2 }}>Knowledge base</Button>
            </Stack>
          </Paper>
        </Stack>
      ) : (
        <Stack spacing={2}>
          <Paper sx={{ ...panelSx, background: "linear-gradient(135deg, #111827 0%, #111114 68%)" }}>
            <Stack direction={{ xs: "column", sm: "row" }} alignItems={{ xs: "flex-start", sm: "center" }} justifyContent="space-between" spacing={2}>
              <Box sx={{ maxWidth: 560 }}>
                <Typography fontSize={16} fontWeight={700}>Your log investigation workflow</Typography>
                <Typography fontSize={12} color="#A1A1AA" lineHeight={1.8} sx={{ mt: 0.8 }}>
                  Upload a log file or paste log text, run an investigation, then review the evidence, failure chain, and troubleshooting references.
                </Typography>
              </Box>
              <Button variant="contained" startIcon={<SearchOutlinedIcon />} onClick={() => onNavigate?.("Investigate Logs")} sx={{ bgcolor: "#2563EB", "&:hover": { bgcolor: "#1D4ED8" }, borderRadius: 2, textTransform: "none", flexShrink: 0 }}>
                Investigate logs
              </Button>
            </Stack>
          </Paper>

          <Paper sx={panelSx}>
            <Typography fontSize={14} fontWeight={700} sx={{ mb: 2 }}>Quick start</Typography>
            <Stack spacing={0}>
              {[
                ["01", "Provide your logs", "Open Investigate Logs and upload a supported log file or paste log content."],
                ["02", "Run the analysis", "Start the investigation and allow the backend to parse events and identify error patterns."],
                ["03", "Review the evidence", "Inspect detected errors, surrounding context, the first observed failure, and any cautiously linked events."],
                ["04", "Check suggested guidance", "Review retrieved knowledge-base references and validate each recommendation against your environment."],
                ["05", "Revisit the report", "Use Investigation History to reopen a saved report and compare findings over time."],
              ].map(([number, heading, body], index) => (
                <Stack key={number} direction="row" spacing={1.5} sx={{ py: 1.45, borderBottom: index === 4 ? 0 : "1px solid #27272A" }}>
                  <Box sx={{ width: 30, height: 30, borderRadius: 2, bgcolor: "#1D293B", color: "#93C5FD", display: "grid", placeItems: "center", fontSize: 10, fontWeight: 700, flexShrink: 0 }}>{number}</Box>
                  <Box>
                    <Typography fontSize={12} fontWeight={650}>{heading}</Typography>
                    <Typography fontSize={11} color="#A1A1AA" lineHeight={1.7} sx={{ mt: 0.35 }}>{body}</Typography>
                  </Box>
                </Stack>
              ))}
            </Stack>
          </Paper>

          <Paper sx={panelSx}>
            <Typography fontSize={14} fontWeight={700} sx={{ mb: 0.5 }}>Frequently asked questions</Typography>
            <Typography fontSize={11} color="#71717A" sx={{ mb: 1.3 }}>Understand what the analysis can — and cannot — tell you.</Typography>
            <Stack spacing={0}>
              {faqs.map((faq, index) => (
                <Box key={faq.question} sx={{ borderTop: "1px solid #27272A" }}>
                  <Button
                    fullWidth
                    onClick={() => setExpandedFaq(expandedFaq === index ? -1 : index)}
                    endIcon={<KeyboardArrowDownOutlinedIcon sx={{ transform: expandedFaq === index ? "rotate(180deg)" : "none", transition: "transform 160ms" }} />}
                    sx={{ justifyContent: "space-between", textAlign: "left", py: 1.45, px: 0.5, color: "#E4E4E7", textTransform: "none", fontSize: 12, fontWeight: 600, "&:hover": { bgcolor: "transparent", color: "#93C5FD" } }}
                  >
                    {faq.question}
                  </Button>
                  {expandedFaq === index && (
                    <Typography fontSize={11.5} color="#A1A1AA" lineHeight={1.8} sx={{ px: 0.5, pb: 1.6, maxWidth: 850 }}>
                      {faq.answer}
                    </Typography>
                  )}
                </Box>
              ))}
            </Stack>
          </Paper>

          <Paper sx={{ ...panelSx, borderColor: "#3B3323", bgcolor: "#17140E" }}>
            <Stack direction="row" spacing={1.2} alignItems="flex-start">
              <ErrorOutlineOutlinedIcon sx={{ color: "#FBBF24", mt: 0.15 }} fontSize="small" />
              <Box>
                <Typography fontSize={12} fontWeight={700} color="#FDE68A">Important: verify before acting</Typography>
                <Typography fontSize={11} color="#D6C7A1" lineHeight={1.75} sx={{ mt: 0.45 }}>
                  Logs can be incomplete, timestamps can be misleading, and nearby events are not automatically causally related. Use TRACEBACK to accelerate investigation, not as a substitute for validating changes in your own environment.
                </Typography>
              </Box>
            </Stack>
          </Paper>
        </Stack>
      )}
    </>
  );
}

function App() {
  const [activePage, setActivePage] = useState("Overview");
  const [apiOnline, setApiOnline] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [profileAnchor, setProfileAnchor] = useState(null);
  const [stats, setStats] = useState(() => overviewCache?.stats ?? null);
  const [recent, setRecent] = useState(() => overviewCache?.recent ?? []);
  const [overviewLoading, setOverviewLoading] = useState(() => overviewCache === null);
  const theme = useTheme();
  const isMobile = useMediaQuery(theme.breakpoints.down("md"));

  const openInvestigation = () => {
    setActivePage("Investigate Logs");
    setMobileOpen(false);
  };

  const navigate = (page) => {
    setActivePage(page);
    setMobileOpen(false);
    setProfileAnchor(null);
  };

  const pageDescription =
    activePage === "Overview"
      ? "Your investigation workspace"
      : pageDescriptions[activePage] || "Manage your TRACEBACK workspace";

  const loadOverview = useCallback(async () => {
    setOverviewLoading(true);
    try {
      const [statsResponse, historyResponse] = await Promise.all([
        api.get("/stats"),
        api.get("/investigations", { params: { limit: 4 } }),
      ]);
      setStats(statsResponse.data.stats);
      const latestRecent = historyResponse.data.investigations || [];
      overviewCache = { stats: statsResponse.data.stats, recent: latestRecent };
      setRecent(latestRecent);
    } catch {
      setStats(null);
      setRecent([]);
    } finally {
      setOverviewLoading(false);
    }
  }, []);

  useEffect(() => {
    checkBackendHealth()
      .then(() => setApiOnline(true))
      .catch(() => setApiOnline(false));
  }, []);

  useEffect(() => {
    if (activePage === "Investigate Logs") overviewCache = null;
    if (activePage === "Overview" && overviewCache === null) loadOverview();
  }, [activePage, loadOverview]);

  const sidebarContent = (
    <Box sx={{
      width: 264, height: "100%", display: "flex", flexDirection: "column",
      px: 2, py: 2.5, bgcolor: "#0C0C0F", color: "#F4F4F5",
      borderRight: "1px solid #27272A", boxSizing: "border-box",
    }}>
      <Stack direction="row" alignItems="center" spacing={1.3} sx={{ px: 0.7, mb: 4.5 }}>
        <Box sx={{ width: 38, height: 38, flexShrink: 0, borderRadius: 2.2, bgcolor: "#2563EB", display: "grid", placeItems: "center", boxShadow: "0 5px 18px rgba(37,99,235,.22)" }}>
          <ShieldOutlinedIcon sx={{ color: "white", fontSize: 22 }} />
        </Box>
        <Box>
          <Typography fontWeight={800} fontSize={16} letterSpacing={0.7}>TRACEBACK</Typography>
          <Typography fontSize={9} color="#71717A" letterSpacing={1.35}>AI LOG INVESTIGATOR</Typography>
        </Box>
        {isMobile && <Box sx={{ flex: 1 }} />}
        {isMobile && <IconButton onClick={() => setMobileOpen(false)} size="small" sx={{ color: "#A1A1AA" }}><CloseOutlinedIcon /></IconButton>}
      </Stack>

      <Typography sx={{ px: 1.2, mb: 1.1, fontSize: 10, fontWeight: 750, color: "#71717A", letterSpacing: 1.35 }}>WORKSPACE</Typography>
      <Stack spacing={0.55}>
        {navigation.map((item) => {
          const selected = activePage === item.label;
          return (
            <Button key={item.label} onClick={() => navigate(item.label)} startIcon={item.icon} fullWidth
              sx={{
                justifyContent: "flex-start", textAlign: "left", minHeight: 42,
                fontSize: 13, fontWeight: selected ? 700 : 500,
                color: selected ? "#BFDBFE" : "#A1A1AA",
                bgcolor: selected ? "rgba(59,130,246,.14)" : "transparent",
                border: "1px solid", borderColor: selected ? "rgba(59,130,246,.20)" : "transparent",
                borderRadius: 2, px: 1.4, py: 1,
                "&:hover": { bgcolor: selected ? "rgba(59,130,246,.19)" : "rgba(255,255,255,.045)" },
                "& .MuiButton-startIcon": { mr: 1.5, "& svg": { fontSize: 19 } },
              }}>
              {item.label}
            </Button>
          );
        })}
      </Stack>

      <Divider sx={{ my: 2.6, borderColor: "#27272A" }} />
      <Typography sx={{ px: 1.2, mb: 1.1, fontSize: 10, fontWeight: 750, color: "#71717A", letterSpacing: 1.35 }}>PREFERENCES</Typography>
      <Stack spacing={0.55}>
        {secondaryNavigation.map((item) => (
          <Button key={item.label} startIcon={item.icon} fullWidth onClick={() => navigate(item.label)}
            sx={{ justifyContent: "flex-start", minHeight: 40, fontSize: 13, fontWeight: 500,
              color: activePage === item.label ? "#BFDBFE" : "#A1A1AA", borderRadius: 2, px: 1.4,
              "&:hover": { bgcolor: "rgba(255,255,255,.045)" },
              "& .MuiButton-startIcon svg": { fontSize: 19 } }}>
            {item.label}
          </Button>
        ))}
      </Stack>

      <Box sx={{ flex: 1 }} />
      <Paper variant="outlined" sx={{ p: 1.7, bgcolor: "#111114", borderColor: "#27272A", borderRadius: 2.5 }}>
        <Stack direction="row" alignItems="center" spacing={1}>
          <ShieldOutlinedIcon sx={{ color: "#60A5FA", fontSize: 18 }} />
          <Typography fontSize={12} fontWeight={700}>Privacy-first</Typography>
        </Stack>
        <Typography fontSize={11} color="#A1A1AA" sx={{ mt: 0.8, lineHeight: 1.65 }}>
          Sensitive information is redacted before analysis. Redaction is heuristic, not exhaustive.
        </Typography>
      </Paper>

      <Button onClick={(event) => setProfileAnchor(event.currentTarget)} fullWidth
        sx={{ mt: 1.8, p: 1, justifyContent: "flex-start", borderRadius: 2, color: "#E4E4E7", textTransform: "none",
          "&:hover": { bgcolor: "rgba(255,255,255,.05)" } }}>
        <Avatar sx={{ width: 34, height: 34, mr: 1.2, fontSize: 11, fontWeight: 700, bgcolor: "#1E3A8A" }}>TB</Avatar>
        <Box sx={{ flex: 1, textAlign: "left" }}>
          <Typography fontSize={12} fontWeight={700}>Workspace</Typography>
          <Typography fontSize={10} color="#71717A">Personal workspace</Typography>
        </Box>
        <KeyboardArrowDownOutlinedIcon sx={{ color: "#71717A", fontSize: 19 }} />
      </Button>
      <Menu anchorEl={profileAnchor} open={Boolean(profileAnchor)} onClose={() => setProfileAnchor(null)}
        PaperProps={{ sx: { mt: 1, minWidth: 205, bgcolor: "#18181B", color: "#E4E4E7", border: "1px solid #3F3F46", borderRadius: 2 } }}>
        <MenuItem disabled sx={{ fontSize: 11, opacity: "1 !important", color: "#71717A !important" }}>WORKSPACE MENU</MenuItem>
        <MenuItem onClick={() => navigate("Settings")} sx={{ fontSize: 13 }}>Settings</MenuItem>
        <MenuItem onClick={() => navigate("Help & Support")} sx={{ fontSize: 13 }}>Help &amp; Support</MenuItem>
        <Divider sx={{ borderColor: "#3F3F46" }} />
        <MenuItem disabled sx={{ fontSize: 12 }}>Account management coming soon</MenuItem>
      </Menu>
    </Box>
  );

  return (
    <Box sx={{ display: "flex", minHeight: "100vh", width: "100%", bgcolor: "#09090B", color: "#F4F4F5" }}>
      {!isMobile && <Box sx={{ width: 264, flexShrink: 0 }}>{sidebarContent}</Box>}
      <Drawer anchor="left" open={mobileOpen} onClose={() => setMobileOpen(false)}
        PaperProps={{ sx: { width: 264, bgcolor: "#0C0C0F", borderRight: "1px solid #27272A" } }}>
        {sidebarContent}
      </Drawer>

      <Box sx={{ flex: 1, minWidth: 0, minHeight: "100vh" }}>
        <Box component="header" sx={{
          minHeight: 68, px: { xs: 2, sm: 3, lg: 4 }, display: "flex",
          alignItems: "center", justifyContent: "space-between", gap: 2,
          borderBottom: "1px solid #27272A", bgcolor: "rgba(9,9,11,.94)",
          position: "sticky", top: 0, zIndex: 10, backdropFilter: "blur(14px)",
        }}>
          <Stack direction="row" alignItems="center" spacing={1.5} sx={{ minWidth: 0 }}>
            {isMobile && <IconButton onClick={() => setMobileOpen(true)} sx={{ color: "#D4D4D8", ml: -1 }}><MenuOutlinedIcon /></IconButton>}
            <Box sx={{ minWidth: 0 }}>
              <Stack direction="row" spacing={1} alignItems="center">
                <Typography fontSize={11} color="#71717A">Workspace</Typography>
                <Typography fontSize={11} color="#52525B">/</Typography>
                <Typography fontSize={12} fontWeight={700} noWrap>{activePage}</Typography>
              </Stack>
              {!isMobile && <Typography fontSize={11} color="#71717A" sx={{ mt: 0.2 }}>{pageDescription}</Typography>}
            </Box>
          </Stack>
          <Chip icon={<CheckCircleOutlinedIcon />} label={apiOnline ? "API connected" : "API offline"} size="small"
            sx={{ flexShrink: 0, height: 28, fontSize: 11, fontWeight: 600,
              color: apiOnline ? "#86EFAC" : "#FCA5A5",
              bgcolor: apiOnline ? "rgba(34,197,94,.08)" : "rgba(239,68,68,.08)",
              border: "1px solid", borderColor: apiOnline ? "rgba(34,197,94,.18)" : "rgba(239,68,68,.18)",
              "& .MuiChip-icon": { fontSize: 15, color: apiOnline ? "#4ADE80" : "#F87171" } }} />
        </Box>

        <Box sx={{ maxWidth: 1500, mx: "auto", width: "100%", p: { xs: 2, sm: 3, lg: 4 } }}>
          {activePage === "Overview" && <OverviewPage onInvestigate={openInvestigation} stats={stats} recent={recent} loading={overviewLoading} onHistory={() => navigate("Investigation History")} />}
          {activePage === "Investigate Logs" && <Investigate />}
          {activePage === "Investigation History" && <HistoryPage onInvestigate={openInvestigation} />}
          {activePage === "Knowledge Base" && <KnowledgeBasePage />}
          {activePage === "Analytics" && <AnalyticsPage />}
          {["Settings", "Help & Support"].includes(activePage) && <PlaceholderPage page={activePage} onNavigate={navigate} />}
          <Typography sx={{ textAlign: "center", mt: 5, fontSize: 10, color: "#52525B" }}>
            TRACEBACK · Evidence-grounded AI log investigation
          </Typography>
        </Box>
      </Box>
    </Box>
  );
}

export default App;
