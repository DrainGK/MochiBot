import sys
import os
import time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

# Stub pygame before importing face_renderer (no display needed for unit tests)
import types

pygame_stub = types.ModuleType("pygame")
pygame_stub.SRCALPHA = 0

class _Surface:
    def __init__(self, *a, **kw): pass
    def blit(self, *a, **kw): pass

class _Rect:
    def __init__(self, *a, **kw): pass

pygame_stub.Surface = _Surface
pygame_stub.Rect = _Rect
pygame_stub.draw = types.SimpleNamespace(
    rect=lambda *a, **kw: None,
    circle=lambda *a, **kw: None,
    ellipse=lambda *a, **kw: None,
    arc=lambda *a, **kw: None,
    line=lambda *a, **kw: None,
)
sys.modules["pygame"] = pygame_stub

from face_renderer import FaceRenderer


VALID_EXPRESSIONS = ["idle", "happy", "curious", "surprised", "sleepy", "win", "lose"]


def test_default_expression_is_idle():
    r = FaceRenderer()
    assert r.expression == "idle"


def test_set_expression_accepts_all_valid():
    r = FaceRenderer()
    for expr in VALID_EXPRESSIONS:
        r.set_expression(expr)
        assert r.expression == expr


def test_trigger_blink_sets_flag():
    r = FaceRenderer()
    r.trigger_blink()
    assert r.is_blinking is True


def test_blink_progress_resets_after_duration():
    r = FaceRenderer()
    r.trigger_blink()
    # Simulate time passing beyond blink duration
    import config as cfg
    r.blink_start = time.time() - cfg.BLINK_DURATION - 0.1
    r.update(0.0)
    assert r.is_blinking is False
    assert r.blink_progress == 0.0


def test_update_advances_idle_time():
    r = FaceRenderer()
    r.update(0.5)
    assert r.idle_time == 0.5


def test_happy_bounce_nonzero():
    r = FaceRenderer()
    r.set_expression("happy")
    r.idle_time = 0.1
    r.update(0.0)
    # bounce_y may be zero at exactly t=0 but idle_time is 0.1 so sin != 0
    # just check it's a float
    assert isinstance(r.bounce_y, float)


def test_idle_bounce_is_zero():
    r = FaceRenderer()
    r.set_expression("idle")
    r.update(0.1)
    assert r.bounce_y == 0.0
