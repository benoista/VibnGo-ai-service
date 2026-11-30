import pytest
from typing import get_args
from src.chat.prompts import LANGUAGE_NAMES, SUMMARY_HEADER, SYSTEM_PROMPT, build_messages, build_system_prompt
from src.chat.schemas import ChatRequest, Language


def test_system_prompt_without_summary():
    assert build_system_prompt(None, "fr") == f"{SYSTEM_PROMPT}\n\nReply in French."
    assert build_system_prompt("", "en") == f"{SYSTEM_PROMPT}\n\nReply in English."


def test_system_prompt_with_summary_puts_language_last():
    assert build_system_prompt("Préfère la mer.", "fr") == (
        f"{SYSTEM_PROMPT}\n\n{SUMMARY_HEADER}\nPréfère la mer.\n\nReply in French."
    )


def test_every_language_has_a_name():
    assert set(LANGUAGE_NAMES) == set(get_args(Language))


@pytest.mark.parametrize("topic", ["prices", "schedules", "weather forecasts", "event dates"])
def test_system_prompt_forbids_real_time_facts(topic):
    assert topic in SYSTEM_PROMPT


def test_system_prompt_names_vibngo():
    assert "VibnGo" in SYSTEM_PROMPT


def test_build_messages_with_empty_history():
    request = ChatRequest(message="Bonjour")

    assert build_messages(request) == [
        {"role": "system", "content": f"{SYSTEM_PROMPT}\n\nReply in French."},
        {"role": "user", "content": "Bonjour"},
    ]


def test_build_messages_keeps_order_and_truncates_oldest():
    history = [{"role": "user" if index % 2 == 0 else "assistant", "content": f"m{index}"} for index in range(22)]
    request = ChatRequest(message="Bonjour", history=history)

    messages = build_messages(request)

    assert [message["content"] for message in messages[1:-1]] == [f"m{index}" for index in range(2, 22)]


def test_build_messages_has_single_system_message():
    request = ChatRequest(message="Bonjour", summary="Préfère la mer.", history=[{"role": "user", "content": "Salut"}])

    roles = [message["role"] for message in build_messages(request)]

    assert roles.count("system") == 1
    assert roles[0] == "system"
