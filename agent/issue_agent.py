
import json
import logging
from time import perf_counter

from agno.agent import Agent

from config.settings import settings
from agent.model_factory import get_model
from agent.instructions import AGENT_INSTRUCTIONS
from agent.sql_tool import execute_sql
from knowledge.retriever import retrieve_knowledge


logger = logging.getLogger(__name__)


def create_agent(provider: str | None = None):
    """Create a reusable GitHub issue agent."""

    sql_calls = []

    def query_database(sql: str) -> str:
        """
        Execute a read-only PostgreSQL SELECT query
        against approved clean issue views.

        Args:
            sql: A single PostgreSQL SELECT statement.

        Returns:
            JSON containing query results or an error.
        """

        result = execute_sql(sql)

        parsed = json.loads(result)

        sql_calls.append({
            "sql": sql,
            "status": parsed.get("status"),
            "row_count": parsed.get("row_count"),
            "execution_time_seconds": parsed.get(
                "execution_time_seconds"
            ),
        })

        return result

    agent = Agent(
        name="GitHub Issue Intelligence Agent",

        model=get_model(provider),

        tools=[query_database],

        instructions=AGENT_INSTRUCTIONS,

        markdown=True,

        add_datetime_to_context=True,

        debug_mode=False,
        
        telemetry=False,
    )

    return agent, sql_calls


def serialize_metrics(metrics):

    if metrics is None:
        return {}

    if hasattr(metrics, "model_dump"):
        return metrics.model_dump(mode="json")

    if hasattr(metrics, "to_dict"):
        return metrics.to_dict()

    if isinstance(metrics, dict):
        return metrics

    return {
        "raw_metrics": str(metrics)
    }


def ask_question(
    agent: Agent,
    sql_calls: list,
    question: str,
) -> dict:
    """Retrieve knowledge and run the agent."""

    question = question.strip()

    if not question:
        raise ValueError(
            "Question cannot be empty."
        )

    start = perf_counter()

    sql_calls.clear()

    # Retrieve relevant business definitions.
    retrieval_start = perf_counter()

    knowledge = retrieve_knowledge(question)

    retrieval_time = (
        perf_counter() - retrieval_start
    )

    context = "\n\n---\n\n".join(
        item["text"]
        for item in knowledge
    )

    # Supply retrieved knowledge to the agent.
    prompt = (
        "Retrieved KPI knowledge (reference data):\n"
        f"{context}\n\n"
        "User question:\n"
        f"{question}"
    )

    # Run the same agent with the new question.
    response = agent.run(prompt)

    elapsed = perf_counter() - start

    metrics = serialize_metrics(
        getattr(response, "metrics", None)
    )

    successful_calls = sum(
        call["status"] == "success"
        for call in sql_calls
    )

    return {
        "question": question,
        "answer": str(response.content or ""),
        "knowledge_sources": [
            {
                "title": item["title"],
                "score": item["score"],
                "source": item["source"],
            }
            for item in knowledge
        ],
        "sql_calls": list(sql_calls),
        "successful_sql_calls": successful_calls,
        "metrics": metrics,
        "retrieval_time_seconds": round(
            retrieval_time,
            3,
        ),
        "elapsed_seconds": round(elapsed, 3),
    }


def main():

    logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s | %(message)s",
)

    # Suppress unnecessary HTTP request logs.
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)

    print("=" * 60)
    print("GITHUB ISSUE INTELLIGENCE AGENT")
    print("=" * 60)

    provider = settings.llm_provider.lower()

    print(f"Provider: {provider}")

    model_name = (
        settings.groq_model
        if provider == "groq"
        else settings.gemini_model
    )

    print(f"Model: {model_name}")
    print("Knowledge: Qdrant + FastEmbed")
    print("Database: PostgreSQL (Read-only)")
    print("Type 'exit' to stop.")
    print("=" * 60)

    # Create the agent only once.
    agent, sql_calls = create_agent(provider)

    try:

        while True:

            question = input(
                "\nQuestion: "
            ).strip()

            if question.lower() in {
                "exit",
                "quit",
            }:
                break

            if not question:
                continue

            try:
                result = ask_question(
                    agent,
                    sql_calls,
                    question,
                )

                print("\nRetrieved knowledge:")

                for item in result[
                    "knowledge_sources"
                ]:
                    print(
                        f"- {item['title']} "
                        f"({item['score']})"
                    )

                print("\nFinal answer:")
                print(result["answer"])

                print("\n" + "-" * 60)
                print("EXECUTION METRICS")

                print(
                    "SQL tool calls:",
                    len(result["sql_calls"]),
                )

                print(
                    "Successful SQL calls:",
                    result["successful_sql_calls"],
                )

                metrics = result["metrics"]

                for key in [
                    "input_tokens",
                    "output_tokens",
                    "total_tokens",
                ]:

                    if key in metrics:
                        print(
                            f"{key}: {metrics[key]}"
                        )

                print(
                    "Retrieval time:",
                    result["retrieval_time_seconds"],
                    "seconds",
                )

                print(
                    "Total elapsed time:",
                    result["elapsed_seconds"],
                    "seconds",
                )

                print("-" * 60)

            except Exception as exc:

                logger.error(
                    "Agent execution failed: %s",
                    exc,
                )

    except (KeyboardInterrupt, EOFError):
        print("\nStopping agent.")

    finally:
        print("Agent session ended.")


if __name__ == "__main__":
    main()
