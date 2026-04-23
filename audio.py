# audio.py — AudioManager for MochiBot
# Plays WAV/MP3 files from assets/sounds/.
# Silent no-op if a file is missing — never crashes.

import os
import pygame

SOUNDS_DIR = os.path.join(os.path.dirname(__file__), "assets", "sounds")

# Map sound names to filenames (try .wav first, then .mp3)
SOUND_FILES = {
    "greeting":   "greeting",
    "game_start": "game_start",
    "qr":         "qr",
    "idle":       "idle",
    "win":        "win",
    "lose":       "lose",
    "draw":       "draw",
}


class AudioManager:
    """Loads and plays named sounds. Missing files are silently skipped."""

    def __init__(self):
        self._sounds: dict[str, pygame.mixer.Sound] = {}
        self._enabled = False
        self._init_mixer()
        self._load_all()

    # ------------------------------------------------------------------
    # Setup
    # ------------------------------------------------------------------

    def _init_mixer(self):
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
            self._enabled = True
        except Exception as e:
            print(f"[audio] Mixer init failed — audio disabled: {e}")

    def _load_all(self):
        if not self._enabled:
            return
        for name, stem in SOUND_FILES.items():
            sound = self._try_load(stem)
            if sound:
                self._sounds[name] = sound
                print(f"[audio] Loaded '{name}'")
            else:
                print(f"[audio] '{name}' not found — will be silent")

    def _try_load(self, stem: str) -> "pygame.mixer.Sound | None":
        for ext in (".wav", ".mp3", ".ogg"):
            path = os.path.join(SOUNDS_DIR, stem + ext)
            if os.path.isfile(path):
                try:
                    return pygame.mixer.Sound(path)
                except Exception as e:
                    print(f"[audio] Failed to load {path}: {e}")
        return None

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def play(self, name: str, volume: float = 1.0):
        """Play a named sound. Silent no-op if missing or mixer unavailable."""
        if not self._enabled:
            return
        sound = self._sounds.get(name)
        if sound is None:
            return
        try:
            sound.set_volume(max(0.0, min(1.0, volume)))
            sound.play()
        except Exception as e:
            print(f"[audio] play('{name}') error: {e}")

    def stop_all(self):
        """Stop every currently playing sound."""
        if self._enabled:
            try:
                pygame.mixer.stop()
            except Exception:
                pass
