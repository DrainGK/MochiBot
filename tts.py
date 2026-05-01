"""tts.py - Text-to-speech for MochiBot with queue and labial synchronization.

Uses edge-tts (Microsoft Neural voices) with local MP3 cache.
Lipsync uses edge-tts WordBoundary events — no ffmpeg/pydub required.

Queue behaviour
---------------
  say() / say_text() push to an unbounded FIFO queue.
  A single background worker thread processes messages one by one.
  Messages are NEVER dropped and NEVER overlap.

Frame mapping
-------------
  0 = cat_mouth_1  (closed / silence)
  1 = cat_mouth_2  (mid-open / soft phoneme)
  2 = cat_mouth_3  (wide-open / vowel)
"""

import asyncio
import hashlib
import json
import os
import queue
import threading
import time

# --------------------------------------------------------------------------- #
#  Config                                                                      #
# --------------------------------------------------------------------------- #

_HERE      = os.path.dirname(os.path.abspath(__file__))
CACHE_DIR  = os.path.join(_HERE, "data", "tts_cache")
DIALOGUE   = os.path.join(_HERE, "data", "dialogue.json")

VOICES = {
    "en": "en-US-JennyNeural",
    "ja": "ja-JP-NanamiNeural",
}
DEFAULT_LANG = "ja"

LIPSYNC_CHUNK_MS  = 50    # frame resolution (ms)
LIPSYNC_UPDATE_MS = 20    # mouth polling interval during playback (ms)

_TICKS_PER_MS = 10_000    # 100-ns ticks per millisecond

_STOP_SENTINEL = object()  # pushed to queue on shutdown


# --------------------------------------------------------------------------- #
#  Audio + lipsync generation (module-level, no class dependency)              #
# --------------------------------------------------------------------------- #

def _cache_path(text: str, lang: str) -> str:
    h = hashlib.md5(f"{lang}:{text}".encode("utf-8")).hexdigest()[:14]
    return os.path.join(CACHE_DIR, f"{h}.mp3")


def _lipsync_path(mp3_path: str) -> str:
    return mp3_path.replace(".mp3", "_lipsync.json")


async def _async_generate(text: str, voice: str, mp3_path: str) -> list[int]:
    """Stream edge-tts → write MP3 + capture WordBoundary timing."""
    import edge_tts
    communicate = edge_tts.Communicate(text, voice, boundary="WordBoundary")
    word_spans: list[tuple[float, float]] = []

    with open(mp3_path, "wb") as fout:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                fout.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                start_ms = chunk["offset"]   / _TICKS_PER_MS
                dur_ms   = chunk["duration"] / _TICKS_PER_MS
                word_spans.append((start_ms, start_ms + dur_ms))

    return _spans_to_frames(word_spans)


def _spans_to_frames(spans: list[tuple[float, float]]) -> list[int]:
    """Word timing spans → per-chunk mouth frame index list (0/1/2)."""
    if not spans:
        return []

    total_ms = max(end for _, end in spans) + LIPSYNC_CHUNK_MS * 2
    n        = int(total_ms / LIPSYNC_CHUNK_MS) + 1
    frames   = [0] * n

    for start_ms, end_ms in spans:
        i0 = max(0, int(start_ms / LIPSYNC_CHUNK_MS))
        i1 = min(n - 1, int(end_ms   / LIPSYNC_CHUNK_MS))
        for i in range(i0, i1 + 1):
            frames[i] = 2                       # word core = wide open
        if i0 > 0 and frames[i0 - 1] == 0:
            frames[i0 - 1] = 1                  # ramp in
        if i1 + 1 < n and frames[i1 + 1] == 0:
            frames[i1 + 1] = 1                  # ramp out

    return frames


def _generate(text: str, lang: str) -> tuple[str | None, list[int]]:
    """Generate MP3 + lipsync. Returns (path, frames) or (None, [])."""
    path  = _cache_path(text, lang)
    voice = VOICES.get(lang, VOICES["ja"])
    try:
        frames = asyncio.run(_async_generate(text, voice, path))
        print(f"[tts] Generated {os.path.basename(path)} "
              f"({lang}, {len(frames)} lipsync frames)")
        return path, frames
    except Exception as e:
        print(f"[tts] Generation failed: {e}")
        return None, []


def _load_lipsync(mp3_path: str) -> list[int] | None:
    """Return cached frames, or None if missing / empty / corrupt."""
    ls = _lipsync_path(mp3_path)
    if not os.path.exists(ls):
        return None
    try:
        with open(ls, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, list) and len(data) > 0 else None
    except Exception:
        return None


def _save_lipsync(mp3_path: str, frames: list[int]) -> None:
    with open(_lipsync_path(mp3_path), "w", encoding="utf-8") as f:
        json.dump(frames, f)


def _play_mp3(path: str):
    """Play MP3 on its own channel. Returns the Channel object."""
    import pygame
    sound   = pygame.mixer.Sound(path)
    channel = sound.play()
    return channel   # caller must keep sound alive — returned implicitly via channel


# --------------------------------------------------------------------------- #
#  TTSManager                                                                  #
# --------------------------------------------------------------------------- #

class TTSManager:
    """Queued, non-blocking TTS with labial synchronisation.

    Messages are spoken one by one in FIFO order — nothing is ever dropped
    or overlapped.

    Usage
    -----
    tts = TTSManager()
    tts.set_renderer(renderer)   # optional: drives mouth animation
    tts.precache()               # pre-generate all dialogue MP3s in background
    tts.say("hello")             # enqueue a dialogue key
    tts.say_text("テスト")       # enqueue arbitrary text
    tts.clear()                  # flush pending queue (current phrase finishes)
    tts.stop()                   # shutdown worker thread
    """

    def __init__(self):
        os.makedirs(CACHE_DIR, exist_ok=True)
        self._dialogue = self._load_dialogue()
        self._renderer = None

        self._queue:   queue.Queue = queue.Queue()
        self._playing: bool        = False       # True while a phrase is playing

        # Single persistent worker thread — serialises all playback
        self._worker_thread = threading.Thread(
            target=self._loop, daemon=True, name="tts-worker"
        )
        self._worker_thread.start()

    # ------------------------------------------------------------------ #
    #  Public API                                                          #
    # ------------------------------------------------------------------ #

    def set_renderer(self, renderer) -> None:
        """Link a FaceRenderer so mouth animation fires automatically."""
        self._renderer = renderer

    def say(self, key: str, lang: str = DEFAULT_LANG) -> None:
        """Enqueue a phrase from dialogue.json by key."""
        phrase = self._dialogue.get(key, {}).get(lang)
        if phrase is None:
            print(f"[tts] Unknown key/lang: {key!r}/{lang}")
            return
        self.say_text(phrase, lang=lang)

    def say_text(self, text: str, lang: str = DEFAULT_LANG) -> None:
        """Enqueue arbitrary text. Returns immediately."""
        self._queue.put((text, lang))

    def clear(self) -> None:
        """Flush all pending (not yet started) messages from the queue."""
        while not self._queue.empty():
            try:
                self._queue.get_nowait()
                self._queue.task_done()
            except queue.Empty:
                break
        print("[tts] Queue cleared.")

    def stop(self) -> None:
        """Shut down the worker thread gracefully."""
        self._queue.put(_STOP_SENTINEL)

    def is_busy(self) -> bool:
        """True while speaking or while messages are pending."""
        return self._playing or not self._queue.empty()

    def precache(self, lang: str = DEFAULT_LANG) -> None:
        """Pre-generate MP3 + lipsync for all dialogue entries (background)."""
        threading.Thread(
            target=self._precache_worker, args=(lang,),
            daemon=True, name="tts-precache"
        ).start()

    # ------------------------------------------------------------------ #
    #  Worker loop (runs in background thread)                            #
    # ------------------------------------------------------------------ #

    def _loop(self) -> None:
        """Persistent thread: dequeue and speak one message at a time."""
        while True:
            item = self._queue.get()

            if item is _STOP_SENTINEL:
                self._queue.task_done()
                break

            text, lang = item
            self._playing = True
            try:
                self._speak_one(text, lang)
            except Exception as e:
                print(f"[tts] Unexpected error: {e}")
            finally:
                self._mouth(0)
                self._set_talking(False)
                self._playing = False
                self._queue.task_done()

    # ------------------------------------------------------------------ #
    #  Playback                                                            #
    # ------------------------------------------------------------------ #

    def _speak_one(self, text: str, lang: str) -> None:
        """Resolve cache, play MP3, drive lipsync — blocks until done."""
        mp3 = _cache_path(text, lang)

        # Ensure MP3 + lipsync exist
        if os.path.exists(mp3):
            frames = _load_lipsync(mp3)
            if frames is None:
                # MP3 present but lipsync corrupt/empty — regenerate lipsync only
                _, frames = _generate(text, lang)
                if frames:
                    _save_lipsync(mp3, frames)
        else:
            mp3, frames = _generate(text, lang)
            if mp3 and frames:
                _save_lipsync(mp3, frames)

        if not mp3 or not os.path.exists(mp3):
            return

        channel = _play_mp3(mp3)
        self._drive_lipsync(channel, frames or [])

    def _drive_lipsync(self, channel, frames: list[int]) -> None:
        """Block until channel finishes, updating mouth frame each poll."""
        self._set_talking(True)
        start = time.time()
        time.sleep(0.04)   # let pygame actually start the sound

        while channel and channel.get_busy():
            elapsed_ms = (time.time() - start) * 1000.0
            idx        = int(elapsed_ms / LIPSYNC_CHUNK_MS)
            self._mouth(frames[idx] if idx < len(frames) else 0)
            time.sleep(LIPSYNC_UPDATE_MS / 1000.0)

    # ------------------------------------------------------------------ #
    #  Renderer helpers                                                    #
    # ------------------------------------------------------------------ #

    def _mouth(self, idx: int) -> None:
        if self._renderer is not None:
            try:
                self._renderer.set_mouth_frame(idx)
            except Exception:
                pass

    def _set_talking(self, value: bool) -> None:
        if self._renderer is not None:
            try:
                self._renderer.set_talking(value)
            except Exception:
                pass

    # ------------------------------------------------------------------ #
    #  Pre-cache worker                                                    #
    # ------------------------------------------------------------------ #

    def _precache_worker(self, lang: str) -> None:
        print(f"[tts] Pre-caching dialogue ({lang})...")
        for key, variants in self._dialogue.items():
            text = variants.get(lang)
            if text is None:
                continue
            mp3 = _cache_path(text, lang)
            if not os.path.exists(mp3):
                mp3, frames = _generate(text, lang)
                if mp3 and frames:
                    _save_lipsync(mp3, frames)
            else:
                if _load_lipsync(mp3) is None:
                    _, frames = _generate(text, lang)
                    if frames:
                        _save_lipsync(mp3, frames)
        print("[tts] Pre-cache complete.")

    # ------------------------------------------------------------------ #
    #  Helpers                                                             #
    # ------------------------------------------------------------------ #

    @staticmethod
    def _load_dialogue() -> dict:
        try:
            with open(DIALOGUE, encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"[tts] Could not load dialogue.json: {e}")
            return {}
