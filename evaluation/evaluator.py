
import re

from decimal import Decimal

from agno.agent import Agent
from agno.eval.accuracy import AccuracyEval

from agent.model_factory import get_model
from database.connection import get_readonly_connection


def get_expected_answer(sql: str):

    with get_readonly_connection() as conn:

        with conn.cursor() as cur:

            cur.execute(sql)

            row = cur.fetchone()

    if row is None:

        raise RuntimeError(
            "Reference SQL returned no result."
        )

    return row[0]


def extract_numbers(answer: str) -> list[Decimal]:

    pattern = (
        r"(?<![\w.])"
        r"[-+]?"
        r"(?:\d{1,3}(?:,\d{3})+|\d+)"
        r"(?:\.\d+)?"
        r"(?![\w.])"
    )

    matches = re.findall(
        pattern,
        answer,
    )

    return [
        Decimal(value.replace(",", ""))
        for value in matches
    ]


def check_numeric_accuracy(
    answer: str,
    expected,
) -> bool:

    if expected is None:

        return bool(
            re.search(
                r"\b("
                r"not available|"
                r"unavailable|"
                r"undefined|"
                r"no median|"
                r"no closed issues|"
                r"cannot be calculated|"
                r"null|"
                r"n/a"
                r")\b",
                answer,
                flags=re.IGNORECASE,
            )
        )

    expected_number = Decimal(
        str(expected)
    )

    actual_numbers = extract_numbers(
        answer
    )

    return expected_number in actual_numbers


def build_expected_text(
    question: dict,
    expected,
) -> str:

    metric = question["metric"]

    unit = question["unit"]

    if expected is None:

        return (
            f"{metric} is unavailable or undefined. "
            "It must not be reported as zero."
        )

    return (
        f"The correct {metric} is "
        f"{expected} {unit} "
        "for the ingested dataset."
    )


def evaluate_semantics(
    question: str,
    actual_answer: str,
    expected_answer: str,
) -> float:

    # Replay the existing answer instead of
    # running the data agent a second time.
    class AnswerReplayAgent(Agent):

        def run(self, *args, **kwargs):

            from agno.run.agent import RunOutput

            return RunOutput(
                content=actual_answer
            )

    replay_agent = AnswerReplayAgent(
        model=get_model(),
        telemetry=False,
    )

    evaluation = AccuracyEval(
        name="GitHub Issue Answer Accuracy",
        agent=replay_agent,
        model=get_model(),
        input=question,
        expected_output=expected_answer,
    )

    result = evaluation.run(
        print_results=False
    )

    if result is None:

        raise RuntimeError(
            "Accuracy evaluation returned no result."
        )

    return float(result.avg_score)
