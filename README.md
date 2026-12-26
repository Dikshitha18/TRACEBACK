# TRACEBACK — Evidence-Grounded AI Log Investigator

**An AI-assisted log investigation platform that identifies failures, reconstructs error sequences, retrieves relevant troubleshooting knowledge, and presents evidence-backed insights.**

TRACEBACK is a full-stack log investigation application designed to help developers understand application failures without manually searching through thousands of log lines.

It combines structured log parsing, failure-chain analysis, sensitive-data redaction, semantic knowledge retrieval, and an interactive investigation dashboard.

---

## Key Features

- **Intelligent Log Parsing:** Extracts timestamps, severity levels, exceptions, error messages, and other structured information from application logs.
- **Failure Chain Analysis:** Identifies the earliest observed failure and connects related events using available evidence.
- **Evidence Explorer:** Displays relevant log lines, traceback frames, and event relationships.
- **Semantic Knowledge Retrieval:** Uses Sentence Transformers and FAISS to retrieve relevant troubleshooting documentation.
- **Similarity Threshold Filtering:** Rejects insufficiently relevant retrieval results instead of presenting unsupported recommendations.
- **Sensitive Information Redaction:** Detects and masks supported secrets and sensitive information before analysis.
- **Troubleshooting Recommendations:** Provides investigation steps grounded in the local knowledge base.
- **Investigation History:** Stores investigation reports in SQLite.
- **Unknown Error Handling:** Preserves and reports errors that are not sufficiently covered by the knowledge base.
- **Interactive Dashboard:** Displays investigation summaries, failure timelines, recommendations, and supporting evidence.

---

## Architecture

```mermaid
flowchart TD
    A[Developer uploads log file] --> B[React + Material UI Frontend]
    B --> C[Flask REST API]
    C --> D[Sensitive Data Redaction]
    D --> E[Structured Log Parser]
    E --> F[Failure Chain Analysis]
    F --> G[Knowledge Retrieval]
    G --> H[Sentence Transformers]
    H --> I[FAISS Similarity Search]
    I --> J[Relevance and Threshold Filtering]
    J --> K[Evidence-Based Investigation Report]
    K --> L[SQLite Investigation History]
    K --> M[React Investigation Dashboard]
```

### Investigation Workflow

1. The developer uploads a supported log file.
2. The backend validates the uploaded file.
3. Sensitive information is redacted.
4. The parser extracts structured events and errors.
5. Failure-chain analysis identifies the first observed failure and related events.
6. The retrieval engine searches the troubleshooting knowledge base.
7. Similarity and category checks filter retrieval results.
8. The backend generates an investigation report containing findings, evidence, and recommendations.
9. The report is stored in SQLite and displayed in the frontend.

**Important:** TRACEBACK distinguishes observed evidence from inferred relationships. Correlation between events does not automatically establish causation.

---

## Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | React 19, JavaScript, Material UI |
| UI and Charts | MUI, Recharts |
| API Communication | Axios |
| Backend | Python, Flask, Flask-CORS |
| Log Processing | Python |
| Semantic Embeddings | Sentence Transformers |
| Vector Search | FAISS |
| Numerical Processing | NumPy |
| Database | SQLite |
| Additional Interface | Streamlit |
| Testing | Pytest |
| Build Tool | Vite |

### Retrieval Model

TRACEBACK uses:

`sentence-transformers/all-MiniLM-L6-v2`

Document and query embeddings are normalized before similarity search. FAISS uses an inner-product index, which gives cosine similarity for normalized vectors.

The configured initial similarity threshold is **0.30**.

---

## Project Structure

```text
TRACEBACK/
│
├── backend/
│   └── server.py
│
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── assets/
│   │   ├── pages/
│   │   │   └── Investigate.jsx
│   │   ├── services/
│   │   │   └── api.js
│   │   ├── theme/
│   │   ├── App.jsx
│   │   ├── App.css
│   │   └── main.jsx
│   ├── package.json
│   ├── package-lock.json
│   └── .env.example
│
├── docs/
│   ├── evaluation/
│   │   ├── retrieval_evaluation.json
│   │   ├── threshold_calibration.json
│   │   └── threshold_validation.json
│   └── examples/
│       ├── api_response.json
│       └── unknown_response.json
│
├── knowledge_base/
│   └── documents.json
│
├── sample_logs/
│   ├── api_test.log
│   └── unknown_test.log
│
├── tests/
│
├── build_index.py
├── calibrate_threshold.py
├── evaluate_retrieval.py
├── validate_threshold.py
├── log_parser.py
├── failure_chain.py
├── redact.py
├── retriever.py
├── app.py
├── requirements.txt
├── requirements-test.txt
└── .gitignore
```

The FAISS index and its metadata are generated locally using `build_index.py` and are not committed to the repository.

---

## Getting Started

### Prerequisites

- Python 3.12 recommended
- Node.js and npm
- Git

### 1. Clone the repository

```bash
git clone https://github.com/Dikshitha18/TRACEBACK.git
cd TRACEBACK
```

### 2. Set up the Python environment

On Windows PowerShell:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
pip install -r requirements.txt
```

### 3. Build the knowledge index

```powershell
python build_index.py
```

This generates:

- `vector_store/knowledge_base.faiss`
- `vector_store/metadata.json`

The first execution downloads the configured Sentence Transformer model if it is not already available locally. Internet access is required for this initial download.

### 4. Start the Flask backend

From the project root:

```powershell
python -c "from backend.server import app; app.run(host='127.0.0.1', port=5001, debug=False, use_reloader=False)"
```

The backend will be available at:

`http://127.0.0.1:5001`

### 5. Configure and start the frontend

Open another terminal:

```powershell
cd frontend
npm install
```

Create your local environment file:

```powershell
Copy-Item .env.example .env
```

The default configuration is:

```env
VITE_API_BASE_URL=http://127.0.0.1:5001/api
```

Start the frontend:

```powershell
npm run dev
```

Open the local URL displayed by Vite, typically:

`http://localhost:5173`

### 6. Optional: Run the Streamlit interface

From the project root, with the Python environment activated:

```powershell
streamlit run app.py
```

---

## API Endpoints

The Flask backend exposes the following endpoints:

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Root endpoint |
| GET | `/api/health` | Backend health check |
| POST | `/api/investigate` | Upload and investigate a log file |
| GET | `/api/investigations` | Retrieve investigation history |
| GET | `/api/investigations/{id}` | Retrieve a specific investigation |
| DELETE | `/api/investigations/{id}` | Delete an investigation |
| GET | `/api/stats` | Retrieve investigation statistics |
| GET | `/api/analytics` | Retrieve analytics data |
| GET | `/api/knowledge-base` | Retrieve knowledge base information |

---

## Retrieval Evaluation

TRACEBACK includes dedicated evaluation scripts for measuring retrieval quality, calibrating similarity thresholds, and validating the selected threshold.

### Retrieval Evaluation

| Metric | Result |
|---|---:|
| Total queries | 33 |
| Top-1 accuracy | 100% |
| Recall@3 | 100% |
| Irrelevant query rejection rate | 100% |
| Metadata validity | 100% |
| Average retrieval latency | 19.284 ms |
| Similarity threshold | 0.30 |

### Threshold Calibration

| Metric | Result |
|---|---:|
| Total queries | 40 |
| Relevant queries | 32 |
| Irrelevant queries | 8 |
| Top-3 expected document coverage | 100% |
| Minimum relevant score | 0.3424 |
| Maximum irrelevant score | 0.1585 |

### Threshold Validation

| Metric | Result |
|---|---:|
| Total queries | 24 |
| Relevant query acceptance | 100% |
| Unrelated query rejection | 100% |
| Top-1 accuracy | 93.75% |
| Average retrieval latency | 17.06 ms |
| Selected threshold | 0.30 |

**Evaluation note:** These results describe the project's recorded evaluation datasets. They should not be interpreted as guaranteed performance on arbitrary production logs.

Evaluation scripts and their JSON outputs are available in `docs/evaluation/`.

---

## Running Tests

Activate the Python virtual environment and execute:

```powershell
python -m pytest -q
```

Latest recorded test result:

**44 tests passed.**

---

## Sample Investigations

Example investigation responses are available in:

- `docs/examples/api_response.json`
- `docs/examples/unknown_response.json`

Sample input logs are available in `sample_logs/`.

These demonstrate both a recognised dependency error and an unknown error scenario.

---

## Current Limitations

- Retrieval quality depends on the coverage and quality of the local troubleshooting knowledge base.
- The embedding model may need to be downloaded before the first run.
- The current application uses SQLite for local investigation history.
- The redaction mechanism detects supported patterns; it should not be treated as a guarantee that every possible secret will be removed.
- Similarity scores and event correlations are supporting signals, not proof of root cause.

---

## Future Improvements

- Docker-based deployment.
- PostgreSQL support for persistent investigation history.
- Improved retrieval evaluation with larger and more diverse datasets.
- More advanced log-format detection.
- Asynchronous processing for larger log files.
- Authentication and role-based access control.
- Cloud deployment and CI/CD integration.
- Retrieval observability and performance monitoring.

---

## Screenshots

Screenshots of the application will be added here.

---

## Author

**Dikshitha**

Computer Science and Engineering | AI & Machine Learning

GitHub: https://github.com/Dikshitha18

---

*TRACEBACK — Turning application logs into structured, evidence-grounded investigations.*

### Main Dashboard
![TRACEBACK Dashboard](screenshots/dashboard.png)

### Investigation Results
![Investigation Results](screenshots/investigation.png)

### Failure Analysis
![Failure Analysis](screenshots/failure-analysis.png)

### Troubleshooting Recommendations
![Recommendations](screenshots/recommendations.png)