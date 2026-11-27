# GitHub Issue Intelligence Agent — Test Log

## 1. Test Environment

| Component | Configuration |
|---|---|
| Operating system | Windows with WSL2 Ubuntu |
| Python | 3.14.4 |
| Virtual environment | .capstone |
| Repository | microsoft/vscode |
| PostgreSQL database | github_capstone_db |
| PostgreSQL host port | 5545 |
| Qdrant host port | 6335 |
| Backend port | 8000 |
| Frontend port | 8501 |
| Test framework | Pytest 9.2.0 |

## 2. Test Summary

| Test ID | Test Scenario | Status |
|---|---|---|
| T01 | GitHub API ingestion | PASS |
| T02 | Immutable NDJSON landing creation | PASS |
| T03 | Idempotent raw loading | PASS |
| T04 | Incremental watermark failure recovery | Pending evidence |
| T05 | Clean layer transformation | Pending evidence |
| T06 | Data quality validation | Pending evidence |
| T07 | Bad record detection | Pending evidence |
| T08 | Knowledge ingestion | PASS |
| T09 | Knowledge retrieval | PASS |
| T10 | SQL guard validation | PASS — 17/17 |
| T11 | GitHub API unit tests | PASS — 12/12 |
| T12 | SQL-grounded agent response | PASS |
| T13 | FastAPI endpoints | PASS — manually confirmed |
| T14 | Streamlit frontend | PASS — manually confirmed |
| T15 | Pipeline refresh from frontend | Pending final evidence |
| T16 | Agent evaluation | Pending final report |
| T17 | Background evaluation from frontend | Pending verification |

## 3. GitHub API Ingestion

**Objective:** Verify that issue records can be retrieved and stored in the landing layer.

**Observed result:**

- Repository: microsoft/vscode
- Records retrieved: 720
- Landing file: dt=2026-11-27/issues-20261127T041709389464Z.ndjson

**Status:** PASS

The recorded count represents the initial ingestion run and may change during subsequent incremental runs.

## 4. Idempotent Raw Loading

**Objective:** Verify that reprocessing the same landing file does not create duplicate raw records.

**Observed result:**

| Metric | Value |
|---|---:|
| Records read | 720 |
| New records inserted | 0 |
| Duplicate records skipped | 720 |

**Status:** PASS

The raw layer successfully prevented duplicate loading of the previously processed file.

## 5. Watermark Validation

**Objective:** Verify that the watermark advances only after successful landing-file creation.

**Expected behavior:**

- Successful ingestion advances the watermark.
- Failed ingestion does not advance the watermark.
- Previously landed records remain available for recovery.

**Actual result:** Pending failure-recovery evidence.

## 6. Data Quality Validation

The following checks must be verified:

| Check | Expected Result | Actual Result |
|---|---|---|
| Duplicate clean issue identifiers | 0 | Pending |
| Raw-to-clean identifier count mismatch | 0 | Pending |
| Invalid closure timestamps | 0 | Pending |

### Bad Record Injection

Inject a controlled invalid record with a closure timestamp earlier than its creation timestamp.

Expected behavior:

- The quality check detects the invalid record.
- The quality gate reports failure.
- The test record is rolled back or removed.
- Normal quality validation passes after cleanup.

Actual result: Pending evidence.

## 7. Knowledge Ingestion

**Objective:** Verify that KPI definitions are embedded and stored in Qdrant.

**Observed result:**

- Collection: github_kpi_knowledge
- Embedding dimension: 384
- Knowledge points: 20

**Status:** PASS

## 8. Knowledge Retrieval

**Question:** Which issues are active?

| Retrieved Knowledge | Similarity Score |
|---|---:|
| Open Issues | 0.6782 |
| Daily Created Issues | 0.6549 |
| Daily Updated Issues | 0.6478 |

The most relevant retrieved definition was Open Issues.

**Status:** PASS

## 9. SQL Guard Tests

**Objective:** Verify that approved analytical queries are allowed and unsafe queries are rejected.

| Category | Passed |
|---|---:|
| Valid analytical queries | 5 |
| Forbidden queries | 12 |
| Total | 17 |

Observed execution result:

```text
17 passed in 0.57s
```

The guard rejected destructive statements, unauthorized tables, multiple statements, restricted functions and locking queries.

**Status:** PASS

## 10. GitHub API Unit Tests

**Objective:** Verify the reliability of the GitHub API ingestion implementation using simulated HTTP requests and responses.

### Initial Failure

The initial test execution resulted in three GitHub API test failures.

**Root cause:** The existing `FakeSession.get()` method did not accept the `headers` keyword argument used by the updated ingestion implementation.

**Corrective action:** Replaced the outdated test doubles with `unittest.mock` sessions and realistic `requests.Response` objects. Expanded the test coverage from 3 to 12 test cases.

### Final Test Results

| Test Case | Status |
|---|---|
| Multiple-page fetching | PASS |
| Retry on server error (HTTP 500) | PASS |
| Retry on rate limit (HTTP 429) | PASS |
| Pull request filtering | PASS |
| Empty API response handling | PASS |
| Request parameter validation | PASS |
| Authentication headers | PASS |
| Unauthenticated requests | PASS |
| Connection error recovery | PASS |
| Request timeout recovery | PASS |
| Retry exhaustion handling | PASS |
| Excessively long rate-limit wait handling | PASS |

**Observed execution result:**

```text
12 passed in 1.25s
```

### Combined Unit Test Results

| Test Category | Total | Passed | Failed |
|---|---:|---:|---:|
| GitHub API | 12 | 12 | 0 |
| SQL Guard | 17 | 17 | 0 |
| Total | 29 | 29 | 0 |

**Final execution result:**

```text
29 passed in 1.44s
```

**Unit test pass rate:** 100%

**Evidence:** `evidence/10_pytest_results.txt`

**Final Status:** PASS

All GitHub API and SQL guard unit tests completed successfully. The ingestion tests verified pagination, retry mechanisms, rate-limit handling, authentication, request parameters and failure handling without making actual external API calls.


## 11. Agent SQL Grounding

**Question:** How many open issues?

Executed SQL:

```sql
SELECT open_issues
FROM clean.issue_kpi_summary;
```

Observed result: 508 open issues.

| Execution Metric | Value |
|---|---:|
| Input tokens | 4285 |
| Output tokens | 107 |
| Total tokens | 4392 |
| SQL execution time | 0.085 seconds |
| Total response time | 1.46 seconds |

**Status:** PASS

These values were recorded during an earlier execution and are not expected to remain constant after data refresh.

## 12. Backend Validation

Verify the following API operations:

- Health endpoint.
- KPI summary retrieval.
- Daily and weekly KPI retrieval.
- Issue record retrieval.
- Agent chat.
- Pipeline execution and status.
- Data quality results.
- Evaluation report retrieval.
- Background evaluation execution and status.

Core backend functionality was manually confirmed. Final endpoint evidence should be attached.

## 13. Frontend Validation

| Page | Expected Functionality |
|---|---|
| Dashboard | Display repository KPIs and charts |
| Ask Your Data | Display grounded agent responses |
| Data Explorer | Display clean issue records |
| Pipeline & Quality | Trigger ingestion and monitor quality |
| Evaluation | Display evaluation metrics and evidence |

Core frontend functionality was manually confirmed.

Final screenshots and background evaluation execution evidence remain to be collected.

## 14. Agent Evaluation

The evaluation suite contains ten predefined questions.

| Metric | Actual Result |
|---|---|
| Total questions | 10 configured |
| Passed questions | Pass |
| Failed questions | 0 |
| Accuracy percentage | 100% |
| Total agent tokens | 40499 |
| Average response latency | 19.10s |
| Evaluation duration | 227.28s |
| Model provider | openai/gpt-oss-120b |

The final values must be copied from the generated evaluation report.

## 15. Evidence

Supporting screenshots, test logs and evaluation reports are stored in the logs and evidence directory.

## 16. Final Acceptance Criteria

- Incremental ingestion works successfully.
- Repeated raw loading does not create duplicates.
- Watermark failure handling is verified.
- Data quality checks pass.
- Invalid records are detected.
- SQL guard tests pass.
- GitHub API unit tests pass.
- Agent responses are grounded in SQL results.
- Frontend refresh and evaluation features work.
- Evaluation results are recorded.
- Documentation and setup instructions are complete.

## 17. Final Status

Core application development is complete.

All 29 unit tests passed successfully, achieving a 100% unit test pass rate.

- GitHub API unit tests: 12/12 passed.
- SQL guard unit tests: 17/17 passed.
- Total failed tests: 0.
- Total test execution time: 1.44 seconds.

The complete unit test execution evidence is available in `evidence/10_pytest_results.txt`.

Final project acceptance is pending the remaining integration validation, agent evaluation evidence and documentation review.