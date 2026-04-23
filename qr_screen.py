# qr_screen.py -- QR code overlay for MochiBot Phase 7
# Shows assets/qr/company_qr.png + Japanese text.
# Graceful fallback if image or font is missing.

import os
import pygame

QR_IMAGE_PATH = os.path.join(os.path.dirname(__file__), "assets", "qr", "company_qr.png")

# Japanese font candidates (Windows). First match wins.
JP_FONT_NAMES = ["meiryo", "yugothic", "msgothic", "yumincho", "notosanscjk", "ipagothic"]

# Text to display
MAIN_TEXT = "ご来場ありがとうございます"
SUB_TEXT  = "QRコードをスキャンしてください"
FALLBACK_MAIN = "Merci de votre visite \!"
FALLBACK_SUB  = "Scannez le QR code"

QR_SIZE = 320   # pixels square


def _load_jp_font(size):
    for name in JP_FONT_NAMES:
        try:
            f = pygame.font.SysFont(name, size)
            # Quick check: render a kanji — if it shows as a box the font lacks CJK
            surf = f.render("\u3054", True, (255, 255, 255))
            if surf.get_width() > 4:
                return f, True   # (font, supports_japanese)
        except Exception:
            pass
    return pygame.font.SysFont(None, size), False


class QRScreen:
    def __init__(self):
        self._qr_image   = None
        self._fonts_ready = False
        self._font_large  = None
        self._font_small  = None
        self._has_jp      = False
        self._load_image()

    def _load_image(self):
        if os.path.isfile(QR_IMAGE_PATH):
            try:
                img = pygame.image.load(QR_IMAGE_PATH).convert_alpha()
                self._qr_image = pygame.transform.smoothscale(img, (QR_SIZE, QR_SIZE))
                print("[qr] QR image loaded")
            except Exception as e:
                print(f"[qr] Failed to load QR image: {e}")
        else:
            print("[qr] company_qr.png not found — will show placeholder")

    def _ensure_fonts(self):
        if self._fonts_ready:
            return
        self._font_large, self._has_jp = _load_jp_font(52)
        self._font_small, _            = _load_jp_font(30)
        self._fonts_ready = True
        lang = "Japanese" if self._has_jp else "fallback Latin"
        print(f"[qr] Font ready ({lang})")

    def draw(self, surface, screen_w, screen_h):
        self._ensure_fonts()

        # ── Semi-transparent dark panel ───────────────────────────────────
        overlay = pygame.Surface((screen_w, screen_h), pygame.SRCALPHA)
        overlay.fill((10, 12, 28, 200))
        surface.blit(overlay, (0, 0))

        cx = screen_w // 2
        cy = screen_h // 2

        # ── QR image (or placeholder) ─────────────────────────────────────
        qr_top = cy - QR_SIZE // 2 - 60
        if self._qr_image:
            surface.blit(self._qr_image, (cx - QR_SIZE // 2, qr_top))
        else:
            # Placeholder: white square with border
            ph_rect = pygame.Rect(cx - QR_SIZE // 2, qr_top, QR_SIZE, QR_SIZE)
            pygame.draw.rect(surface, (230, 230, 230), ph_rect, border_radius=8)
            pygame.draw.rect(surface, (80, 140, 200), ph_rect, 4, border_radius=8)
            # "QR" label inside
            lbl_font = pygame.font.SysFont(None, 72)
            lbl = lbl_font.render("[ QR ]", True, (80, 100, 130))
            surface.blit(lbl, (cx - lbl.get_width() // 2, qr_top + QR_SIZE // 2 - lbl.get_height() // 2))

        # ── Japanese / fallback text ──────────────────────────────────────
        main_str = MAIN_TEXT  if self._has_jp else FALLBACK_MAIN
        sub_str  = SUB_TEXT   if self._has_jp else FALLBACK_SUB

        text_y = qr_top + QR_SIZE + 28
        main_surf = self._font_large.render(main_str, True, (220, 240, 255))
        surface.blit(main_surf, (cx - main_surf.get_width() // 2, text_y))

        sub_surf = self._font_small.render(sub_str, True, (140, 180, 210))
        surface.blit(sub_surf, (cx - sub_surf.get_width() // 2, text_y + 64))

        # ── Dim countdown hint ────────────────────────────────────────────
        hint_font = pygame.font.SysFont(None, 26)
        hint = hint_font.render("R = retour  |  auto-retour dans 10s", True, (80, 100, 130))
        surface.blit(hint, (cx - hint.get_width() // 2, screen_h - 40))
