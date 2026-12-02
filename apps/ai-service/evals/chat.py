"""Chats with the running /chat endpoint from the terminal, keeping the history and summary like the back does.

Usage, from apps/ai-service with the service running:
    python -m evals.chat [--url URL] [--language fr|en] [--profile CODE] [--debug] [--full-prompts]

--debug shows every model call of each turn, as sent to the model. The service must run with CHAT_DEBUG=true.

Commands: /reset clears the conversation, /quit exits.
"""
import argparse
import json
import textwrap
import time
import httpx
from src.chat.intents import CLASSIFICATION_PROMPT
from src.chat.preferences import EXAMPLES, PREFERENCES_PROMPT
from src.chat.prompts import SYSTEM_PROMPT
from src.chat.summary import SUMMARY_PROMPT

DEFAULT_URL = "http://localhost:8000"
REQUEST_TIMEOUT = 180.0

# Fixed prompt blocks, identical on every turn, shown by name unless --full-prompts is given.
FIXED_BLOCKS = {
    "SYSTEM_PROMPT": SYSTEM_PROMPT,
    "SUMMARY_PROMPT": SUMMARY_PROMPT,
    "CLASSIFICATION_PROMPT": CLASSIFICATION_PROMPT,
    "PREFERENCES_PROMPT": PREFERENCES_PROMPT,
    **{f"EXAMPLES[{language}]": examples for language, examples in EXAMPLES.items()},
}


def indent(text: str, prefix: str = "      ") -> str:
    return textwrap.indent(text, prefix)


def shorten_fixed_blocks(text: str) -> str:
    for name, block in FIXED_BLOCKS.items():
        text = text.replace(block, f"<{name}>")
    return text


def print_debug(debug: dict, full_prompts: bool) -> None:
    calls = debug["calls"]
    print(f"──── debug · {len(calls)} model call(s) ────")
    for number, call in enumerate(calls, start=1):
        status = f"error {call['error']}" if call["error"] else f"{call['duration_ms'] / 1000:.1f} s"
        if call.get("truncated"):
            status += " · TRUNCATED at num_predict, cut after the last sentence"
        print(f"  {number}. {call['kind']} · {status} · options {json.dumps(call['options'])}")
        messages = call["messages"]
        for index, message in enumerate(messages):
            content = message["content"] if full_prompts else shorten_fixed_blocks(message["content"])
            label = message["role"]
            if call["kind"] == "reply" and 0 < index < len(messages) - 1:
                label = f"history {index}/{len(messages) - 2} · {label}"
            print(f"    [{label}]")
            print(indent(content))
        if call["kind"] == "reply":
            print("    → reply shown below")
        elif call["output"] is not None:
            print("    → output")
            print(indent(call["output"]))
    print("────────────────────────────────")


def send(client: httpx.Client, url: str, body: dict, debug: bool, full_prompts: bool) -> dict | None:
    start = time.perf_counter()
    try:
        response = client.post(f"{url}/chat", json=body, timeout=REQUEST_TIMEOUT)
    except httpx.HTTPError as error:
        print(f"[error] Service unreachable at {url}: {type(error).__name__}\n")
        return None
    duration = time.perf_counter() - start
    if debug:
        if "debug" in response.json():
            print_debug(response.json()["debug"], full_prompts)
        else:
            print("[debug] No debug data: start the service with CHAT_DEBUG=true.")
    if response.status_code != 200:
        detail = response.json().get("detail")
        # Validation errors (422) come as a list of field errors.
        if isinstance(detail, list):
            detail = "; ".join(f"{'.'.join(map(str, item['loc'][1:]))}: {item['msg']}" for item in detail)
        print(f"[error {response.status_code} · {duration:.1f} s] {detail}\n")
        return None
    data = response.json()
    summarized = f" · {data['summarized_messages']} messages summarized" if data["summarized_messages"] else ""
    print(f"[{data['intent']} · {duration:.1f} s{summarized}]")
    if data["extracted_preferences"]:
        print(f"[preferences: {'; '.join(data['extracted_preferences'])}]")
    print(f"Assistant > {data['reply']}\n")
    return data


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--url", default=DEFAULT_URL, help=f"service URL (default: {DEFAULT_URL})")
    parser.add_argument("--language", default="fr", choices=["fr", "en"], help="reply language (default: fr)")
    parser.add_argument("--profile", help="traveler profile code, see GET /profiles")
    parser.add_argument("--debug", action="store_true", help="show every model call (service run with CHAT_DEBUG=true)")
    parser.add_argument("--full-prompts", action="store_true", help="with --debug, also print the fixed prompts in full")
    args = parser.parse_args()

    history: list[dict] = []
    summary: str | None = None
    print("Type your message. /reset clears the conversation, /quit exits.\n")
    with httpx.Client() as client:
        while True:
            try:
                message = input("You > ").strip()
            except (EOFError, KeyboardInterrupt):
                print()
                break
            if not message:
                continue
            if message == "/quit":
                break
            if message == "/reset":
                history.clear()
                summary = None
                print("[conversation cleared]\n")
                continue

            body = {"message": message, "history": history, "summary": summary, "language": args.language}
            if args.profile:
                body["traveler_profile_code"] = args.profile
            data = send(client, args.url, body, args.debug, args.full_prompts)
            # Like the back, only a successful exchange goes into the history, without the summarized messages.
            if data is not None:
                history = history[data["summarized_messages"] :] + [
                    {"role": "user", "content": message},
                    {"role": "assistant", "content": data["reply"]},
                ]
                summary = data["summary"]


if __name__ == "__main__":
    main()
