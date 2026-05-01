# MochiBot / MochatBot

A cute mascot robot for exhibitions and trade-show booths. Renders an
animated face with Pygame, tracks visitors with a webcam (OpenCV +
MediaPipe), plays simple sounds, and runs a janken (rock/paper/scissors)
mini-game.

V1 (the current state) is a self-contained Pygame app driven by keyboard
and webcam. V2 (in progress on `feature/v2/phase-*` branches) extends it
into a voice-ready robot: STT → tiny OpenAI dialogue → TTS → animated
mouth — without ever blocking the render loop.

## Install

```bash
make install
# or
pip install -r requirements.txt
```

Copy `.env.example` to `.env` and fill in the values you need
(`OPENAI_API_KEY` is only required once V2 dialogue is wired up).

## Run

```bash
make run
# or
python main.py
```

Tests:

```bash
make test
```

## Keyboard controls

| Key       | Action                                                       |
| --------- | ------------------------------------------------------------ |
| `1`–`7`   | Set expression (curious, happy, excited, surprised, sleepy, shocked, sad) |
| `SPACE`   | Trigger blink                                                |
| `G`       | Greeting state                                               |
| `M`       | Game state (janken)                                          |
| `R`       | QR-code state                                                |
| `I`       | Idle state                                                   |
| `T`       | Cycle through TTS dialogue lines                             |
| `A`/`Z`/`E` (in GAME) | Janken: rock / scissors / paper                  |
| `Q` / `ESC` | Quit                                                       |

You can also play janken by showing your hand to the webcam.

## Environment variables

Defined in `.env` (see `.env.example`):

| Variable                  | Default            | Purpose                                  |
| ------------------------- | ------------------ | ---------------------------------------- |
| `OPENAI_API_KEY`          | _(none)_           | OpenAI key for V2 dialogue               |
| `MOCHI_MODEL`             | `gpt-4.1-nano`     | Tiny model used by `DialogueService`     |
| `MOCHI_FULLSCREEN`        | `false`            | Pygame fullscreen mode                   |
| `MOCHI_TTS_PROVIDER`      | `external`         | Selector for the TTS backend             |
| `MOCHI_AUDIO_OUTPUT_DIR`  | `./audio_output`   | Where generated TTS audio is written     |

## V2 goal

Make MochatBot listen, think briefly, speak with a cute caveman/robot
voice, and animate its mouth — staying simple and reliable enough to run
unattended at a booth.

Acceptance criteria (high level):

- App launches with `python main.py` and renders at stable FPS.
- Face renders all expressions; blink and talking mouth work.
- `DialogueService` produces short MochatBot-style replies via OpenAI.
- Dialogue calls run on a background thread; the render loop never
  blocks.
- TTS and audio playback have clean interfaces with safe fallbacks.
- Errors never crash the app — MochatBot reverts to `surprised` and
  carries on.

Phase-by-phase plan: see `TASKS.md`.

## Architecture (V1 today, V2 target)

V1 layout (current):

```
main.py            entry point, owns the Pygame loop
face_renderer.py   draws the face (eyes, mouth, cheeks, blink, drift)
robot_state.py     state machine (idle / greeting / game / qr)
vision.py          OpenCV + MediaPipe face & hand tracking
audio.py           plays sound effects from assets/sounds/
janken.py          rock-paper-scissors mini-game
qr_screen.py       QR-code display screen
tts.py             text-to-speech with offline mp3 cache
config.py          screen, colors, layout, blink, env vars
```

V2 target layout (added phase by phase, see `TASKS.md`):

```
main.py            tiny entry point only
app.py             MochiApp class owns the loop
mochi_state.py     central MochiState dataclass
controllers/
  mochi_controller.py
prompts/
  mochabot_system.txt
services/
  dialogue_service.py    OpenAI Responses API wrapper
  dialogue_worker.py     background thread + queues
  stt_service.py         speech-to-text
  tts_service.py         text-to-speech
  audio_player.py        pygame mixer wrapper
tests/             unit tests, mocks where possible
```

V2 keeps the rule: **never call OpenAI / STT / TTS / file or audio
generation directly inside the Pygame render loop**. Everything slow
runs on a worker thread and communicates through queues.

## License

Internal project — not yet licensed for public use.
