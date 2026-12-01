"""Measures intent classification on the real model.

Usage, from apps/ai-service with Ollama running:
    python -m evals.evaluate_intents [--runs N]
"""
import argparse
import asyncio
import json
import statistics
import time
from collections import Counter
from pathlib import Path
from dotenv import load_dotenv
from src.chat.config import get_settings
from src.chat.intents import INTENTS, classify
from src.chat.privacy import Masker
from src.chat.schemas import ChatRequest

CASES_PATH = Path(__file__).with_name("intent_cases.json")


def build_request(case: dict) -> ChatRequest:
    history = [{"role": "assistant", "content": case["previous_reply"]}] if "previous_reply" in case else []
    return ChatRequest(message=case["message"], history=history)


async def evaluate(runs: int) -> None:
    settings = get_settings()
    cases = json.loads(CASES_PATH.read_text())
    totals, successes, latencies, errors = Counter(), Counter(), [], []

    for _ in range(runs):
        for case in cases:
            start = time.perf_counter()
            intent = await classify(build_request(case), Masker(), settings)
            latencies.append(time.perf_counter() - start)
            totals[case["expected"]] += 1
            if intent == case["expected"]:
                successes[case["expected"]] += 1
            else:
                errors.append((case["message"], case["expected"], intent))

    print(f"Model: {settings.model}, {len(cases)} cases x {runs} run(s)\n")
    for intent in INTENTS:
        print(f"{intent:<20} {successes[intent]}/{totals[intent]}")
    total = sum(totals.values())
    print(f"{'total':<20} {sum(successes.values())}/{total} ({sum(successes.values()) / total:.0%})\n")

    latencies.sort()
    print(
        f"Latency: median {statistics.median(latencies):.2f}s, "
        f"p95 {latencies[int(0.95 * (len(latencies) - 1))]:.2f}s, max {latencies[-1]:.2f}s\n"
    )
    if errors:
        print("Errors:")
        for message, expected, intent in errors:
            print(f"- {message!r}: expected {expected}, got {intent}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--runs", type=int, default=1, help="number of passes over the cases")
    load_dotenv()
    asyncio.run(evaluate(parser.parse_args().runs))


if __name__ == "__main__":
    main()
