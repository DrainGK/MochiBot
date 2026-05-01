import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from mochi_state import MochiState


def test_default_values():
    state = MochiState()
    assert state.expression == "idle"
    assert state.is_listening is False
    assert state.is_thinking is False
    assert state.is_speaking is False
    assert state.current_user_text == ""
    assert state.current_bot_text == ""
    assert state.current_audio_path is None
    assert state.last_error is None


def test_can_update_expression():
    state = MochiState()
    state.expression = "happy"
    assert state.expression == "happy"


def test_can_set_listening_thinking_speaking_flags():
    state = MochiState()
    state.is_listening = True
    state.is_thinking = True
    state.is_speaking = True
    assert state.is_listening is True
    assert state.is_thinking is True
    assert state.is_speaking is True


def test_can_set_text_fields():
    state = MochiState()
    state.current_user_text = "Hello MochatBot"
    state.current_bot_text = "Me hear human. Beep."
    assert state.current_user_text == "Hello MochatBot"
    assert state.current_bot_text == "Me hear human. Beep."


def test_can_set_audio_path_and_clear_it():
    state = MochiState()
    state.current_audio_path = "/tmp/audio_42.mp3"
    assert state.current_audio_path == "/tmp/audio_42.mp3"
    state.current_audio_path = None
    assert state.current_audio_path is None


def test_can_set_error_and_clear_it():
    state = MochiState()
    state.last_error = "TTS provider unreachable"
    assert state.last_error == "TTS provider unreachable"
    state.last_error = None
    assert state.last_error is None


def test_two_instances_are_independent():
    a = MochiState()
    b = MochiState()
    a.expression = "happy"
    a.is_speaking = True
    assert b.expression == "idle"
    assert b.is_speaking is False


def test_is_a_dataclass():
    # MochiState should be a dataclass so it serializes / repr's nicely
    # and so equality works between instances with the same values.
    a = MochiState(expression="happy", is_speaking=True)
    b = MochiState(expression="happy", is_speaking=True)
    assert a == b
