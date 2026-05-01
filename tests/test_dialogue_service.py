import os
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from services.dialogue_service import (
    DEFAULT_FALLBACK_TEXT,
    EMPTY_INPUT_TEXT,
    EMPTY_OUTPUT_TEXT,
    DialogueService,
)


class FakeResponses:
    def __init__(self, output_text="Me happy beep.", error=None):
        self.output_text = output_text
        self.error = error
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        return SimpleNamespace(output_text=self.output_text)


class FakeClient:
    def __init__(self, output_text="Me happy beep.", error=None):
        self.responses = FakeResponses(output_text=output_text, error=error)


def prompt_path() -> Path:
    return Path("prompts/mochabot_system.txt")


def test_reply_calls_responses_api_with_prompt_and_model():
    client = FakeClient(output_text="Human funny. Me like.")
    service = DialogueService(
        client=client,
        model="test-model",
        prompt_path=prompt_path(),
    )

    assert service.reply("hello") == "Human funny. Me like."

    call = client.responses.calls[0]
    assert call["model"] == "test-model"
    assert call["instructions"].startswith("You are MochatBot.")
    assert call["input"] == "hello"
    assert call["max_output_tokens"] == 25
    assert call["temperature"] == 0.9


def test_empty_input_returns_fallback_without_calling_api():
    client = FakeClient()
    service = DialogueService(client=client, prompt_path=prompt_path())

    assert service.reply("   ") == EMPTY_INPUT_TEXT
    assert client.responses.calls == []


def test_exception_returns_safe_fallback():
    client = FakeClient(error=RuntimeError("network bonk"))
    service = DialogueService(client=client, prompt_path=prompt_path())

    assert service.reply("hello") == DEFAULT_FALLBACK_TEXT


def test_long_output_is_shortened_to_twelve_words():
    client = FakeClient(
        output_text="one two three four five six seven eight nine ten eleven twelve thirteen"
    )
    service = DialogueService(client=client, prompt_path=prompt_path())

    assert service.reply("hello") == "one two three four five six seven eight nine ten eleven twelve"


def test_newlines_are_flattened():
    client = FakeClient(output_text="Me think.\nBrain hot.")
    service = DialogueService(client=client, prompt_path=prompt_path())

    assert service.reply("hello") == "Me think. Brain hot."


def test_empty_model_output_returns_fallback_text():
    client = FakeClient(output_text="   ")
    service = DialogueService(client=client, prompt_path=prompt_path())

    assert service.reply("hello") == EMPTY_OUTPUT_TEXT
