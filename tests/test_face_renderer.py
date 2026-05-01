"""Unit tests for FaceRenderer (all heavy deps stubbed)."""
import sys, os, types, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

# -- Stub pygame --
pygame_stub = types.ModuleType("pygame")
pygame_stub.SRCALPHA = 65536
class _Surface:
    def __init__(self, size=(100,100), *a, **kw):
        self._w, self._h = size if isinstance(size, tuple) else (100,100)
        self.blits = []
    def blit(self, *a, **kw):
        self.blits.append(a)
        return None
    def fill(self, *a, **kw): return None
    def copy(self): return _Surface((self._w, self._h))
    def set_alpha(self, *a): return None
    def get_size(self): return (self._w, self._h)
    def get_width(self): return self._w
    def get_height(self): return self._h
    def convert_alpha(self): return self
pygame_stub.Surface = _Surface
pygame_stub.image = types.SimpleNamespace(fromstring=lambda *a, **kw: _Surface())
pygame_stub.draw = types.SimpleNamespace(ellipse=lambda *a, **kw: None)
sys.modules["pygame"] = pygame_stub

# -- Stub cairosvg --
cairosvg_stub = types.ModuleType("cairosvg")
cairosvg_stub.svg2png = lambda **kw: b""
sys.modules["cairosvg"] = cairosvg_stub

# -- Stub PIL --
class _PILImg:
    def __init__(self, size=(100,100)): self.size = size
    def split(self): return [_PILImg()]*4
    def filter(self, *a): return self
    def paste(self, *a, **kw): return None
    def tobytes(self): return b"\x00"*40000
    def convert(self, *a): return self
    def point(self, fn): return self
pil_stub = types.ModuleType("PIL")
pil_image = types.ModuleType("PIL.Image")
pil_filter = types.ModuleType("PIL.ImageFilter")
pil_image.open = lambda *a, **kw: _PILImg()
pil_image.new = lambda mode, size, *a: _PILImg(size)
pil_image.merge = lambda mode, bands: _PILImg()
class _Blur:
    def __init__(self, radius=0): pass
pil_filter.GaussianBlur = _Blur
pil_stub.Image = pil_image
pil_stub.ImageFilter = pil_filter
sys.modules["PIL"] = pil_stub
sys.modules["PIL.Image"] = pil_image
sys.modules["PIL.ImageFilter"] = pil_filter
import PIL
PIL.Image = pil_image
PIL.ImageFilter = pil_filter

# -- Stub config --
cfg_stub = types.ModuleType("config")
cfg_stub.BLINK_MIN = 2.0; cfg_stub.BLINK_MAX = 5.5
cfg_stub.BLINK_DURATION = 0.13
cfg_stub.FACE_CX = 960; cfg_stub.FACE_CY = 540
cfg_stub.SCREEN_WIDTH = 1920; cfg_stub.SCREEN_HEIGHT = 1080
sys.modules["config"] = cfg_stub

import face_renderer as fr
from face_renderer import FaceRenderer

# -- Helper: patch _load_svg so __init__ never calls cairosvg/PIL --
def make_renderer():
    orig = fr._load_svg
    fr._load_svg = lambda *a, **kw: _Surface((100,100))
    r = FaceRenderer()
    fr._load_svg = orig
    return r

def tick(r, total_ms, step_ms=20):
    """Advance animation in step_ms increments for total_ms."""
    elapsed = 0.0
    while elapsed < total_ms:
        r._tick_anim(step_ms)
        elapsed += step_ms

# -- Tests --

def test_default_mode_is_normal():
    r = make_renderer()
    assert r._mode == 'normal'

def test_default_no_anim():
    r = make_renderer()
    assert r._anim_name is None

def test_set_expression_janken():
    r = make_renderer()
    r.set_expression('rock')
    assert r._mode == 'janken'
    assert r._expression == 'rock'

def test_set_expression_janken_then_normal():
    r = make_renderer()
    r.set_expression('rock')
    r.set_expression('idle')
    assert r._mode == 'normal'

def test_trigger_blink_sets_flag():
    r = make_renderer()
    r.trigger_blink()
    assert r._blinking is True

def test_trigger_blink_ignored_during_anim():
    r = make_renderer()
    r._start_anim('love')
    r.trigger_blink()
    assert r._blinking is False

def test_blink_advances_and_resets():
    r = make_renderer()
    r.trigger_blink()
    r.update(0.5)
    assert r._blinking is False
    assert r._blink_idx == 0

def test_love_anim_starts():
    r = make_renderer()
    r._start_anim('love')
    assert r._anim_name == 'love'
    assert len(r._eye_frames) == 5
    assert r._brow_frames == []
    assert r._anim_primary == 'eye'

def test_cool_anim_has_static_eyebrow():
    r = make_renderer()
    r._start_anim('cool')
    assert len(r._eye_frames) == 5
    assert len(r._brow_frames) == 1
    assert r._anim_primary == 'eye'

def test_cool_blink_uses_cool_eye_sequence():
    r = make_renderer()
    r._mind_state = 'cool'
    assert len(r._active_blink_surfs()) == 5
    assert r._active_blink_surfs()[0] is r._active_blink_surfs()[-1]

def test_cool_eyebrow_anim():
    r = make_renderer()
    r._start_anim('cool_eyebrow')
    assert len(r._eye_frames) == 1
    assert len(r._brow_frames) == 7
    assert r._anim_primary == 'brow'

def test_love_anim_completes():
    r = make_renderer()
    r._start_anim('love')
    # Includes 100ms holds, short dissolves, and the 200ms smart transition.
    r.update(1.0)
    assert r._anim_name is None

def test_cool_eyebrow_anim_completes():
    r = make_renderer()
    r._start_anim('cool_eyebrow')
    r.update(0.8)
    assert r._anim_name is None

def test_love_crossfade_activates():
    r = make_renderer()
    r._start_anim('love')
    # Advance into the 200ms transition from eye_3_2 to eye_4_2.
    tick(r, 520)
    assert r._in_cf is True

def test_janken_bounce_timer_increments():
    r = make_renderer()
    r.set_expression('paper')
    r.update(0.1)
    assert r._janken_bounce_timer > 0.0

def test_look_override_clears_after_return():
    r = make_renderer()
    r._look_override   = (1.0, time.time() - 2.0)
    r._override_look_x = 0.001
    r.update(0.5)
    assert r._look_override is None

def test_face_detected_starts_love():
    r = make_renderer()
    r.set_face_detected(True)
    assert r._anim_name == 'love'

def test_mind_scheduler_waits_for_face():
    r = make_renderer()
    r._next_mind_time = time.time() - 1.0
    r.update(0.016)
    assert r._anim_name is None
    assert r._mind_state == 'idle'
    assert r._look_override is None

def test_mind_change_schedules_after_minimum_plus_random_extra():
    r = make_renderer()
    orig = fr.random.uniform
    fr.random.uniform = lambda low, high: 5.0
    try:
        assert r._schedule_mind_change(100.0) == 135.0
        fr.random.uniform = lambda low, high: 60.0
        assert r._schedule_mind_change(100.0) == 190.0
    finally:
        fr.random.uniform = orig

def test_mind_scheduler_can_enter_cool_after_face_detection():
    r = make_renderer()
    r._face_detected = True
    r._next_mind_time = time.time() - 1.0
    orig = fr.random.choice
    fr.random.choice = lambda seq: 'cool' if 'cool' in seq else seq[0]
    try:
        r.update(0.016)
    finally:
        fr.random.choice = orig
    assert r._mind_state == 'cool'
    assert r._anim_name == 'cool'

def test_janken_draw_does_not_draw_mouth():
    r = make_renderer()
    calls = []
    r.set_expression('rock')
    r._draw_mouth = lambda *a, **kw: calls.append('mouth')
    r.draw(_Surface())
    assert calls == []

def test_cool_eye_assets_use_lower_glow():
    calls = []
    orig = fr._load_svg
    fr._load_svg = lambda fname, **kw: calls.append((fname, kw)) or _Surface()
    try:
        FaceRenderer()
    finally:
        fr._load_svg = orig

    cool_calls = [
        kw for fname, kw in calls
        if fname == 'eye_1_3.svg' and kw.get('opacity') == fr.COOL_EYE_GLOW_OPACITY
    ]
    assert cool_calls
    assert cool_calls[0]['blur_r'] == fr.COOL_EYE_GLOW_BLUR

def test_cool_eyebrow_x_is_independent_from_eye_tracking():
    r = make_renderer()
    r._mind_state = 'cool'
    r.eye_look_x = 1.0
    surface = _Surface()
    r.draw(surface)

    brow_pos = surface.blits[0][1]
    eye_pos = surface.blits[1][1]
    assert brow_pos[0] == 910
    assert eye_pos[0] == 1030


# ---------------------------------------------------------------------------
# Phase 4: V2 `talking` expression and mouth_open sine-wave fallback
# ---------------------------------------------------------------------------

def test_mouth_open_defaults_to_zero():
    r = make_renderer()
    assert r.mouth_open == 0.0


def test_set_expression_talking_does_not_crash():
    r = make_renderer()
    r.set_expression('talking')
    assert r._expression == 'talking'


def test_set_expression_talking_exits_janken_mode():
    r = make_renderer()
    r.set_expression('rock')
    assert r._mode == 'janken'
    r.set_expression('talking')
    assert r._mode == 'normal'


def test_talking_does_not_cancel_running_emotion_animation():
    r = make_renderer()
    r.set_expression('happy')
    assert r._anim_name == 'happy'
    r.set_expression('talking')
    # talking should leave the eye animation alone — only the mouth animates.
    assert r._anim_name == 'happy'


def test_talking_drives_mouth_open_into_unit_interval():
    r = make_renderer()
    r.set_expression('talking')
    # Advance enough phase to ensure we're past the initial 0.
    r.update(0.05)
    assert 0.0 <= r.mouth_open <= 1.0
    assert r.mouth_open > 0.0   # phase * 25 = 1.25 rad → sine is well past 0


def test_talking_mouth_open_changes_over_time():
    r = make_renderer()
    r.set_expression('talking')
    samples = []
    for _ in range(20):
        r.update(0.02)
        samples.append(r.mouth_open)
    # Sine wave at frequency 25 rad/s sampled every 20ms: must produce
    # at least three distinct values across 20 ticks.
    assert len(set(round(s, 3) for s in samples)) >= 3


def test_leaving_talking_resets_mouth_open():
    r = make_renderer()
    r.set_expression('talking')
    r.update(0.05)
    assert r.mouth_open > 0.0
    r.set_expression('idle')
    r.update(0.016)
    assert r.mouth_open == 0.0
    assert r._talk_phase == 0.0


def test_talking_cycles_mouth_surf_when_tts_is_not_driving():
    r = make_renderer()
    # Three distinct fake mouth surfaces; record which one is selected.
    r._mouth_surfs = [_Surface((10, 10)), _Surface((20, 20)), _Surface((30, 30))]
    r._mouth_surf  = r._mouth_surfs[0]
    r._talking     = False     # TTS lipsync flag NOT active
    r.set_expression('talking')

    seen = set()
    # Walk the sine wave for a full period and collect surface ids.
    for _ in range(100):
        r.update(0.02)
        seen.add(id(r._mouth_surf))
    assert len(seen) >= 2   # at least a couple of distinct frames


def test_talking_does_not_overwrite_mouth_surf_when_tts_is_driving():
    r = make_renderer()
    r._mouth_surfs = [_Surface((10, 10)), _Surface((20, 20)), _Surface((30, 30))]
    locked = r._mouth_surfs[1]
    r._mouth_surf  = locked
    r._talking     = True      # TTS lipsync IS driving frames
    r.set_expression('talking')

    for _ in range(20):
        r.update(0.02)
    # Real TTS lipsync wins: fallback never overwrote _mouth_surf.
    assert r._mouth_surf is locked


def test_blink_still_works_while_talking():
    r = make_renderer()
    r.set_expression('talking')
    r.trigger_blink()
    assert r._blinking is True
    r.update(0.5)
    assert r._blinking is False


def test_set_expression_talking_resets_phase():
    r = make_renderer()
    r.set_expression('talking')
    r.update(0.05)
    phase_before = r._talk_phase
    assert phase_before > 0.0
    r.set_expression('talking')   # called again
    assert r._talk_phase == 0.0


def test_talking_draws_animated_ellipse_when_tts_is_not_driving():
    r = make_renderer()
    r.set_expression('talking')
    r.update(0.05)

    calls = []
    orig_ellipse = fr.pygame.draw.ellipse
    fr.pygame.draw.ellipse = lambda *a, **kw: calls.append(a)
    try:
        r._draw_mouth(_Surface(), 960, 540, 0)
    finally:
        fr.pygame.draw.ellipse = orig_ellipse

    assert len(calls) == 1
    assert calls[0][1] == fr.GLOW_COLOR


def test_talking_blits_mouth_surface_when_tts_is_driving():
    r = make_renderer()
    r.set_expression('talking')
    r._talking = True
    surface = _Surface()

    r._draw_mouth(surface, 960, 540, 0)

    assert len(surface.blits) == 1
