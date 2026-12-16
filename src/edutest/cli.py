from edutest.core.runner import run_check, summarize


def main():
    results = [
        run_check(
            "CORE-001",
            "Núcleo executa uma verificação",
            lambda: True
        )
    ]

    for result in results:
        print(
            f"{result.status.value:8} "
            f"{result.test_id} — {result.name}"
        )

    print("Resumo:", summarize(results))


if __name__ == "__main__":
    main()
