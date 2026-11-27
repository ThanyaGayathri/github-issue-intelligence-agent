# GitHub Issue Intelligence Agent

## 1. Project Overview

The GitHub Issue Intelligence Agent is an end-to-end data engineering and AI-powered analytics application that collects, processes and analyzes GitHub issue data.

The application enables users to monitor repository activity, understand issue resolution performance, explore issue records and ask natural-language questions about repository KPIs.

The project follows Enterprise GPT architectural principles, where deterministic SQL calculations provide factual results and the language model handles interpretation and explanation.

**Data source:** microsoft/vscode GitHub repository.

## 2. Project Objectives

- Implement incremental data ingestion using watermarks.
- Preserve source data in immutable NDJSON files.
- Build an idempotent PostgreSQL loading process.
- Create clean, typed and deduplicated issue records.
- Implement data quality validation.
- Calculate business KPIs using SQL.
- Build a knowledge-grounded AI agent.
- Restrict agent access to approved read-only database operations.
- Evaluate agent accuracy and execution performance.
- Provide an interactive analytics frontend.

## 3. Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python |
| Data source | GitHub REST API |
| Landing storage | NDJSON |
| Database | PostgreSQL |
| Database driver | Psycopg |
| Vector database | Qdrant |
| Embedding model | BAAI/bge-small-en-v1.5 |
| Agent framework | Agno |
| LLM providers | Groq and Gemini |
| SQL validation | SQLGlot |
| Backend | FastAPI |
| Frontend | Streamlit |
| Visualization | Plotly |
| Testing | Pytest |
| Infrastructure | Docker Compose |

## 4. System Architecture

```text
GitHub REST API
       |
Incremental Ingestion
       |
Immutable NDJSON Landing
       |
PostgreSQL Raw Layer
       |
Clean Layer
       |
Data Quality Validation
       |
SQL KPI Views
       |
Read-only SQL Tool + Qdrant Knowledge
       |
Agno Intelligence Agent
       |
FastAPI Backend
       |
Streamlit Frontend
```

## 5. Data Engineering Pipeline

### Incremental Ingestion

The ingestion process retrieves GitHub issues updated after the previously stored watermark.

It supports pagination, retry handling, rate-limit handling and pull request filtering.

The watermark advances only after successful landing-file creation.

### Landing Layer

Source records are stored as immutable NDJSON files in date-partitioned directories.

Each ingestion run creates a uniquely named file, preserving the original source payload.

### Raw Layer

The PostgreSQL raw layer stores source payloads as JSONB along with ingestion metadata.

A composite primary key consisting of file path and line number prevents duplicate loading of the same source file.

### Clean Layer

The clean layer exposes typed issue attributes and retains the latest version of each issue using SQL window functions.

### Data Quality

The pipeline validates:

1. Uniqueness of issue identifiers in the clean layer.
2. Consistency between distinct raw issue identifiers and clean records.
3. Valid issue creation and closure timestamps.

A failed quality check prevents normal downstream consumption through the quality-gated application paths.

## 6. KPI Definitions

| KPI | Calculation |
|---|---|
| Total Issues | Count of clean issue records |
| Open Issues | Count of records with open state |
| Closed Issues | Count of records with closed state |
| Closure Rate | Closed issues divided by total issues, multiplied by 100 |
| Daily Created Issues | Issues created on a given UTC date |
| Daily Closed Issues | Currently closed issues with valid closure timestamps on a given date |
| Daily Updated Issues | Issues whose latest update occurred on a given date |
| Median Resolution Time | Median duration between issue creation and closure |
| Weekly Closed Issues | Closed issue count for each completed UTC week |
| Weekly Performance | Last week's closure count compared with the eight-week median |

All numerical KPI calculations are executed in PostgreSQL.

The language model does not independently calculate business metrics.

## 7. Knowledge Layer

KPI definitions, formulas, terminology and interpretation guidelines are maintained in a Markdown knowledge document.

The document is embedded using FastEmbed and stored in Qdrant.

Relevant knowledge is retrieved for each user question and supplied to the agent as context.

## 8. Intelligence Agent

The Agno agent combines retrieved KPI knowledge with a guarded SQL tool.

Agent execution flow:

1. Receive the user question.
2. Retrieve relevant KPI definitions.
3. Generate a SQL query.
4. Validate the SQL query.
5. Execute it using a read-only database connection.
6. Generate an answer grounded in database results.

The model provider can be configured through environment variables.

## 9. Security

The application implements the following protections:

- Environment-based secret management.
- Dedicated read-only database credentials.
- SQL statement validation.
- Approved table and view allowlists.
- Rejection of destructive SQL statements.
- Rejection of multiple SQL statements.
- Query execution timeout.
- Maximum result-row limits.
- Data quality validation before supported analytical operations.

The local application is intended as a development and demonstration environment, not a production-hardened deployment.

## 10. Project Structure

```text
capstone/
├── agent/
├── backend/
├── config/
├── data/
│   └── landing/
├── database/
│   └── sql/
├── evaluation/
│   └── results/
├── evidence/
├── frontend/
│   └── views/
├── ingestion/
├── knowledge/
├── logs/
├── pipeline/
├── quality/
├── tests/
├── .env.example
├── .gitignore
├── compose.yaml
├── requirements.txt
├── README.md
└── TEST_LOG.md
```

## 11. Installation and Setup

### Create the Python environment

```bash
python3 -m venv .capstone
source .capstone/bin/activate
pip install -r requirements.txt
```

### Configure environment variables

```bash
cp .env.example .env
```

Configure the GitHub repository, database credentials, Qdrant connection and selected LLM provider.

Do not commit the `.env` file.

### Start infrastructure

```bash
docker compose up -d
docker compose ps
```

Initialize the PostgreSQL schemas, tables, views and read-only role using the SQL scripts in `database/sql/` in numerical order.

### Run the ingestion pipeline

```bash
python -m pipeline.run_pipeline
```

### Initialize the knowledge base

```bash
python -m knowledge.ingest_knowledge
```

### Start the backend

```bash
python -m uvicorn backend.main:app \
    --host 127.0.0.1 \
    --port 8000
```

### Start the frontend

```bash
python -m streamlit run frontend/app.py
```

Application URLs:

- Streamlit: http://localhost:8501
- FastAPI: http://localhost:8000
- API documentation: http://localhost:8000/docs

## 12. Frontend Features

### Dashboard

Displays repository KPIs, daily issue activity and weekly resolution trends.

### Ask Your Data

Allows users to ask natural-language questions and receive SQL-grounded answers.

### Data Explorer

Provides access to clean issue records for inspection and analysis.

### Pipeline & Quality

Allows users to trigger incremental ingestion, monitor pipeline execution and inspect data quality results.

### Evaluation

Displays agent evaluation results, numerical accuracy, SQL grounding, semantic scores, token consumption and response latency.

The evaluation controls are designed to support background execution and report reloading.

## 13. Evaluation Framework

The evaluation framework uses ten predefined questions with independently calculated SQL reference answers.

Each response is assessed using:

- Numerical accuracy.
- Successful SQL execution.
- Semantic accuracy.
- Token consumption.
- Response latency.

A question passes when its required numerical, grounding and semantic checks pass.

Evaluation reports are stored in JSON format under `evaluation/results/`.

Manual execution:

```bash
python -m evaluation.run_evaluation
```

## 14. Testing

Run the complete unit test suite:

```bash
python -m pytest tests/ -v
```

Tests cover GitHub API ingestion behavior and SQL guard validation.

Actual execution results and supporting evidence are maintained in `TEST_LOG.md`.

## 15. Known Limitations

- The initial ingestion uses a limited historical lookback.
- KPI results represent ingested records rather than the entire repository history.
- GitHub API rate limits can affect ingestion.
- Current-state issue records do not provide a complete history of closure and reopening events.
- Daily update counts represent latest update timestamps, not all update events.
- Weekly KPIs may have incomplete historical coverage.
- Agent responses depend on the selected model provider.
- Semantic evaluation is model-based and is not a guarantee of correctness.
- Background job status is maintained in memory for the local single-process deployment.

## 16. Future Enhancements

- Scheduled incremental ingestion.
- Persistent background job management.
- Historical issue-event ingestion.
- Support for multiple GitHub repositories.
- Authentication and role-based application access.
- Automated evaluation through CI.
- Cloud deployment and production monitoring.

## 17. Conclusion

The GitHub Issue Intelligence Agent demonstrates an end-to-end integration of data engineering, deterministic analytics, retrieval-augmented generation, guarded agent execution and interactive visualization.

The project separates data processing, KPI computation and language-model reasoning to improve reliability, maintainability and explainability.