
import json
import logging

from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter

from agent.issue_agent import (
    create_agent,
    ask_question,
)

from config.settings import settings

from backend.services.quality_service import (
    require_quality_pass,
)

from evaluation.evaluator import (
    get_expected_answer,
    check_numeric_accuracy,
    build_expected_text,
    evaluate_semantics,
)


BASE_DIR = Path(__file__).resolve().parent

QUESTIONS_FILE = BASE_DIR / "questions.json"

RESULTS_DIR = BASE_DIR / "results"

SEMANTIC_PASS_SCORE = 8.0


def utc_now():

    return datetime.now(timezone.utc)


def run_evaluation():

    require_quality_pass()

    started_at = utc_now()

    start = perf_counter()

    questions = json.loads(
        QUESTIONS_FILE.read_text(
            encoding="utf-8"
        )
    )

    print("=" * 65)
    print("GITHUB ISSUE INTELLIGENCE - AGENT EVALUATION")
    print("=" * 65)

    print(f"Provider: {settings.llm_provider}")
    print(f"Questions: {len(questions)}")
    print(f"Started: {started_at.isoformat()}")

    # Calculate reference answers independently.
    expected_answers = {
        question["id"]: get_expected_answer(
            question["expected_sql"]
        )
        for question in questions
    }

    # Create the data agent once.
    agent, sql_calls = create_agent()

    results = []

    for question in questions:

        question_id = question["id"]

        expected = expected_answers[
            question_id
        ]

        print("\n" + "-" * 65)

        print(
            f"{question_id} | "
            f"{question['question']}"
        )

        row = {
            "id": question_id,
            "question": question["question"],
            "metric": question["metric"],
            "unit": question["unit"],
            "expected_answer": expected,
            "actual_answer": None,
            "numeric_pass": False,
            "grounding_pass": False,
            "semantic_score": None,
            "semantic_pass": False,
            "passed": False,
            "sql_calls": [],
            "input_tokens": None,
            "output_tokens": None,
            "total_tokens": None,
            "elapsed_seconds": None,
            "error": None,
        }

        try:

            response = ask_question(
                agent,
                sql_calls,
                question["question"],
            )

            answer = response["answer"]

            metrics = response.get(
                "metrics",
                {},
            )

            row["actual_answer"] = answer

            row["sql_calls"] = response[
                "sql_calls"
            ]

            row["input_tokens"] = metrics.get(
                "input_tokens"
            )

            row["output_tokens"] = metrics.get(
                "output_tokens"
            )

            row["total_tokens"] = metrics.get(
                "total_tokens"
            )

            row["elapsed_seconds"] = response[
                "elapsed_seconds"
            ]

            row["numeric_pass"] = (
                check_numeric_accuracy(
                    answer,
                    expected,
                )
            )

            row["grounding_pass"] = (
                response[
                    "successful_sql_calls"
                ] > 0
            )

            expected_text = build_expected_text(
                question,
                expected,
            )

            row["semantic_score"] = (
                evaluate_semantics(
                    question["question"],
                    answer,
                    expected_text,
                )
            )

            row["semantic_pass"] = (
                row["semantic_score"]
                >= SEMANTIC_PASS_SCORE
            )

            row["passed"] = all([
                row["numeric_pass"],
                row["grounding_pass"],
                row["semantic_pass"],
            ])

        except Exception as exc:

            logging.exception(
                "Evaluation failed for %s",
                question_id,
            )

            row["error"] = type(exc).__name__

        results.append(row)

        print(
            f"Expected: {expected}"
        )

        print(
            f"Actual: {row['actual_answer']}"
        )

        print(
            f"Numeric check: {row['numeric_pass']}"
        )

        print(
            f"SQL grounding: {row['grounding_pass']}"
        )

        print(
            f"Semantic score: {row['semantic_score']}"
        )

        print(
            f"Result: "
            f"{'PASS' if row['passed'] else 'FAIL'}"
        )

    # Detect changes to reference answers
    # during the evaluation run.
    final_expected_answers = {
        question["id"]: get_expected_answer(
            question["expected_sql"]
        )
        for question in questions
    }

    snapshot_consistent = (
        expected_answers
        == final_expected_answers
        and started_at.date()
        == utc_now().date()
    )

    total = len(results)

    passed = sum(
        row["passed"]
        for row in results
    )

    failed = total - passed

    token_values = [
        row["total_tokens"]
        for row in results
        if row["total_tokens"] is not None
    ]

    latency_values = [
        row["elapsed_seconds"]
        for row in results
        if row["elapsed_seconds"] is not None
    ]

    report = {
        "status": (
            "completed"
            if snapshot_consistent
            else "invalidated"
        ),

        "repository": (
            f"{settings.github_owner}/"
            f"{settings.github_repo}"
        ),

        "provider": settings.llm_provider,

        "model": (
            settings.groq_model
            if settings.llm_provider == "groq"
            else settings.gemini_model
        ),

        "started_at": started_at.isoformat(),

        "completed_at": utc_now().isoformat(),

        "snapshot_consistent": (
            snapshot_consistent
        ),

        "total_questions": total,

        "passed_questions": passed,

        "failed_questions": failed,

        "accuracy_pct": (
            round(100 * passed / total, 2)
            if total and snapshot_consistent
            else None
        ),

        "semantic_pass_threshold": (
            SEMANTIC_PASS_SCORE
        ),

        "total_agent_tokens": (
            sum(token_values)
            if token_values
            else None
        ),

        "token_measurement_count": (
            len(token_values)
        ),

        "average_agent_latency_seconds": (
            round(
                sum(latency_values)
                / len(latency_values),
                3,
            )
            if latency_values
            else None
        ),

        "elapsed_seconds": round(
            perf_counter() - start,
            3,
        ),

        "results": results,
    }

    RESULTS_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    timestamp = started_at.strftime(
        "%Y%m%dT%H%M%S%fZ"
    )

    output_file = (
        RESULTS_DIR
        / f"evaluation_{timestamp}.json"
    )

    content = json.dumps(
        report,
        indent=2,
        default=str,
        ensure_ascii=False,
    )

    output_file.write_text(
        content,
        encoding="utf-8",
    )

    # Atomically publish the latest report.
    latest_file = RESULTS_DIR / "latest.json"

    temp_file = RESULTS_DIR / "latest.tmp"

    temp_file.write_text(
        content,
        encoding="utf-8",
    )

    temp_file.replace(latest_file)

    print("\n" + "=" * 65)
    print("FINAL EVALUATION REPORT")
    print("=" * 65)

    print(f"Total questions: {total}")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print(f"Accuracy: {report['accuracy_pct']}%")
    print(f"Agent tokens: {report['total_agent_tokens']}")
    print(f"Elapsed: {report['elapsed_seconds']}s")
    print(f"Report: {output_file}")

    if not snapshot_consistent:

        print(
            "WARNING: Reference answers or UTC date "
            "changed during evaluation. "
            "Rerun the evaluation."
        )

    return report


if __name__ == "__main__":

    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s | %(message)s",
    )

    logging.getLogger("httpx").setLevel(
        logging.WARNING
    )

    logging.getLogger("httpcore").setLevel(
        logging.WARNING
    )

    run_evaluation()
