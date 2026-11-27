
from threading import Lock

from agent.issue_agent import (
    create_agent,
    ask_question,
)


_agent = None
_sql_calls = None

_agent_lock = Lock()


def chat_with_agent(question: str) -> dict:

    global _agent
    global _sql_calls

    # Prevent concurrent requests from sharing
    # and modifying the same SQL call list.
    with _agent_lock:

        if _agent is None:

            _agent, _sql_calls = create_agent()

        result = ask_question(
            _agent,
            _sql_calls,
            question,
        )

        return {
            "question": result["question"],

            "answer": result["answer"],

            "knowledge_sources": result[
                "knowledge_sources"
            ],

            "sql_call_count": len(
                result["sql_calls"]
            ),

            "successful_sql_calls": result[
                "successful_sql_calls"
            ],

            "metrics": result["metrics"],

            "retrieval_time_seconds": result[
                "retrieval_time_seconds"
            ],

            "elapsed_seconds": result[
                "elapsed_seconds"
            ],
        }
