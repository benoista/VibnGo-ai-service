import logging
import re
import httpx
import pytest
from src.chat.schemas import MAX_SUMMARY_LENGTH, HistoryMessage
from src.chat.summary import (
    KEPT_MESSAGES,
    MAX_SUMMARIZED_MESSAGES,
    SUMMARY_OPTIONS,
    SUMMARY_PROMPT,
    count_messages_to_summarize,
)

EMAIL = "jean.dupont@gmail.com"
EMAIL_TOKEN = re.compile(r"\[email:[0-9a-f-]{36}\]")


def make_history(count: int, start: int = 0) -> list[dict]:
    return [
        {"role": "user" if index % 2 == 0 else "assistant", "content": f"message {index}"}
        for index in range(start, start + count)
    ]


@pytest.mark.parametrize(("length", "expected"), [(0, 0), (2, 0), (19, 0), (20, 0), (21, 11), (22, 12), (40, 30)])
def test_count_messages_to_summarize(length, expected):
    history = [HistoryMessage(**message) for message in make_history(length)]

    assert count_messages_to_summarize(history) == expected


def test_no_summary_up_to_ten_exchanges(client, fake_ollama):
    response = client.post("/chat", json={"message": "Et ensuite ?", "history": make_history(20)})

    assert fake_ollama.summary_requests == []
    assert response.json()["summary"] is None
    assert response.json()["summarized_messages"] == 0


def test_no_summary_echoes_previous_summary(client, fake_ollama):
    response = client.post(
        "/chat", json={"message": "Et ensuite ?", "history": make_history(4), "summary": "Préfère la mer."}
    )

    assert fake_ollama.summary_requests == []
    assert response.json()["summary"] == "Préfère la mer."
    assert response.json()["summarized_messages"] == 0


def test_summary_request_sent_to_ollama(client, fake_ollama):
    history = make_history(22)

    client.post("/chat", json={"message": "Et ensuite ?", "history": history, "language": "en"})

    [request] = fake_ollama.summary_requests
    assert request["url"].endswith("/api/chat")
    assert "format" not in request["json"]
    assert request["json"]["options"] == SUMMARY_OPTIONS
    transcript = "\n".join(
        f"{'User' if index % 2 == 0 else 'Assistant'}: message {index}" for index in range(22 - KEPT_MESSAGES)
    )
    assert request["json"]["messages"] == [
        {"role": "system", "content": f"{SUMMARY_PROMPT}\n\nWrite the summary in English."},
        {"role": "user", "content": f"New messages:\n{transcript}"},
    ]


def test_summary_includes_previous_summary(client, fake_ollama):
    client.post(
        "/chat", json={"message": "Et ensuite ?", "history": make_history(22), "summary": "Préfère la mer."}
    )

    [request] = fake_ollama.summary_requests
    assert request["json"]["messages"][0]["content"].endswith("Write the summary in French.")
    assert request["json"]["messages"][1]["content"].startswith("Previous notes:\nPréfère la mer.\n\nNew messages:\nUser: message 0")


def test_reply_uses_new_summary_and_last_five_exchanges(client, fake_ollama):
    fake_ollama.summary_contents = ["Préfère la mer, part de Lyon."]
    history = make_history(22)

    response = client.post(
        "/chat", json={"message": "Et ensuite ?", "history": history, "summary": "Ancien résumé."}
    )

    messages = fake_ollama.requests[0]["json"]["messages"]
    assert "Préfère la mer, part de Lyon." in messages[0]["content"]
    assert "Ancien résumé." not in messages[0]["content"]
    assert messages[1:-1] == history[-KEPT_MESSAGES:]
    assert messages[-1] == {"role": "user", "content": "Et ensuite ?"}
    assert response.status_code == 200
    assert response.json()["summary"] == "Préfère la mer, part de Lyon."
    assert response.json()["summarized_messages"] == 12


def test_two_summaries_in_a_row(client, fake_ollama):
    """Follows the caller: it drops the summarized messages and sends the summary back."""
    fake_ollama.summary_contents = ["Premier résumé.", "Second résumé."]
    history = make_history(22)

    first = client.post("/chat", json={"message": "message 22", "history": history}).json()
    assert first["summarized_messages"] == 12
    history = history[first["summarized_messages"] :] + [
        {"role": "user", "content": "message 22"},
        {"role": "assistant", "content": first["reply"]},
    ]
    assert len(history) == 12

    # The caller's history grows again up to the threshold before the next summary.
    for index in range(4):
        response = client.post("/chat", json={"message": "suite", "history": history, "summary": first["summary"]})
        assert response.json()["summarized_messages"] == 0
        assert response.json()["summary"] == "Premier résumé."
        history += [{"role": "user", "content": "suite"}, {"role": "assistant", "content": "réponse"}]
    assert len(history) == 20
    assert len(fake_ollama.summary_requests) == 1

    history += [{"role": "user", "content": "encore"}, {"role": "assistant", "content": "réponse"}]
    second = client.post("/chat", json={"message": "fin", "history": history, "summary": first["summary"]}).json()

    assert len(fake_ollama.summary_requests) == 2
    assert fake_ollama.summary_requests[1]["json"]["messages"][1]["content"].startswith(
        "Previous notes:\nPremier résumé.\n\nNew messages:\nUser: message 12"
    )
    assert second["summary"] == "Second résumé."
    assert second["summarized_messages"] == 12
    assert "Second résumé." in fake_ollama.requests[-1]["json"]["messages"][0]["content"]


@pytest.mark.parametrize(
    "failure",
    [
        {"summary_status": 500},
        {"summary_status": 404},
        {"summary_contents": ["   "]},
        {"summary_error": httpx.ReadTimeout},
    ],
)
def test_failed_summary_falls_back_to_last_ten_exchanges(client, fake_ollama, failure):
    for name, value in failure.items():
        setattr(fake_ollama, name, value)
    history = make_history(26)

    response = client.post(
        "/chat", json={"message": "Et ensuite ?", "history": history, "summary": "Préfère la mer."}
    )

    assert response.status_code == 200
    assert response.json()["reply"] == "Bonjour"
    assert response.json()["summary"] == "Préfère la mer."
    assert response.json()["summarized_messages"] == 0
    messages = fake_ollama.requests[0]["json"]["messages"]
    assert "Préfère la mer." in messages[0]["content"]
    assert messages[1:-1] == history[-20:]


def test_unreachable_ollama_during_summary_returns_503(client, fake_ollama):
    fake_ollama.summary_error = httpx.ConnectError

    response = client.post("/chat", json={"message": "Et ensuite ?", "history": make_history(22)})

    assert response.status_code == 503
    assert fake_ollama.requests == []


def test_summary_caps_messages_sent_to_ollama(client, fake_ollama):
    history = make_history(100)

    response = client.post("/chat", json={"message": "Et ensuite ?", "history": history})

    transcript = fake_ollama.summary_requests[0]["json"]["messages"][1]["content"]
    assert transcript.count("\n") == MAX_SUMMARIZED_MESSAGES
    assert "User: message 50\n" in transcript
    assert "message 49\n" not in transcript
    assert "message 90" not in transcript
    assert response.json()["summarized_messages"] == 90


def test_summary_is_truncated_to_accepted_length(client, fake_ollama):
    fake_ollama.summary_contents = ["mer " * MAX_SUMMARY_LENGTH]

    summary = client.post("/chat", json={"message": "Et ensuite ?", "history": make_history(22)}).json()["summary"]

    assert len(summary) <= MAX_SUMMARY_LENGTH
    response = client.post("/chat", json={"message": "Et ensuite ?", "summary": summary})
    assert response.status_code == 200


def test_summary_masks_personal_data_and_restores_it(client, fake_ollama):
    history = make_history(22)
    history[0]["content"] = f"Écris-moi à {EMAIL}"

    def summary_keeping_token(payload):
        # The model may keep the token it received.
        return f"Contact {EMAIL_TOKEN.search(payload['messages'][1]['content']).group()}."

    fake_ollama.summary_contents = [summary_keeping_token]

    response = client.post(
        "/chat", json={"message": "Et ensuite ?", "history": history, "summary": f"Contact : {EMAIL}"}
    )

    sent = fake_ollama.summary_requests[0]["json"]["messages"][1]["content"]
    assert EMAIL not in sent
    # Same token in the previous summary and in the transcript.
    assert len(EMAIL_TOKEN.findall(sent)) == 2
    assert len(set(EMAIL_TOKEN.findall(sent))) == 1
    assert EMAIL not in str(fake_ollama.requests)
    assert EMAIL not in str(fake_ollama.classification_requests)
    assert response.json()["summary"] == f"Contact {EMAIL}."


def test_summary_is_not_logged(client, fake_ollama, caplog):
    caplog.set_level(logging.DEBUG)
    fake_ollama.summary_contents = ["Préfère la mer, part de Lyon."]

    client.post("/chat", json={"message": "Et ensuite ?", "history": make_history(22)})

    logs = "\n".join(record.getMessage() for record in caplog.records)
    assert "Préfère la mer" not in logs
    assert "message 0" not in logs
    [log] = [record.getMessage() for record in caplog.records if record.name == "src.chat.router"]
    assert "summarized_messages=12" in log
