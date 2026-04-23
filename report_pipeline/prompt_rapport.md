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

Go to @TASKS.md and report the done tasks.

---

## Report instructions

Write the report in **English**. Structure it as follows:

1. **Executive Summary** — 2–3 sentences on what MochiBot is and its purpose.

2. **Technical Architecture** — describe the module breakdown, the event loop design, and the threading model (VisionTracker runs in a background thread).

3. **Progress Overview** — for each completed phase, explain what was built and any technical decisions worth noting (e.g. MediaPipe v0.10 Tasks API migration, ASCII path workaround for Japanese filesystem, smoothed eye tracking with lerp).

4. **Remaining Work** — what phases are left and what they involve.

5. **Key Technical Decisions** — list 3–5 notable engineering choices made during development.

6. **Exhibition Readiness Checklist** — a simple checklist of what needs to be done before the exhibition (set FULLSCREEN=True, add sound files, add QR image, validate on exhibition hardware, etc.).

Keep the tone professional but accessible. Avoid unnecessary jargon. Use tables and bullet points where appropriate.