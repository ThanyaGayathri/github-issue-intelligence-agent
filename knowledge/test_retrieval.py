
from time import perf_counter

from knowledge.retriever import retrieve_knowledge


def main():
    print("=" * 60)
    print("GITHUB KPI KNOWLEDGE RETRIEVAL")
    print("Type 'exit' to stop.")
    print("=" * 60)

    while True:
        question = input(
            "\nQuestion: "
        ).strip()

        if question.lower() in {"exit", "quit"}:
            break

        if not question:
            continue

        start = perf_counter()

        results = retrieve_knowledge(question)

        elapsed = perf_counter() - start

        print("-" * 60)
        print(f"Retrieved chunks: {len(results)}")

        for index, result in enumerate(
            results,
            start=1,
        ):
            print(
                f"{index}. {result['title']}"
            )

            print(
                f"   Score: {result['score']}"
            )

            print(
                f"   Source: {result['source']}"
            )

        print(
            f"Retrieval time: {elapsed:.2f} seconds"
        )

        print("-" * 60)


if __name__ == "__main__":
    main()
