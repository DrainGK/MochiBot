# face_renderer.py -- SVG renderer + glow PIL

import os
import time
import random
from io import BytesIO

import pygame
from PIL import Image, ImageFilter
import cairosvg
import config as cfg

SVG_DIR        = os.path.join(os.path.dirname(__file__), "assets", "expressions", "face", "svg")
BLINK_FILES    = ["eye_1.svg", "eye_2.svg", "eye_3.svg", "eye_4.svg"]
MOUTH_FILE     = "cat_mouth_1.svg"
BLINK_FRAME_MS = 50
SVG_SCALE      = 1.5

# Glow — valeurs extraites du filtre SVG Figma
GLOW_COLOR  = (0, 208, 255)
GLOW_BLUR   = 80
GLOW_OPACITY = 3
GLOW_MARGIN  = 160    # espace autour du shape pour que le glow ne soit pas coupé

# Eye tracking
EYE_OFFSET_X = 120
EYE_OFFSET_Y = 60

MOUTH_FOLLOW_THRESHOLD = 20
MOUTH_FOLLOW_RATIO     = 0.25


def apply_glow(pil_img, margin, blur_r, opacity):
    """Glow shape-aware : extrait alpha, floute, recomposite."""
    w, h = pil_img.size
    *_, a_ch = pil_img.split()
    cw, ch = w + margin*2, h + margin*2

    glow_canvas = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    glow_fill   = Image.new("RGBA", (w, h), (*GLOW_COLOR, 255))
    glow_canvas.paste(glow_fill, (margin, margin), mask=a_ch)

    blurred = glow_canvas.filter(ImageFilter.GaussianBlur(radius=blur_r))

    gr, gg, gb, ga = blurred.split()
    ga = ga.point(lambda x: int(x * opacity))
    blurred = Image.merge("RGBA", (gr, gg, gb, ga))

    blurred.paste(pil_img, (margin, margin), mask=a_ch)
    return blurred


def load_svg_with_glow(path, scale=1.0, margin=None, blur_r=None, opacity=None):
    margin  = margin  if margin  is not None else GLOW_MARGIN
    blur_r  = blur_r  if blur_r  is not None else GLOW_BLUR
    opacity = opacity if opacity is not None else GLOW_OPACITY
    png  = cairosvg.svg2png(url=path, scale=scale)
    img  = Image.open(BytesIO(png)).convert("RGBA")
    img  = apply_glow(img, margin, blur_r, opacity)
    surf = pygame.image.fromstring(img.tobytes(), img.size, "RGBA")
    return surf.convert_alpha()


class FaceRenderer:
    def __init__(self):
        self._eye_frames  = []
        self._mouth_surf  = None
        self._frame_idx   = 0
        self._frame_timer = 0.0
        self._blinking    = False
        self.next_blink   = time.time() + random.uniform(cfg.BLINK_MIN, cfg.BLINK_MAX)

        self.eye_look_x = 0.0
        self.eye_look_y = 0.0
        self.idle_time  = 0.0
        self.expression = "curious"

        self._load()

    def _load(self):
        for fname in BLINK_FILES:
            path = os.path.join(SVG_DIR, fname)
            surf = load_svg_with_glow(path, SVG_SCALE)
            self._eye_frames.append(surf)
            print(f"[face] {fname} → {surf.get_size()}")

        path = os.path.join(SVG_DIR, MOUTH_FILE)
        self._mouth_surf = load_svg_with_glow(
            path, SVG_SCALE, margin=60, blur_r=15, opacity=0.8)
        print(f"[face] {MOUTH_FILE} → {self._mouth_surf.get_size()}")

    # ── API ───────────────────────────────────────────────────────────────

    def set_expression(self, name):
        self.expression = name

    def trigger_blink(self, side="both"):
        if not self._blinking:
            self._blinking    = True
            self._frame_idx   = 0
            self._frame_timer = 0.0

    def update(self, dt):
        self.idle_time += dt
        now = time.time()

        if now >= self.next_blink and not self._blinking:
            self.trigger_blink()
            self.next_blink = now + random.uniform(cfg.BLINK_MIN, cfg.BLINK_MAX)

        if self._blinking:
            self._frame_timer += dt * 1000.0
            while self._frame_timer >= BLINK_FRAME_MS:
                self._frame_timer -= BLINK_FRAME_MS
                self._frame_idx   += 1
                if self._frame_idx >= len(BLINK_FILES):
                    self._frame_idx = 0
                    self._blinking  = False
                    break

    def draw(self, surface):
        cx = cfg.FACE_CX
        cy = cfg.FACE_CY

        dx = int(self.eye_look_x * EYE_OFFSET_X)
        dy = int(self.eye_look_y * EYE_OFFSET_Y)

        # Yeux
        eye_surf = self._eye_frames[self._frame_idx]
        ew, eh   = eye_surf.get_size()
        surface.blit(eye_surf, (cx - ew//2 + dx, cy - eh//2 - 60 + dy))

        # Bouche — suit les yeux si le mouvement dépasse le seuil
        if self._mouth_surf:
            mw, mh = self._mouth_surf.get_size()
            mouth_dx = 0
            if abs(dx) > MOUTH_FOLLOW_THRESHOLD:
                excess    = dx - MOUTH_FOLLOW_THRESHOLD * (1 if dx > 0 else -1)
                mouth_dx  = int(excess * MOUTH_FOLLOW_RATIO)
            surface.blit(self._mouth_surf, (cx - mw//2 + mouth_dx, cy - mh//2 + 140))