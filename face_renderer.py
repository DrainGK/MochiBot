import pygame
import math
import random
import time
import config as cfg


class FaceRenderer:
    def __init__(self):
        self.expression = "idle"
        self.idle_time = 0.0

        # Blink state
        self.is_blinking = False
        self.blink_progress = 0.0  # 0=open, 1=closed
        self.blink_start = 0.0
        self.next_blink = time.time() + random.uniform(cfg.BLINK_MIN, cfg.BLINK_MAX)

        # Eye tracking (set externally; -1.0=left, +1.0=right)
        self.eye_look_x = 0.0
        self.eye_look_y = 0.0

        # Bounce offset for happy/win
        self.bounce_y = 0.0

    # ------------------------------------------------------------------ public

    def set_expression(self, name):
        self.expression = name

    def trigger_blink(self):
        if not self.is_blinking:
            self.is_blinking = True
            self.blink_start = time.time()

    def update(self, dt):
        self.idle_time += dt
        now = time.time()

        # Auto-blink
        if now >= self.next_blink and not self.is_blinking:
            self.trigger_blink()
            self.next_blink = now + random.uniform(cfg.BLINK_MIN, cfg.BLINK_MAX)

        # Blink animation (close → open)
        if self.is_blinking:
            elapsed = now - self.blink_start
            half = cfg.BLINK_DURATION / 2
            if elapsed < half:
                self.blink_progress = elapsed / half
            elif elapsed < cfg.BLINK_DURATION:
                self.blink_progress = 1.0 - (elapsed - half) / half
            else:
                self.blink_progress = 0.0
                self.is_blinking = False

        # Idle eye drift
        if self.expression == "idle":
            self.eye_look_x = math.sin(self.idle_time * 0.28) * 0.35
            self.eye_look_y = math.sin(self.idle_time * 0.19) * 0.15

        # Bounce for happy/win
        if self.expression in ("happy", "win"):
            self.bounce_y = math.sin(self.idle_time * 7.5) * 7
        else:
            self.bounce_y = 0.0

    def draw(self, surface):
        cx = cfg.FACE_CX
        cy = int(cfg.FACE_CY + self.bounce_y)

        self._draw_body(surface, cx, cy)
        self._draw_eyes(surface, cx, cy)
        self._draw_mouth(surface, cx, cy)
        if self.expression in ("happy", "win"):
            self._draw_cheeks(surface, cx, cy)

    # ----------------------------------------------------------------- private

    def _draw_body(self, surface, cx, cy):
        # Main face panel
        face_rect = pygame.Rect(
            cx - cfg.FACE_W // 2, cy - cfg.FACE_H // 2,
            cfg.FACE_W, cfg.FACE_H
        )
        pygame.draw.rect(surface, cfg.FACE_COLOR, face_rect, border_radius=cfg.FACE_CORNER_R)
        pygame.draw.rect(surface, cfg.FACE_OUTLINE_COLOR, face_rect, 5, border_radius=cfg.FACE_CORNER_R)

        # Ear-circles on top-left and top-right
        ear_y = cy - cfg.FACE_H // 2 + 10
        for ex in (cx - cfg.FACE_W // 2 - 18, cx + cfg.FACE_W // 2 + 18):
            pygame.draw.circle(surface, cfg.FACE_COLOR, (ex, ear_y), 28)
            pygame.draw.circle(surface, cfg.FACE_OUTLINE_COLOR, (ex, ear_y), 28, 5)

        # Small antenna on top
        antenna_base = (cx, cy - cfg.FACE_H // 2)
        antenna_tip = (cx, cy - cfg.FACE_H // 2 - 55)
        pygame.draw.line(surface, cfg.FACE_OUTLINE_COLOR, antenna_base, antenna_tip, 5)
        pygame.draw.circle(surface, cfg.FACE_COLOR, antenna_tip, 12)
        pygame.draw.circle(surface, cfg.FACE_OUTLINE_COLOR, antenna_tip, 12, 4)

    def _draw_eyes(self, surface, cx, cy):
        ly = ry = cy + cfg.EYE_Y_OFFSET
        lx = cx - cfg.EYE_X_OFFSET
        rx = cx + cfg.EYE_X_OFFSET
        squish = 1.0 - self.blink_progress

        pdx = int(self.eye_look_x * 14)
        pdy = int(self.eye_look_y * 9)

        expr = self.expression

        if expr in ("happy", "win"):
            self._eye_crescent(surface, lx, ly, squish)
            self._eye_crescent(surface, rx, ry, squish)

        elif expr == "surprised":
            r_big = int(cfg.EYE_R * 1.28)
            self._eye_round(surface, lx, ly, r_big, pdx, pdy, squish)
            self._eye_round(surface, rx, ry, r_big, pdx, pdy, squish)

        elif expr == "sleepy":
            self._eye_sleepy(surface, lx, ly, squish)
            self._eye_sleepy(surface, rx, ry, squish)

        elif expr == "lose":
            self._eye_sad(surface, lx, ly, "left", squish)
            self._eye_sad(surface, rx, ry, "right", squish)

        elif expr == "curious":
            self._eye_round(surface, lx, ly, int(cfg.EYE_R * 1.12), pdx, pdy, squish)
            self._eye_round(surface, rx, ry, int(cfg.EYE_R * 0.92), pdx, pdy, squish)

        else:  # idle, default
            self._eye_round(surface, lx, ly, cfg.EYE_R, pdx, pdy, squish)
            self._eye_round(surface, rx, ry, cfg.EYE_R, pdx, pdy, squish)

    def _eye_round(self, surface, x, y, r, pdx=0, pdy=0, squish=1.0):
        ey = max(2, int(r * squish))

        if ey <= 2:
            pygame.draw.line(surface, cfg.EYE_PUPIL, (x - r + 12, y), (x + r - 12, y), 5)
            return

        pygame.draw.ellipse(surface, cfg.EYE_WHITE, (x - r, y - ey, r * 2, ey * 2))

        pupil_r = int(r * 0.43)
        if squish < 0.5:
            pupil_r = max(3, int(pupil_r * squish * 2))

        # Constrain pupil to eye bounds
        px = x + min(max(pdx, -r + pupil_r + 4), r - pupil_r - 4)
        py_max = max(0, ey - pupil_r - 2)
        py = y + min(max(pdy, -py_max), py_max)

        pygame.draw.circle(surface, cfg.EYE_PUPIL, (px, py), pupil_r)

        # Specular highlight
        sr = max(2, int(pupil_r * 0.38))
        pygame.draw.circle(surface, cfg.EYE_SHINE,
                           (px - int(pupil_r * 0.32), py - int(pupil_r * 0.35)), sr)

    def _eye_crescent(self, surface, x, y, squish=1.0):
        """U-shaped happy eye."""
        r = cfg.EYE_R
        ey = max(4, int(r * squish))

        if ey <= 4:
            pygame.draw.line(surface, cfg.EYE_PUPIL, (x - r + 12, y), (x + r - 12, y), 5)
            return

        # Bottom arc (pi → 2pi) with thick line = U shape
        rect = pygame.Rect(x - r, y - ey, r * 2, ey * 2)
        lw = max(5, int(r * 0.38))
        pygame.draw.arc(surface, cfg.EYE_PUPIL, rect, math.pi, 2 * math.pi, lw)

    def _eye_sleepy(self, surface, x, y, squish=1.0):
        """Half-closed eye."""
        r = cfg.EYE_R
        # Eye is only half the normal height
        ey = max(3, int(r * 0.5 * squish))

        pygame.draw.ellipse(surface, cfg.EYE_WHITE, (x - r, y - ey, r * 2, ey * 2))

        pupil_r = int(r * 0.35)
        pygame.draw.circle(surface, cfg.EYE_PUPIL, (x, y), pupil_r)

        # Eyelid: cover top portion with face color
        lid_h = max(2, int(r * 0.55))
        pygame.draw.rect(surface, cfg.FACE_COLOR, (x - r - 2, y - r, r * 2 + 4, r - ey + lid_h))

    def _eye_sad(self, surface, x, y, side, squish=1.0):
        """Droopy sad eye (shifted down)."""
        r = cfg.EYE_R
        drop = 10
        ey = max(3, int(r * 0.88 * squish))

        pygame.draw.ellipse(surface, cfg.EYE_WHITE, (x - r, y - ey + drop, r * 2, ey * 2))

        pupil_r = int(r * 0.4)
        pygame.draw.circle(surface, cfg.EYE_PUPIL, (x, y + drop + 4), pupil_r)
        sr = max(2, int(pupil_r * 0.35))
        pygame.draw.circle(surface, cfg.EYE_SHINE,
                           (x - int(pupil_r * 0.3), y + drop + 4 - int(pupil_r * 0.35)), sr)

    def _draw_mouth(self, surface, cx, cy):
        my = cy + cfg.MOUTH_Y_OFFSET
        mw = cfg.MOUTH_W
        mh = cfg.MOUTH_H
        expr = self.expression
        color = cfg.MOUTH_COLOR
        lw = 6

        if expr in ("happy", "win"):
            # Big smile: bottom arc
            rect = pygame.Rect(cx - mw, my - mh // 2, mw * 2, mh * 2)
            pygame.draw.arc(surface, color, rect, math.pi, 2 * math.pi, lw)

        elif expr == "surprised":
            # O mouth
            pygame.draw.ellipse(surface, color,
                                (cx - mw // 3, my - mh // 2, (mw * 2) // 3, mh))

        elif expr == "lose":
            # Sad frown: top arc
            rect = pygame.Rect(cx - mw // 2, my - mh // 3, mw, (mh * 2) // 3)
            pygame.draw.arc(surface, color, rect, 0, math.pi, lw)

        elif expr == "sleepy":
            # Flat line
            pygame.draw.line(surface, color,
                             (cx - mw // 3, my), (cx + mw // 3, my), lw)

        else:
            # Small smile (idle, curious): bottom arc
            rect = pygame.Rect(cx - mw // 2, my - mh // 2, mw, mh)
            pygame.draw.arc(surface, color, rect, math.pi, 2 * math.pi, 5)

    def _draw_cheeks(self, surface, cx, cy):
        cheek_surf = pygame.Surface((110, 55), pygame.SRCALPHA)
        pygame.draw.ellipse(cheek_surf, (*cfg.CHEEK_COLOR, 90), (0, 0, 110, 55))
        surface.blit(cheek_surf, (cx - cfg.EYE_X_OFFSET - 95, cy + cfg.EYE_Y_OFFSET + 55))
        surface.blit(cheek_surf, (cx + cfg.EYE_X_OFFSET - 15, cy + cfg.EYE_Y_OFFSET + 55))
