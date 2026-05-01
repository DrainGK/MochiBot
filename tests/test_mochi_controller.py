import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from mochi_state import MochiState
from controllers.mochi_controller import MochiController


class FakeRenderer:
    """Captures every call so tests can assert on order and arguments."""

    def __init__(self):
        self.expression = None
        self.update_calls = []
        self.draw_calls = []
        self.blinks = 0

    def set_expression(self, expression):
        self.expression = expression

    def update(self, dt):
        self.update_calls.append(dt)

    def draw(self, surface):
        self.draw_calls.append(surface)

    def trigger_blink(self):
        self.blinks += 1


# ---------------------------------------------------------------------------
# _resolve_expression mapping
# ---------------------------------------------------------------------------

def test_default_state_resolves_to_idle():
    state = MochiState()
    controller = MochiController(state, FakeRenderer())
    assert controller._resolve_expression() == "idle"


def test_explicit_expression_overrides_default():
    state = MochiState(expression="happy")
    controller = MochiController(state, FakeRenderer())
    assert controller._resolve_expression() == "happy"


def test_is_listening_resolves_to_curious():
    state = MochiState(is_listening=True)
    controller = MochiController(state, FakeRenderer())
    assert controller._resolve_expression() == "curious"


def test_is_thinking_resolves_to_sleepy():
    state = MochiState(is_thinking=True)
    controller = MochiController(state, FakeRenderer())
    assert controller._resolve_expression() == "sleepy"


def test_is_speaking_resolves_to_talking():
    state = MochiState(is_speaking=True)
    controller = MochiController(state, FakeRenderer())
    assert controller._resolve_expression() == "talking"


def test_last_error_resolves_to_surprised():
    state = MochiState(last_error="TTS failed")
    controller = MochiController(state, FakeRenderer())
    assert controller._resolve_expression() == "surprised"


def test_priority_error_beats_speaking():
    state = MochiState(is_speaking=True, last_error="boom")
    controller = MochiController(state, FakeRenderer())
    assert controller._resolve_expression() == "surprised"


def test_priority_speaking_beats_thinking():
    state = MochiState(is_speaking=True, is_thinking=True)
    controller = MochiController(state, FakeRenderer())
    assert controller._resolve_expression() == "talking"


def test_priority_thinking_beats_listening():
    state = MochiState(is_thinking=True, is_listening=True)
    controller = MochiController(state, FakeRenderer())
    assert controller._resolve_expression() == "sleepy"


def test_priority_listening_beats_explicit_expression():
    state = MochiState(is_listening=True, expression="happy")
    controller = MochiController(state, FakeRenderer())
    assert controller._resolve_expression() == "curious"


def test_empty_expression_string_falls_back_to_idle():
    state = MochiState(expression="")
    controller = MochiController(state, FakeRenderer())
    assert controller._resolve_expression() == "idle"


# ---------------------------------------------------------------------------
# update / draw / trigger_blink delegation
# ---------------------------------------------------------------------------

def test_update_pushes_resolved_expression_and_ticks_renderer():
    state = MochiState(is_thinking=True)
    fake = FakeRenderer()
    controller = MochiController(state, fake)
    controller.update(0.016)
    assert fake.expression == "sleepy"
    assert fake.update_calls == [0.016]


def test_update_picks_up_state_changes_between_frames():
    state = MochiState()
    fake = FakeRenderer()
    controller = MochiController(state, fake)

    controller.update(0.016)
    assert fake.expression == "idle"

    state.is_listening = True
    controller.update(0.016)
    assert fake.expression == "curious"

    state.is_listening = False
    state.is_speaking = True
    controller.update(0.016)
    assert fake.expression == "talking"


def test_draw_delegates_to_renderer():
    fake = FakeRenderer()
    controller = MochiController(MochiState(), fake)
    surface_marker = object()
    controller.draw(surface_marker)
    assert fake.draw_calls == [surface_marker]


def test_trigger_blink_delegates_to_renderer():
    fake = FakeRenderer()
    controller = MochiController(MochiState(), fake)
    controller.trigger_blink()
    controller.trigger_blink()
    assert fake.blinks == 2


# ---------------------------------------------------------------------------
# Memoisation: set_expression should not be called every frame for the same
# resolved value (it would restart animated emotions in FaceRenderer).
# ---------------------------------------------------------------------------

class CountingRenderer(FakeRenderer):
    def __init__(self):
        super().__init__()
        self.set_expression_calls = []

    def set_expression(self, expression):
        super().set_expression(expression)
        self.set_expression_calls.append(expression)


def test_set_expression_only_called_on_change():
    fake = CountingRenderer()
    state = MochiState(expression="happy")
    controller = MochiController(state, fake)

    # 5 frames with no state change → only one set_expression call.
    for _ in range(5):
        controller.update(0.016)
    assert fake.set_expression_calls == ["happy"]


def test_set_expression_called_when_resolution_changes():
    fake = CountingRenderer()
    state = MochiState(expression="happy")
    controller = MochiController(state, fake)

    controller.update(0.016)
    state.is_thinking = True
    controller.update(0.016)
    state.is_thinking = False
    state.is_speaking = True
    controller.update(0.016)
    assert fake.set_expression_calls == ["happy", "sleepy", "talking"]


def test_renderer_update_called_every_frame_regardless_of_memoisation():
    fake = CountingRenderer()
    controller = MochiController(MochiState(expression="happy"), fake)
    for _ in range(4):
        controller.update(0.016)
    # set_expression deduped (1 call), but update() ticked every frame.
    assert len(fake.update_calls) == 4
    assert fake.set_expression_calls == ["happy"]
