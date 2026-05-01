"""MochiBot / MochatBot configuration.

Existing constants (screen, colors, layout, blink) are kept intact for
backward compatibility with face_renderer / main / tests.

V2 additions: read environment variables for OpenAI, TTS, fullscreen, etc.
python-dotenv is loaded if available; the module still imports cleanly if
the package is missing (useful for the bare-pygame development path).
"""

import os

# Optional dotenv loading - keep import safe so the rest of the app still
# works even if python-dotenv is not installed yet.
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


def _env_bool(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on")


# ---------------------------------------------------------------------------
# V2 environment-driven configuration
# ---------------------------------------------------------------------------
OPENAI_API_KEY         = os.getenv("OPENAI_API_KEY")
MOCHI_MODEL            = os.getenv("MOCHI_MODEL", "gpt-4.1-nano")
MOCHI_TTS_PROVIDER     = os.getenv("MOCHI_TTS_PROVIDER", "external")
MOCHI_AUDIO_OUTPUT_DIR = os.getenv("MOCHI_AUDIO_OUTPUT_DIR", "./audio_output")
MOCHI_DEBUG_OVERLAY    = _env_bool("MOCHI_DEBUG_OVERLAY", True)

# ---------------------------------------------------------------------------
# Display
# ---------------------------------------------------------------------------
SCREEN_WIDTH  = 1920
SCREEN_HEIGHT = 1080
FPS           = 60
FULLSCREEN    = _env_bool("MOCHI_FULLSCREEN", False)

# ---------------------------------------------------------------------------
# Colors
# ---------------------------------------------------------------------------
BACKGROUND_COLOR   = (20, 20, 35)
FACE_COLOR         = (80, 180, 220)
FACE_OUTLINE_COLOR = (50, 130, 170)
EYE_WHITE          = (235, 245, 255)
EYE_PUPIL          = (25, 30, 50)
EYE_SHINE          = (255, 255, 255)
MOUTH_COLOR        = (25, 30, 50)
CHEEK_COLOR        = (220, 100, 120)

# ---------------------------------------------------------------------------
# Face layout (pixels from screen center)
# ---------------------------------------------------------------------------
FACE_CX       = SCREEN_WIDTH  // 2
FACE_CY       = SCREEN_HEIGHT // 2
FACE_W        = 460
FACE_H        = 540
FACE_CORNER_R = 70

EYE_R        = 78
EYE_X_OFFSET = 125   # distance left/right from face center
EYE_Y_OFFSET = -20   # above face center

MOUTH_Y_OFFSET = 140
MOUTH_W        = 150
MOUTH_H        = 70

# ---------------------------------------------------------------------------
# Blink timing (seconds)
# ---------------------------------------------------------------------------
BLINK_MIN      = 2.0
BLINK_MAX      = 5.5
BLINK_DURATION = 0.13
