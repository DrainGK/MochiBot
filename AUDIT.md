# MochiBot — Audit & Roadmap

> Status as of 2026-04-28

---

## ✅ Done

### 1. Pygame window & base rendering
- Fullscreen / windowed mode, FPS-capped game loop
- SVG assets rendered via cairosvg → PIL → pygame surface
- Glow effect: Gaussian blur on alpha channel composited behind each shape
- **Limit:** glow constants (blur radius, opacity) are fixed per asset type — no dynamic intensity variation

---

### 2. Eye system
- Idle eyes: `eye_1.svg` resting state
- Auto-blink: random interval (2–5.5 s), 4-frame sequence with 100 ms holds
- Eye tracking: smooth lerp toward detected face position (main.py `eye_look_x/y`)
- Look override: random glances left/right when face is present
- **Limit:** only horizontal look override — no vertical random glances
- **Limit:** blink is a simple frame sequence, not a smooth curve — feels slightly mechanical at high FPS

---

### 3. Named animations
| Animation | Frames | Notes |
|-----------|--------|-------|
| `love` | 5 eye frames, 100 ms holds, 50/200 ms crossfades | Triggered on face detection |
| `cool` | 5 eye frames (eye_1_3 series), static eyebrow_1 behind | Triggered by mind scheduler |
| `cool_eyebrow` | 1 static eye + 7 eyebrow frames (1→6→1) | Triggered by mind scheduler |

- Crossfade dissolve between frames (`_crossfade` blending two surfaces)
- **Limit:** only 2 mind states (`idle`, `cool`) — no `happy`, `curious`, `tired`, etc.
- **Limit:** no animation blending — transitions between states are abrupt (hard cut to idle)
- **Limit:** animations play once; no looping animation support

---

### 4. Mouth / talking
- 3-frame mouth: `cat_mouth_1` (closed) → `cat_mouth_2` (mid) → `cat_mouth_3` (open)
- Mouth follows eye look direction slightly (MOUTH_FOLLOW_THRESHOLD / RATIO)
- Labial sync: driven by edge-tts **WordBoundary events** (word-level timing, 50 ms chunks)
- Frame mapping: silence=0, word boundary ramp=1, word core=2
- **Limit:** only 3 mouth shapes — a real viseme set would have 8–12 (bilabial, dental, vowels…)
- **Limit:** lipsync is word-level, not phoneme-level — mouth opens for entire words rather than individual sounds
- **Limit:** mouth does not animate during non-TTS events (e.g. janken reactions)

---

### 5. State machine (`robot_state.py`)
- States: `IDLE → GREETING → GAME → QR → IDLE`
- Transitions driven by face detection, keyboard shortcuts, timeouts
- **Limit:** no timeout to return from GAME to IDLE automatically
- **Limit:** GREETING state has no dedicated animation sequence in face_renderer

---

### 6. Vision — face detection
- MediaPipe Tasks API `FaceDetector` (blaze_face_short_range model, ~800 KB)
- Model auto-downloaded to `%LOCALAPPDATA%/MochiBot/` (ASCII-safe path)
- Face position normalized to [0, 1] and smoothed via lerp in main.py
- `set_face_detected()` gates the mind scheduler and triggers love animation
- **Limit:** only one face tracked — no multi-person awareness
- **Limit:** no distance estimation (near/far face changes nothing)
- **Limit:** detection confidence fixed at 0.3 — no adaptive threshold

---

### 7. Vision — hand gesture (janken)
- MediaPipe `HandLandmarker` (Tasks API, float16 model)
- Gesture classification: extended finger count from tip vs PIP landmark y-position
  - 0 fingers up → rock, index+middle → scissors, 4+ → paper
- Hold-timer: gesture must be stable 0.35 s before firing (avoids mid-transition triggers)
- 2 s cooldown after a play so the same held hand doesn't fire repeatedly
- **Limit:** only right/left hand not distinguished — mirroring could cause mis-classification
- **Limit:** thumb not counted — some rock variants with thumb out may mis-classify as scissors
- **Limit:** lighting and angle sensitivity — no preprocessing (contrast, crop)
- **Limit:** one hand only (`num_hands=1`)

---

### 8. Janken game
- Robot picks random choice each round
- Animated SVG with sine-wave bounce (0.8 s period, ±15 px)
- Win / lose / draw outcome drives expression + audio + TTS
- **Limit:** robot always picks uniformly random — no adaptive strategy or personality
- **Limit:** no score counter displayed on screen
- **Limit:** no round limit / game end state
- **Limit:** janken bounce only shows robot's hand — player's gesture is not visualized

---

### 9. Audio (`audio.py`)
- pygame mixer, loads WAV/MP3 files from `assets/audio/`
- Silent fallback if file missing — no crash
- **Limit:** no volume control
- **Limit:** no sound ducking (TTS and audio effects can overlap)

---

### 10. TTS + lipsync (`tts.py`)
- Voice: `ja-JP-NanamiNeural` (Japanese) / `en-US-JennyNeural` (English)
- edge-tts streaming with `boundary="WordBoundary"` for timing events
- MP3 + lipsync JSON cached in `data/tts_cache/` — offline after first run
- `_drive_lipsync()` polls every 20 ms and calls `set_mouth_frame()` on renderer
- Dialogue keys: `hello`, `how_are_you`, `play`, `vnext`, `win`, `lose`, `draw`, `goodbye`
- Auto-greet on face detection (15 s cooldown)
- **Limit:** only 3 mouth frames — viseme resolution is limited
- **Limit:** if TTS is busy, new requests are silently dropped (no queue)
- **Limit:** `pygame.mixer.get_busy()` returns True if ANY channel is playing — a background sound effect could cause lipsync loop to hang
- **Limit:** English phrases never played in current flow — DEFAULT_LANG is always `ja`
- **Limit:** no interruption mechanism (cannot stop mid-sentence)

---

### 11. QR screen (`qr_screen.py`)
- Displays `assets/qr/company_qr.png` or placeholder if missing
- Japanese text rendering
- **Limit:** static image only — no animated transition in/out
- **Limit:** no URL fallback text if QR image is missing

---

## 🔧 Suggested Improvements (prioritized)

### High priority

| # | Improvement | File | Complexity |
|---|-------------|------|------------|
| 1 | **Fix lipsync `get_busy()` conflict** — track the TTS channel explicitly (`channel = Sound.play()`) and poll `channel.get_busy()` instead of `pygame.mixer.get_busy()` | `tts.py` | Low |
| 2 | **TTS queue** — buffer one pending phrase so speech is never silently dropped | `tts.py` | Low |
| 3 | **Auto-return to IDLE** — add a timeout in `robot_state.py` so GAME returns to IDLE after ~60 s of inactivity | `robot_state.py` | Low |
| 4 | **Score counter** — display win/lose/draw counts during GAME state | `main.py` | Low |

### Medium priority

| # | Improvement | File | Complexity |
|---|-------------|------|------------|
| 5 | **Phoneme-level lipsync** — use forced alignment (e.g. `vosk` offline) to get phoneme timing instead of word timing; map IPA phonemes to viseme frames | `tts.py` | High |
| 6 | **More mind states** — add `happy`, `sleepy`, `curious` with dedicated eye/brow animations | `face_renderer.py` | Medium |
| 7 | **Smooth animation transitions** — instead of hard-cutting back to idle, cross-dissolve from last anim frame to eye_1 | `face_renderer.py` | Medium |
| 8 | **Thumb detection** — include thumb in hand classification to improve rock accuracy | `vision.py` | Low |
| 9 | **Sound ducking** — lower audio effect volume when TTS is speaking | `audio.py` + `tts.py` | Low |
| 10 | **Distance-aware behavior** — estimate face distance from bounding box size; react differently to close vs far faces | `vision.py` + `main.py` | Medium |

### Low priority / future

| # | Improvement | File | Complexity |
|---|-------------|------|------------|
| 11 | **Vertical look override** — add random up/down glances alongside left/right | `face_renderer.py` | Low |
| 12 | **Looping animations** — add a loop flag to `_start_anim` for ambient idle animations | `face_renderer.py` | Low |
| 13 | **Round system** — add best-of-3 logic with a dedicated win screen | `janken.py` | Medium |
| 14 | **Bilingual mode** — key `B` to toggle DEFAULT_LANG between `ja` and `en` at runtime | `tts.py` + `main.py` | Low |
| 15 | **QR transition** — animate QR screen in/out with a fade or slide | `qr_screen.py` | Medium |
| 16 | **Config UI** — small overlay to tune glow, blink speed, TTS volume at runtime without restarting | `main.py` | High |

