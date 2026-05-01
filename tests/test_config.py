import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import config as cfg


def test_screen_dimensions():
    assert cfg.SCREEN_WIDTH == 1920
    assert cfg.SCREEN_HEIGHT == 1080
    assert cfg.FPS == 60


def test_colors_are_rgb_tuples():
    for name in ("BACKGROUND_COLOR", "FACE_COLOR", "EYE_WHITE", "EYE_PUPIL", "MOUTH_COLOR"):
        color = getattr(cfg, name)
        assert isinstance(color, tuple), f"{name} must be a tuple"
        assert len(color) == 3, f"{name} must have 3 components"
        for v in color:
            assert 0 <= v <= 255, f"{name} component {v} out of range"


def test_face_dimensions_positive():
    assert cfg.FACE_W > 0
    assert cfg.FACE_H > 0
    assert cfg.EYE_R > 0


def test_blink_timing():
    assert cfg.BLINK_MIN > 0
    assert cfg.BLINK_MAX > cfg.BLINK_MIN
    assert cfg.BLINK_DURATION > 0


def test_v2_debug_overlay_defaults_on():
    assert cfg.MOCHI_DEBUG_OVERLAY is True
