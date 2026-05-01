# face_renderer.py -- MochiBot  (Phase 8 -- animations + alive face)

import os, time, random, math
from io import BytesIO

import pygame
from PIL import Image, ImageFilter
import cairosvg
import config as cfg

# Paths
SVG_DIR = os.path.join(os.path.dirname(__file__), "assets", "expressions", "face", "svg")

# Glow
GLOW_COLOR   = (0, 208, 255)
GLOW_BLUR    = 80
GLOW_OPACITY = 3
GLOW_MARGIN  = 160
SVG_SCALE    = 1.5
COOL_EYE_GLOW_BLUR    = 35
COOL_EYE_GLOW_OPACITY = 0.9

# Janken SVGs are large -- use a smaller render scale
JANKEN_SCALE   = 0.7
JANKEN_MARGIN  = 60
JANKEN_BLUR    = 20
JANKEN_OPACITY = 1.5

# Eye tracking
EYE_OFFSET_X = 120
EYE_OFFSET_Y = 60
MOUTH_FOLLOW_THRESHOLD = 20
MOUTH_FOLLOW_RATIO     = 0.25
TALK_FRAME_MS          = 75     # ms per mouth frame while talking

# Eyebrow / eye vertical alignment
# In the rendered surface (scale=1.5, margin=160):
#   eyebrow rect bottom  = margin + 87 * scale = 290
#   eye content top      = margin + 56 * scale = 244
# draw eyebrow at:  eye_draw_y + (244 - 290) = eye_draw_y - 46
_EYE_TOP_IN_SURF     = int(GLOW_MARGIN + 56 * SVG_SCALE)   # 244
_EYEBROW_BOT_IN_SURF = int(GLOW_MARGIN + 87 * SVG_SCALE)   # 290
EYEBROW_DY           = _EYE_TOP_IN_SURF - _EYEBROW_BOT_IN_SURF   # -46

# Emotion expression → animation name mapping
# Multiple expression names can share the same SVG sequence.
_EMOTION_ANIMS = {
    'happy':     'happy',
    'sad':       'sad',
    'surprised': 'surprised',
    'sleepy':    'sleepy',
    'squint':    'squint',
    'angry':     'angry',
    'wink':      'wink',
    # Aliases
    'excited':   'surprised',   # wide eyes
    'shocked':   'surprised',   # same wide eyes
    'curious':   'squint',      # narrowed, questioning look
}

# Timing for emotion frame sequences
EMOTION_FRAME_MS  = 70    # hold per intermediate frame (ms)
EMOTION_CF_MS     = 40    # crossfade between frames (ms)

# State-of-mind system
_MIND_STATES    = ['idle', 'cool']
_MIND_MIN_SEC   = 30.0
_MIND_EXTRA_MIN = 5.0
_MIND_EXTRA_MAX = 60.0
_LOOK_HOLD_SEC = 1.2    # how long to hold a look left/right
_LOOK_LERP_IN  = 5.0    # lerp speed going into the look
_LOOK_LERP_OUT = 3.0    # lerp speed returning to centre

# Expressive animations
ANIM_FRAME_MS       = 100
ANIM_QUICK_FADE_MS  = 100
LOVE_SMART_FADE_MS  = 200
BLINK_FRAME_MS      = 100

COOL_EYE_SEQUENCE = [
    ('eye_1_3.svg',),
    ('eye_2_3.svg', 'eyes_2_3.svg'),
    ('eye_3_3.svg',),
    ('eye_4_3.svg', 'eyes_4_3.svg'),
]


# -----------------------------------------------------------------------
# Render helpers
# -----------------------------------------------------------------------

def _apply_glow(pil_img, margin, blur_r, opacity):
    w, h = pil_img.size
    *_, a_ch = pil_img.split()
    cw, ch = w + margin * 2, h + margin * 2
    canvas = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    fill   = Image.new("RGBA", (w, h), (*GLOW_COLOR, 255))
    canvas.paste(fill, (margin, margin), mask=a_ch)
    blurred = canvas.filter(ImageFilter.GaussianBlur(radius=blur_r))
    r, g, b, a = blurred.split()
    a = a.point(lambda x: int(x * opacity))
    blurred = Image.merge("RGBA", (r, g, b, a))
    blurred.paste(pil_img, (margin, margin), mask=a_ch)
    return blurred


def _load_svg(fname, scale=None, margin=None, blur_r=None, opacity=None):
    scale   = SVG_SCALE    if scale   is None else scale
    margin  = GLOW_MARGIN  if margin  is None else margin
    blur_r  = GLOW_BLUR    if blur_r  is None else blur_r
    opacity = GLOW_OPACITY if opacity is None else opacity
    path = os.path.join(SVG_DIR, fname)
    if not os.path.exists(path):
        print(f"[face] WARNING: {fname} not found -- skipped")
        return None
    png  = cairosvg.svg2png(url=path, scale=scale)
    img  = Image.open(BytesIO(png)).convert("RGBA")
    img  = _apply_glow(img, margin, blur_r, opacity)
    surf = pygame.image.fromstring(img.tobytes(), img.size, "RGBA")
    return surf.convert_alpha()


def _resolve_svg_name(*names):
    for name in names:
        if os.path.exists(os.path.join(SVG_DIR, name)):
            return name
    return names[0]


# -----------------------------------------------------------------------
# FaceRenderer
# -----------------------------------------------------------------------

class FaceRenderer:
    """
    Renders the robot face with layered animations and a state-of-mind scheduler.

    Animation frame format
    ----------------------
    eye_frames  : list of (Surface, hold_ms, crossfade_ms)
        crossfade_ms > 0  ->  cross-dissolve to next frame instead of hard cut
    brow_frames : list of (Surface, hold_ms)
        len == 1  ->  static eyebrow shown for the whole animation
    """

    def __init__(self):
        # Vision-driven look direction (set by main.py each frame)
        self.eye_look_x = 0.0
        self.eye_look_y = 0.0

        # Render mode
        self._mode       = 'normal'   # 'normal' | 'janken'
        self._expression = 'idle'

        # Idle blink
        self._blink_surfs  = []
        self._blink_idx    = 0
        self._blink_timer  = 0.0
        self._blinking     = False
        self.next_blink    = time.time() + random.uniform(cfg.BLINK_MIN, cfg.BLINK_MAX)

        # Named animation state
        self._anim_name    = None     # None = idle
        self._eye_frames   = []       # [(surf, hold_ms, cf_ms), ...]
        self._brow_frames  = []       # [(surf, hold_ms), ...]
        self._eye_idx      = 0
        self._eye_timer    = 0.0
        self._brow_idx     = 0
        self._brow_timer   = 0.0
        self._in_cf        = False    # crossfade active
        self._cf_timer     = 0.0
        self._cf_ms        = 0.0
        self._anim_primary = 'eye'    # which track drives completion
        self._anim_done    = False

        # Janken bounce
        self._janken_surfs        = {}
        self._janken_bounce_timer = 0.0

        # Mouth
        self._mouth_surfs    = []    # [surf_1, surf_2, surf_3]
        self._mouth_surf     = None  # kept for backwards compat (frame 0)
        self._talking    = False
        self._talk_frame = 0
        self._talk_timer = 0.0

        # V2 talking expression (Phase 4): sine-wave fallback mouth animation
        # used when MochiState.is_speaking is True but no real TTS / lipsync
        # data is driving _mouth_surf via set_mouth_frame(). Range [0.0, 1.0].
        self.mouth_open  = 0.0
        self._talk_phase = 0.0

        # Look override (separate from eye_look_x so vision writes don't clobber it)
        self._look_override   = None   # None | (target_x, hold_until_sec)
        self._override_look_x = 0.0

        # State-of-mind scheduler
        self._mind_state = 'idle'
        self._next_mind_time = self._schedule_mind_change(time.time())
        self._face_detected   = False

        # Surface cache
        self._surfs = {}
        self._cool_surfs = {}
        self._emotion_surfs = {}   # { anim_name: [surf, ...] × 12 }

        self._load_all()

    def _schedule_mind_change(self, now):
        return now + _MIND_MIN_SEC + random.uniform(_MIND_EXTRA_MIN, _MIND_EXTRA_MAX)

    def _set_mind_state(self, state, animate=True):
        if state not in _MIND_STATES:
            return

        changed = state != self._mind_state
        self._mind_state = state

        if changed and state == 'cool' and animate and self._mode == 'normal':
            self._start_anim(random.choice(('cool', 'cool_eyebrow')))

    # -----------------------------------------------------------------------
    # Loading
    # -----------------------------------------------------------------------

    def _load_all(self):
        cool_eye_files = [self._cool_eye_name(i) for i in range(len(COOL_EYE_SEQUENCE))]
        normal_files = [
            # blink / idle
            'eye_1.svg', 'eye_2.svg', 'eye_3.svg', 'eye_4.svg',
            # love animation
            'eye_2_2.svg', 'eye_3_2.svg', 'eye_4_2.svg',
            # cool eye animation
            *cool_eye_files,
            # eyebrow animation
            'eyebrow_1.svg', 'eyebrow_2.svg', 'eyebrow_3.svg',
            'eyebrow_4.svg', 'eyebrow_5.svg', 'eyebrow_6.svg',
        ]
        for fname in normal_files:
            s = _load_svg(fname)
            if s:
                self._surfs[fname] = s
                print(f"[face] {fname} -> {s.get_size()}")

        for fname in cool_eye_files:
            s = _load_svg(fname, blur_r=COOL_EYE_GLOW_BLUR,
                          opacity=COOL_EYE_GLOW_OPACITY)
            if s:
                self._cool_surfs[fname] = s
                print(f"[face] cool {fname} -> {s.get_size()}")

        # Mouth frames — cat_mouth_1/2/3
        for fname in ('cat_mouth_1.svg', 'cat_mouth_2.svg', 'cat_mouth_3.svg'):
            s = _load_svg(fname, margin=60, blur_r=15, opacity=0.8)
            if s:
                self._surfs[fname] = s
                self._mouth_surfs.append(s)
                print(f"[face] {fname} -> {s.get_size()}")
        if self._mouth_surfs:
            self._mouth_surf = self._mouth_surfs[0]

        # Janken faces (rendered at a smaller scale)
        for jname in ('rock.svg', 'paper.svg', 'scissors.svg'):
            s = _load_svg(jname, scale=JANKEN_SCALE, margin=JANKEN_MARGIN,
                          blur_r=JANKEN_BLUR, opacity=JANKEN_OPACITY)
            if s:
                key = jname.replace('.svg', '')
                self._janken_surfs[key] = s
                print(f"[face] janken {jname} -> {s.get_size()}")

        self._blink_surfs = [
            self._surfs.get('eye_1.svg'),
            self._surfs.get('eye_2.svg'),
            self._surfs.get('eye_3.svg'),
            self._surfs.get('eye_4.svg'),
        ]

    def _s(self, fname):
        """Return cached surface or None."""
        return self._surfs.get(fname)

    def _cool_eye_name(self, index):
        return _resolve_svg_name(*COOL_EYE_SEQUENCE[index])

    def _cool_eye(self, index):
        name = self._cool_eye_name(index)
        return self._cool_surfs.get(name) or self._surfs.get(name)

    def _load_emotion_frames(self, anim_name):
        """Lazy-load and cache the 12 SVG frames for an emotion animation.

        SVG files are named  {anim_name}_01.svg … {anim_name}_12.svg.
        Returns a list of 12 surfaces (None entries for missing files).
        """
        if anim_name in self._emotion_surfs:
            return self._emotion_surfs[anim_name]

        surfs = []
        for i in range(1, 13):
            fname = f"{anim_name}_{i:02d}.svg"
            surf = _load_svg(fname)          # prints warning if missing
            surfs.append(surf)

        self._emotion_surfs[anim_name] = surfs
        print(f"[face] loaded {len([s for s in surfs if s])} / 12 frames for '{anim_name}'")
        return surfs

    def _active_blink_surfs(self):
        if self._mind_state == 'cool':
            return [
                self._cool_eye(0),
                self._cool_eye(1),
                self._cool_eye(2),
                self._cool_eye(3),
                self._cool_eye(0),
            ]
        return self._blink_surfs

    # -----------------------------------------------------------------------
    # Public API
    # -----------------------------------------------------------------------

    def set_expression(self, name):
        self._expression = name
        if name in ('rock', 'paper', 'scissors'):
            if self._mode != 'janken':
                self._mode                = 'janken'
                self._janken_bounce_timer = 0.0
                self._anim_name           = None
        elif name == 'idle':
            # Return face to neutral — cancel any running emotion animation.
            if self._mode == 'janken':
                self._mode = 'normal'
            self._anim_name = None
            self._anim_done = False
            self._in_cf     = False
            self._blink_idx = 0
        elif name == 'talking':
            # V2 talking expression: drive only the mouth, leave whatever
            # eye animation is currently running alone. Reset the sine-wave
            # phase so the mouth opens consistently from the start.
            if self._mode == 'janken':
                self._mode = 'normal'
            self._talk_phase = 0.0
        elif name in _EMOTION_ANIMS:
            # Launch the matching emotion animation sequence.
            if self._mode == 'janken':
                self._mode = 'normal'
            self._start_anim(_EMOTION_ANIMS[name])
        else:
            if self._mode == 'janken':
                self._mode      = 'normal'
                self._anim_name = None
                self._blink_idx = 0

    def trigger_blink(self, side="both"):
        """Manual blink trigger (also fired automatically by the scheduler)."""
        if (not self._blinking
                and self._anim_name is None
                and self._mode == 'normal'):
            self._blinking    = True
            self._blink_idx   = 0
            self._blink_timer = 0.0

    def set_face_detected(self, detected):
        """Gate expressive animations on face presence."""
        detected = bool(detected)
        if detected == self._face_detected:
            return

        self._face_detected = detected
        self._look_override = None
        self._override_look_x = 0.0
        now = time.time()
        self._next_mind_time = self._schedule_mind_change(now)

        if detected and self._mode == 'normal':
            self._set_mind_state('idle', animate=False)
            self._start_anim('love')
        elif not detected:
            self._set_mind_state('idle', animate=False)
            self._anim_name = None
            self._anim_done = False
            self._in_cf = False
            self._blink_idx = 0

    def set_talking(self, talking: bool) -> None:
        """Start or stop labial sync mode."""
        talking = bool(talking)
        self._talking    = talking
        self._talk_frame = 0
        self._talk_timer = 0.0
        if not talking and self._mouth_surfs:
            self._mouth_surf = self._mouth_surfs[0]

    def set_mouth_frame(self, idx: int) -> None:
        """Set mouth surface directly from lipsync amplitude index (0/1/2)."""
        if self._mouth_surfs and 0 <= idx < len(self._mouth_surfs):
            self._mouth_surf  = self._mouth_surfs[idx]
            self._talk_frame  = idx

    # -----------------------------------------------------------------------
    # Animation builder
    # -----------------------------------------------------------------------

    def _start_anim(self, name):
        self._anim_name    = name
        self._eye_idx      = 0
        self._eye_timer    = 0.0
        self._brow_idx     = 0
        self._brow_timer   = 0.0
        self._in_cf        = False
        self._cf_timer     = 0.0
        self._cf_ms        = 0.0
        self._anim_done    = False
        self._blinking     = False   # cancel any in-progress blink

        if name == 'love':
            # eye_1 -> eye_2_2 -> eye_3_2 --[200ms crossfade]--> eye_4_2 -> eye_1
            self._eye_frames = [
                (self._s('eye_1.svg'),   ANIM_FRAME_MS, ANIM_QUICK_FADE_MS),
                (self._s('eye_2_2.svg'), ANIM_FRAME_MS, ANIM_QUICK_FADE_MS),
                (self._s('eye_3_2.svg'), ANIM_FRAME_MS, LOVE_SMART_FADE_MS),
                (self._s('eye_4_2.svg'), ANIM_FRAME_MS, ANIM_QUICK_FADE_MS),
                (self._s('eye_1.svg'),   ANIM_FRAME_MS, 0),
            ]
            self._brow_frames  = []
            self._anim_primary = 'eye'

        elif name == 'cool':
            # Cool eye sequence; eyebrow_1 stays static behind the eye.
            self._eye_frames = [
                (self._cool_eye(0), ANIM_FRAME_MS, ANIM_QUICK_FADE_MS),
                (self._cool_eye(1), ANIM_FRAME_MS, ANIM_QUICK_FADE_MS),
                (self._cool_eye(2), ANIM_FRAME_MS, ANIM_QUICK_FADE_MS),
                (self._cool_eye(3), ANIM_FRAME_MS, ANIM_QUICK_FADE_MS),
                (self._cool_eye(0), ANIM_FRAME_MS, 0),
            ]
            self._brow_frames  = [(self._s('eyebrow_1.svg'), 9999)]   # static
            self._anim_primary = 'eye'

        elif name == 'cool_eyebrow':
            # Eyebrow 6-frame sequence; eye_1_3 stays static in front
            self._eye_frames   = [(self._cool_eye(0), 9999, 0)]  # static
            self._brow_frames  = [
                (self._s('eyebrow_1.svg'), ANIM_FRAME_MS),
                (self._s('eyebrow_2.svg'), ANIM_FRAME_MS),
                (self._s('eyebrow_3.svg'), ANIM_FRAME_MS),
                (self._s('eyebrow_4.svg'), ANIM_FRAME_MS),
                (self._s('eyebrow_5.svg'), ANIM_FRAME_MS),
                (self._s('eyebrow_6.svg'), ANIM_FRAME_MS),
                (self._s('eyebrow_1.svg'), ANIM_FRAME_MS),
            ]
            self._anim_primary = 'brow'

        elif name in set(_EMOTION_ANIMS.values()):
            # Generic 12-frame emotion sequence.
            # Frames 1-11 crossfade to the next; frame 12 holds indefinitely
            # so the emotion stays visible until a new set_expression() call.
            surfs = self._load_emotion_frames(name)
            self._eye_frames = []
            n = len(surfs)
            for i, surf in enumerate(surfs):
                if surf is None:
                    continue
                is_last = (i == n - 1)
                hold_ms = 999999 if is_last else EMOTION_FRAME_MS
                cf_ms   = 0      if is_last else EMOTION_CF_MS
                self._eye_frames.append((surf, hold_ms, cf_ms))
            self._brow_frames  = []
            self._anim_primary = 'eye'
            # If all frames missing, mark done immediately
            if not self._eye_frames:
                self._anim_done = True

        else:
            self._anim_done = True

    # -----------------------------------------------------------------------
    # Update
    # -----------------------------------------------------------------------

    def update(self, dt):
        dt_ms = dt * 1000.0
        now   = time.time()

        # Mouth frame is driven externally by TTSManager.set_mouth_frame()
        # whenever real TTS audio is playing. As a fallback for the V2
        # `talking` expression (Phase 4), animate `mouth_open` with a sine
        # wave and cycle through the existing mouth surfaces. Real lipsync
        # frames win because they call set_mouth_frame() directly which
        # also sets _talking; we only animate here when expression is
        # 'talking' AND the lipsync flag isn't active.
        if self._expression == 'talking':
            self._talk_phase += dt
            self.mouth_open = (math.sin(self._talk_phase * 25.0) + 1.0) / 2.0
            if self._mouth_surfs and not self._talking:
                idx = min(
                    int(self.mouth_open * len(self._mouth_surfs)),
                    len(self._mouth_surfs) - 1,
                )
                self._mouth_surf = self._mouth_surfs[idx]
        else:
            self.mouth_open  = 0.0
            self._talk_phase = 0.0

        # State-of-mind scheduler
        in_idle = (self._mode == 'normal'
                   and self._anim_name is None
                   and not self._blinking)
        if self._face_detected and in_idle and now >= self._next_mind_time:
            self._set_mind_state(random.choice(_MIND_STATES))
            self._next_mind_time = self._schedule_mind_change(now)

        # Look override
        if self._look_override is not None:
            target_x, hold_until = self._look_override
            if now < hold_until:
                self._override_look_x += (
                    (target_x - self._override_look_x)
                    * min(1.0, _LOOK_LERP_IN * dt)
                )
            else:
                self._override_look_x += (
                    (0.0 - self._override_look_x)
                    * min(1.0, _LOOK_LERP_OUT * dt)
                )
                if abs(self._override_look_x) < 0.02:
                    self._override_look_x = 0.0
                    self._look_override   = None

        # Auto blink
        if self._mode == 'normal' and self._anim_name is None:
            if now >= self.next_blink and not self._blinking:
                self.trigger_blink()
                self.next_blink = now + random.uniform(cfg.BLINK_MIN, cfg.BLINK_MAX)

        if self._blinking:
            blink_surfs = self._active_blink_surfs()
            self._blink_timer += dt_ms
            while self._blink_timer >= BLINK_FRAME_MS:
                self._blink_timer -= BLINK_FRAME_MS
                self._blink_idx   += 1
                if self._blink_idx >= len(blink_surfs):
                    self._blink_idx = 0
                    self._blinking  = False
                    break

        # Named animation tick
        if self._anim_name and not self._anim_done:
            self._tick_anim(dt_ms)
            if self._anim_done:
                self._anim_name = None
                self._blink_idx = 0   # reset to open eye

        # Janken bounce timer
        if self._mode == 'janken':
            self._janken_bounce_timer += dt

    # -----------------------------------------------------------------------
    # Animation tick (internal)
    # -----------------------------------------------------------------------

    def _tick_anim(self, dt_ms):
        # Eye track -- while loop so large dt values don't skip frames
        eye_done  = False
        remaining = dt_ms
        while remaining > 0 and not eye_done and self._eye_frames:
            _, eye_hold, eye_cf_ms = self._eye_frames[self._eye_idx]
            if self._in_cf:
                self._cf_timer += remaining
                if self._cf_timer >= self._cf_ms:
                    remaining       = self._cf_timer - self._cf_ms
                    self._in_cf     = False
                    self._cf_timer  = 0.0
                    self._eye_idx  += 1
                    self._eye_timer = 0.0
                    if self._eye_idx >= len(self._eye_frames):
                        eye_done = True
                        self._eye_idx = len(self._eye_frames) - 1
                else:
                    remaining = 0
            else:
                self._eye_timer += remaining
                if self._eye_timer >= eye_hold:
                    remaining       = self._eye_timer - eye_hold
                    self._eye_timer = 0.0
                    if eye_cf_ms > 0:
                        self._in_cf    = True
                        self._cf_timer = 0.0
                        self._cf_ms    = float(eye_cf_ms)
                        # remaining flows into crossfade on next iteration
                    else:
                        self._eye_idx += 1
                        if self._eye_idx >= len(self._eye_frames):
                            eye_done = True
                            self._eye_idx = len(self._eye_frames) - 1
                else:
                    remaining = 0

        # Eyebrow track -- same while-loop approach
        brow_done  = False
        remaining  = dt_ms
        while remaining > 0 and not brow_done and len(self._brow_frames) > 1:
            _, brow_hold = self._brow_frames[self._brow_idx]
            self._brow_timer += remaining
            if self._brow_timer >= brow_hold:
                remaining        = self._brow_timer - brow_hold
                self._brow_timer = 0.0
                self._brow_idx  += 1
                if self._brow_idx >= len(self._brow_frames):
                    brow_done = True
                    self._brow_idx = len(self._brow_frames) - 1
            else:
                remaining = 0

        # Completion
        if self._anim_primary == 'eye'  and eye_done:
            self._anim_done = True
        elif self._anim_primary == 'brow' and brow_done:
            self._anim_done = True

    # -----------------------------------------------------------------------
    # Draw
    # -----------------------------------------------------------------------

    def draw(self, surface):
        cx = cfg.FACE_CX
        cy = cfg.FACE_CY

        # Alive look override takes priority over vision-driven position
        if self._look_override is not None:
            look_x = self._override_look_x
        else:
            look_x = self.eye_look_x

        dx = int(look_x          * EYE_OFFSET_X)
        dy = int(self.eye_look_y * EYE_OFFSET_Y)

        # Janken mode
        if self._mode == 'janken':
            self._draw_janken(surface, cx, cy)
            return

        # Resolve eye surface
        if self._anim_name and self._eye_frames:
            eye_surf = self._eye_frames[self._eye_idx][0]
            # Cross-dissolve between current and next frame
            if self._in_cf and self._eye_idx + 1 < len(self._eye_frames):
                next_surf = self._eye_frames[self._eye_idx + 1][0]
                alpha     = int(255 * min(1.0, self._cf_timer / self._cf_ms))
                eye_surf  = self._crossfade(eye_surf, next_surf, alpha)
        elif self._blinking:
            idx      = self._blink_idx
            eye_surf = self._active_blink_surfs()[idx]
        elif self._mind_state == 'cool':
            eye_surf = self._cool_eye(0)
        else:
            eye_surf = self._blink_surfs[0]

        # Resolve eyebrow surface
        brow_surf = None
        if self._anim_name and self._brow_frames:
            brow_surf = self._brow_frames[self._brow_idx][0]
        elif self._mind_state == 'cool':
            brow_surf = self._s('eyebrow_1.svg')

        # Blit eyebrow (behind eye)
        if brow_surf and eye_surf:
            ew, eh  = eye_surf.get_size()
            bw, bh  = brow_surf.get_size()
            eye_top = cy - eh // 2 - 60 + dy
            brow_y  = eye_top + EYEBROW_DY
            surface.blit(brow_surf, (cx - bw // 2, brow_y))

        # Blit eye (in front of eyebrow)
        if eye_surf:
            ew, eh = eye_surf.get_size()
            surface.blit(eye_surf, (cx - ew // 2 + dx, cy - eh // 2 - 60 + dy))

        # Blit mouth
        self._draw_mouth(surface, cx, cy, dx)

    # -----------------------------------------------------------------------
    # Private helpers
    # -----------------------------------------------------------------------

    def _draw_mouth(self, surface, cx, cy, dx):
        if not self._mouth_surf:
            return
        mw, mh = self._mouth_surf.get_size()
        mouth_dx = 0
        if abs(dx) > MOUTH_FOLLOW_THRESHOLD:
            excess   = dx - MOUTH_FOLLOW_THRESHOLD * (1 if dx > 0 else -1)
            mouth_dx = int(excess * MOUTH_FOLLOW_RATIO)

        mouth_x = cx + mouth_dx
        mouth_y = cy + 140

        if self._expression == 'talking' and not self._talking:
            open_amount = 0.25 + self.mouth_open * 0.75
            mouth_w = max(24, int(mw * 0.55))
            mouth_h = max(12, int(mh * 0.30 * open_amount))
            pygame.draw.ellipse(
                surface,
                GLOW_COLOR,
                (
                    mouth_x - mouth_w // 2,
                    mouth_y - mouth_h // 2,
                    mouth_w,
                    mouth_h,
                ),
            )
            return

        surface.blit(self._mouth_surf, (mouth_x - mw // 2, mouth_y - mh // 2))

    def _draw_janken(self, surface, cx, cy):
        """Janken SVG with a gentle sine-wave bounce (0.8 s period, +-15 px)."""
        surf = self._janken_surfs.get(self._expression)
        if surf is None:
            return
        sw, sh   = surf.get_size()
        bounce_y = int(math.sin(self._janken_bounce_timer * 2 * math.pi / 0.8) * 15)
        surface.blit(surf, (cx - sw // 2, cy - sh // 2 + bounce_y))

    def _crossfade(self, s1, s2, alpha):
        """Blend two surfaces: alpha=0 -> s1 only, alpha=255 -> s2 only.
        Sized to the largest of the two inputs.
        """
        if s1 is None:
            return s2
        if s2 is None:
            return s1
        w   = max(s1.get_width(),  s2.get_width())
        h   = max(s1.get_height(), s2.get_height())
        out = pygame.Surface((w, h), pygame.SRCALPHA)
        out.fill((0, 0, 0, 0))
        tmp1 = s1.copy()
        tmp1.set_alpha(255 - alpha)
        out.blit(tmp1, ((w - s1.get_width())  // 2,
                        (h - s1.get_height()) // 2))
        tmp2 = s2.copy()
        tmp2.set_alpha(alpha)
        out.blit(tmp2, ((w - s2.get_width())  // 2,
                        (h - s2.get_height()) // 2))
        return out
