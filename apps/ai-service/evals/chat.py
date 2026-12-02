"""Chats with the running /chat endpoint from the terminal, keeping the history and summary like the back does.

Usage, from apps/ai-service with the service running:
    python -m evals.chat [--url URL] [--language fr|en] [--profile CODE]

Commands: /reset clears the conversation, /quit exits.
"""
import argparse
import time
import httpx

DEFAULT_URL = "http://localhost:8000"
REQUEST_TIMEOUT = 180.0


def send(client: httpx.Client, url: str, body: dict) -> dict | None:
    start = time.perf_counter()
    try:
        response = client.post(f"{url}/chat", json=body, timeout=REQUEST_TIMEOUT)
    except httpx.HTTPError as error:
        print(f"[error] Service unreachable at {url}: {type(error).__name__}\n")
        return None
    duration = time.perf_counter() - start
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
    print(f"Assistant > {data['reply']}\n")
    return data


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--url", default=DEFAULT_URL, help=f"service URL (default: {DEFAULT_URL})")
    parser.add_argument("--language", default="fr", choices=["fr", "en"], help="reply language (default: fr)")
    parser.add_argument("--profile", help="traveler profile code, see GET /profiles")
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
            data = send(client, args.url, body)
            # Like the back, only a successful exchange goes into the history, without the summarized messages.
            if data is not None:
                history = history[data["summarized_messages"] :] + [
                    {"role": "user", "content": message},
                    {"role": "assistant", "content": data["reply"]},
                ]
                summary = data["summary"]


if __name__ == "__main__":
    main()
