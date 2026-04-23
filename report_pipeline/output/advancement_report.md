# MochiBot — Advancement Report

**Date:** April 21, 2026  
**Branch:** `feature/phase-4`  
**Author:** Guillaume Lopez

---

## 1. Executive Summary

MochiBot is a fully offline, animated robot-face demo designed for a company exhibition in Japan. It runs on a local machine using Python, Pygame, OpenCV, and MediaPipe, displaying a cute animated face that reacts to people detected by a webcam. The project follows a phased delivery model, with 4 of 7 phases now complete and the system already capable of real-time face tracking.

---

## 2. Technical Architecture

### Module Breakdown

| File | Role |
|------|------|
| `main.py` | Entry point — Pygame event loop, top-level orchestration |
| `config.py` | Global constants (resolution, colors, timing, thresholds) |
| `face_renderer.py` | Draws the robot face: eyes, mouth, expressions, blink |
| `robot_state.py` | State machine: `IDLE → GREETING → GAME → QR` |
| `vision.py` | Webcam capture + MediaPipe face detection, background thread |
| `audio.py` | WAV/MP3 playback — Phase 5 (not yet active) |
| `janken.py` | Rock-Paper-Scissors logic — Phase 6 (not yet active) |
| `assets/` | Sounds, expression images, QR code |

### Event Loop Design

The main Pygame loop runs at a fixed frame rate (targeting 60 fps). Each frame it:
1. Polls Pygame events (keyboard, quit)
2. Reads the latest face position from `VisionTracker`
3. Asks `robot_state.py` for the current state and any triggered transitions
4. Calls `face_renderer.py` to draw the face for the current state + eye target
5. Flips the display buffer

### Threading Model

`VisionTracker` (in `vision.py`) runs in a **background thread**, keeping MediaPipe inference off the main loop. The latest detected face coordinates are published to a shared variable read by the main thread each frame. This keeps the render loop smooth regardless of detection latency.

---

## 3. Progress Overview

### Phase 1 — Pygame Face ✅

Built the core rendering layer: a full-screen Pygame window with a robot face supporting 7 expressions (neutral, happy, sad, surprised, angry, sleepy, wink), automatic blinking on a random timer, and keyboard shortcuts (keys `1`–`7` to switch expression, `Q` to quit).

**Decision:** Expressions are drawn procedurally with Pygame primitives rather than loaded from sprite sheets, keeping the asset footprint minimal and the rendering resolution-independent.

### Phase 2 — State Machine ✅

Introduced `robot_state.py` implementing a simple FSM with four states: `IDLE`, `GREETING`, `GAME`, and `QR`. Transitions are timer-driven and triggered by the presence or absence of a detected face. This decouples the "what should MochiBot do next" logic from rendering.

### Phase 3 — Webcam + Face Detection ✅

Integrated OpenCV for webcam capture and MediaPipe Face Detection (Tasks API v0.10) to locate faces in each frame. The detector returns a normalised `(x, y)` position (0.0–1.0) representing the face centre, which downstream code maps to screen coordinates.

**Decision:** Migrated to the MediaPipe **Tasks API** (v0.10+) rather than the legacy `mp.solutions` interface, which is deprecated. This required using `FaceDetector` from `mediapipe.tasks.python.vision` and adapting the result format.

**Workaround:** The MediaPipe model file path must not contain non-ASCII characters. Because the project lives under a Japanese-character directory path (`デスクトップ`), the `.tflite` model is loaded via a temporary ASCII-safe copy at runtime.

### Phase 4 — Eye Tracking ✅

Connected the `VisionTracker` output to `face_renderer.py`. Eye pupils now follow the detected face position using **linear interpolation (lerp)** each frame, producing smooth, natural-looking movement. When no face is detected, the eyes drift slowly in a gentle idle animation to keep the robot looking alive.

**Decision:** Lerp factor is tuned in `config.py` so the eyes lag slightly behind the face — this feels more organic than instant snapping.

---

## 4. Remaining Work

| Phase | Description | Status |
|-------|-------------|--------|
| **Phase 5** | Audio — play WAV/MP3 greetings; graceful no-op if files missing | Not started |
| **Phase 6** | Jankenpon — keyboard R/S/P input, random robot choice, result expression | Not started |
| **Phase 7** | QR code display — show `assets/qr/company_qr.png` + Japanese text overlay | Not started |

All three phases are self-contained and follow the same pattern: implement in the dedicated module, integrate into the state machine, validate that missing assets do not crash the app.

---

## 5. Key Technical Decisions

1. **MediaPipe Tasks API (v0.10)** — adopted the current, non-deprecated interface from the start to avoid a future migration burden.

2. **ASCII path workaround** — the Japanese filesystem path (`デスクトップ`) breaks MediaPipe's internal model loader. A runtime copy to a temp directory with an ASCII path sidesteps this without changing the project location.

3. **Background thread for vision** — keeping webcam capture and ML inference in a separate thread ensures the Pygame render loop never blocks on camera I/O or model inference.

4. **Lerp-based eye smoothing** — instead of directly mapping face coordinates to pupil position, a lerp with a configurable factor in `config.py` provides a natural lag that makes the robot feel responsive yet organic.

5. **Graceful asset degradation** — the rules enforced in `CLAUDE.md` mandate that missing sound files, images, or the QR asset must never crash the application. All asset loads are wrapped with fallback behaviour so the demo runs even on a bare machine.

---

## 6. Exhibition Readiness Checklist

### Must-have before exhibition

- [ ] Complete Phase 5 — add greeting sound files to `assets/sounds/`
- [ ] Complete Phase 6 — implement and validate Jankenpon game
- [ ] Complete Phase 7 — add `assets/qr/company_qr.png` and Japanese text overlay
- [ ] Set `FULLSCREEN = True` in `config.py`
- [ ] Validate all phases on the **exhibition hardware** (camera index, screen resolution)
- [ ] Confirm webcam is detected correctly (`cv2.VideoCapture(0)` or correct index)

### Nice-to-have

- [ ] Tune lerp factor and idle animation speed for the exhibition display distance
- [ ] Add a screensaver / attract loop if no face is detected for > 30 s
- [ ] Test in the actual lighting conditions of the exhibition booth

### Deployment

- [ ] Run `python main.py` on clean boot — no terminal should be visible to visitors
- [ ] Confirm app auto-starts if required (Task Scheduler / systemd)
- [ ] Final commit on `feature/phase-7`, merge to `main`, tag `v1.0-exhibition`

---

*Report generated on 2026-04-21 — MochiBot project, Guillaume Lopez*
