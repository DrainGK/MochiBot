# Prompt — MochiBot Project Report

You are a technical writer. Generate a clear, well-structured project report for **MochiBot** based on the context below.

---

## Context

### Project vision (from setup_prompt.md)

MochiBot is a **Minimum Valuable Robot** — a cute local desktop robot-face demo built for a company exhibition in Japan.

Goals:
- Show an animated robot face on a full-screen display
- Detect people in front of a webcam and react
- Move eyes toward the detected person
- Play short Japanese voice/sound lines
- Let visitors play Jankenpon (rock-paper-scissors)
- Display a QR code or company message after interaction

Constraints: fully offline, no cloud AI, no speech recognition in V1. Cute, stable, fast.

Stack: Python 3.10+, Pygame, OpenCV, MediaPipe, Pillow

---

### Architecture (from CLAUDE.md)

| File | Role |
|------|------|
| `main.py` | Entry point, Pygame loop, event handling |
| `config.py` | Global constants (screen size, colors, timing) |
| `face_renderer.py` | Draws the robot face and all expressions |
| `robot_state.py` | State machine (IDLE → GREETING → GAME → QR) |
| `vision.py` | Webcam capture + MediaPipe face detection |
| `audio.py` | WAV/MP3 playback (Phase 5) |
| `janken.py` | Rock-Paper-Scissors logic (Phase 6) |
| `assets/` | Sounds, expression GIFs, QR image |

Rules enforced: one phase at a time, no crashes on missing assets, always on `feature/phase-X` branch, commit only when code runs.

---

### Progress (from TASKS.md)

#### Phase 1 — Pygame Face ✅
- [x] 1.1 Full-screen Pygame window
- [x] 1.2 Face with eyes and mouth (7 expressions: idle, happy, curious, surprised, sleepy, win, lose)
- [x] 1.3 Automatic blinking
- [x] 1.4 Keyboard controls (keys 1–7 for expressions, Q to quit)
- [ ] ✋ PAUSE — visual validation pending

#### Phase 2 — State Machine ✅
- [x] 2.1 Created robot_state.py
- [x] 2.2 Transitions: idle → greeting (3s auto) → game → QR (10s auto) → idle
- [ ] ✋ PAUSE — manual transition testing pending

#### Phase 3 — Webcam ✅
- [x] 3.1 Open webcam with OpenCV
- [x] 3.2 Detect face with MediaPipe Tasks API (v0.10+)
- [x] 3.3 Return normalized x/y position [0.0, 1.0]
- [ ] ✋ PAUSE — webcam detection validation pending

#### Phase 4 — Eye Tracking ✅
- [x] 4.1 Connect vision.py to face_renderer.py
- [x] 4.2 Eyes follow detected face (with smooth lerp)
- [x] 4.3 Slow idle drift when no face is detected
- [ ] ✋ PAUSE — eye tracking feel validation pending

#### Phase 5 — Audio ⬜
- [ ] 5.1 Play WAV/MP3 files
- [ ] 5.2 No crash if file missing

#### Phase 6 — Jankenpon ⬜
- [ ] 6.1 R/S/P keyboard choice
- [ ] 6.2 Robot picks randomly
- [ ] 6.3 Show result + change expression

#### Phase 7 — QR Code ⬜
- [ ] 7.1 Display assets/qr/company_qr.png
- [ ] 7.2 Display Japanese text

---

## Report instructions

Write the report in **English** (or French if preferred). Structure it as follows:

1. **Executive Summary** — 2–3 sentences on what MochiBot is and its purpose.

2. **Technical Architecture** — describe the module breakdown, the event loop design, and the threading model (VisionTracker runs in a background thread).

3. **Progress Overview** — for each completed phase, explain what was built and any technical decisions worth noting (e.g. MediaPipe v0.10 Tasks API migration, ASCII path workaround for Japanese filesystem, smoothed eye tracking with lerp).

4. **Remaining Work** — what phases are left and what they involve.

5. **Key Technical Decisions** — list 3–5 notable engineering choices made during development.

6. **Exhibition Readiness Checklist** — a simple checklist of what needs to be done before the exhibition (set FULLSCREEN=True, add sound files, add QR image, validate on exhibition hardware, etc.).

Keep the tone professional but accessible. Avoid unnecessary jargon. Use tables and bullet points where appropriate.
