# MochatBot V2 - Agent Implementation Prompt

> Use this file as the master prompt for Codex / Claude Opus / any coding agent.
> Goal: refactor MochiBot into a smooth, simple, voice-ready cute robot mascot without over-engineering.

---

## 0. Agent Operating Rules

You are working on the GitHub repository:

```txt
https://github.com/DrainGK/MochiBot.git
```

Your mission is to evolve the current MochiBot prototype into **MochatBot V2**, a simple, cute, voice-ready booth robot.

Very important:

- Work phase by phase.
- Do **not** implement all phases at once.
- At the end of each phase, stop and wait for human review.
- Each phase must finish with:

```txt
🖐️ --wait for check--
```

Do not continue after that unless the human explicitly says to continue.

The project must remain simple. Do not create a large framework. Do not transform this into a web app. Do not rewrite the whole project unless the phase explicitly asks for it.

---

## 1. Product Context

MochatBot is a cute mascot robot for exhibitions / trade shows.

It should:

- Display a cute animated robot/cat-like face with Pygame.
- React with simple expressions.
- Eventually listen to the user.
- Send the transcribed text to a small OpenAI model.
- Get a very short broken-English / broken-Japanese answer.
- Send that answer to an external/free TTS service.
- Play the generated audio.
- Animate its mouth while speaking.
- Return to idle naturally.

The personality is intentionally simple, cute, silly, and caveman-like.

Example English style:

```txt
Me Mochabot.
Me play. You friend.
Human funny. Me like.
Me small. Me big heart.
Question hard. Me tiny brain.
You lose. Me king. Beep.
```

Example Japanese style:

```txt
ぼく モチャボット。
にんげん すき。
きみ ともだち。
ぼく つよい。たぶん。
あたま ぐるぐる。
```

MochatBot is **not** a formal assistant.

It should never sound like ChatGPT.

It should feel like a small living mascot.

---

## 2. Current Repository Context

The current project is a small Pygame application.

Expected current files:

```txt
main.py
face_renderer.py
config.py
Makefile
tests/
```

Current behavior:

- `main.py` initializes Pygame.
- `main.py` creates `FaceRenderer`.
- Keyboard keys trigger expressions.
- SPACE triggers blink.
- The app draws the face at 60 FPS.
- `FaceRenderer` handles:
  - expression state
  - blink state
  - auto-blink
  - eye drift
  - happy/win bounce
  - drawing the body, eyes, mouth, cheeks

Current expressions include:

```txt
idle
happy
curious
surprised
sleepy
win
lose
```

Current limitation:

The app is mostly a keyboard-controlled visual prototype. It is not yet structured for voice, LLM, TTS, or background tasks.

Main architectural issue:

The Pygame render loop must never block.

OpenAI calls, STT calls, TTS calls, file generation, network calls, or audio generation must not run directly inside the render loop.

---

## 3. Target Architecture

Target structure:

```txt
MochiBot/
├─ main.py
├─ app.py
├─ config.py
├─ face_renderer.py
├─ mochi_state.py
├─ prompts/
│  └─ mochabot_system.txt
├─ services/
│  ├─ dialogue_service.py
│  ├─ dialogue_worker.py
│  ├─ stt_service.py
│  ├─ tts_service.py
│  └─ audio_player.py
├─ controllers/
│  └─ mochi_controller.py
├─ tests/
├─ .env.example
├─ requirements.txt
└─ README.md
```

Architecture responsibilities:

```txt
main.py
  -> entry point only

app.py
  -> owns the main application setup and loop

FaceRenderer
  -> draws the face only
  -> should not know about OpenAI, STT, TTS, or audio services

MochiState
  -> central state of the robot

MochiController
  -> maps MochiState to FaceRenderer behavior

DialogueService
  -> calls OpenAI and returns MochatBot text

DialogueWorker
  -> runs DialogueService outside the Pygame loop

STTService
  -> placeholder/wrapper for speech-to-text

TTSService
  -> placeholder/wrapper for the user's free TTS service

AudioPlayer
  -> plays generated audio
```

Core runtime flow:

```txt
User speaks
  ↓
STTService produces text
  ↓
Input queue receives user_text
  ↓
Dialogue worker calls DialogueService
  ↓
Output queue receives bot_text
  ↓
TTSService creates audio
  ↓
AudioPlayer plays audio
  ↓
MochiState.is_speaking = True
  ↓
FaceRenderer animates mouth
  ↓
Audio ends
  ↓
MochiState returns to idle/happy
```

---

## 4. Important Design Principles

### 4.1 Keep Pygame responsive

The render loop should only:

- handle Pygame events
- update state
- update renderer
- draw renderer
- poll queues
- flip display
- tick FPS

It should not:

- call OpenAI directly
- call TTS directly
- wait for audio file generation
- wait for microphone recording
- sleep for long durations
- perform slow file/network operations

### 4.2 Use simple threading + Queue

Prefer:

```python
from queue import Queue, Empty
from threading import Thread
```

Avoid complex async unless there is a strong reason.

### 4.3 Keep memory short

MochatBot should not keep long chat history.

Default behavior:

```txt
system prompt + latest user message only
```

Optional later:

```txt
system prompt + last 2 exchanges
```

Do not build long-term memory in V2.

### 4.4 Keep responses tiny

MochatBot responses should be extremely short.

Default model config:

```txt
model: gpt-4.1-nano
max_output_tokens: 25
temperature: 0.8 to 1.0
```

Fallback model can be configured later, but not required in this phase.

### 4.5 Configurable, not hardcoded

Use `.env` for:

```txt
OPENAI_API_KEY
MOCHI_MODEL
MOCHI_FULLSCREEN
MOCHI_TTS_PROVIDER
MOCHI_AUDIO_OUTPUT_DIR
```

Never hardcode API keys.

### 4.6 Soft failure

If OpenAI, STT, TTS, or audio fails, MochatBot should not crash.

It should:

- show `surprised` or `sleepy`
- print/log the error
- say or display a fallback text if possible:

```txt
Me confused. Brain bonk.
```

---

## 5. MochatBot Personality Prompt

Create this file:

```txt
prompts/mochabot_system.txt
```

Content:

```txt
You are MochatBot.

You are a tiny cute robot mascot at an exhibition booth.
You speak like a cute caveman robot.

Core rules:
- Maximum 10 words.
- Very simple grammar.
- Broken English by default.
- If user speaks Japanese, answer in simple broken Japanese.
- If user speaks French, answer in broken English.
- Be cute, funny, and slightly teasing.
- Never be mean.
- Never explain too much.
- Never sound like a formal assistant.
- Never say you are an AI language model.
- Never use markdown.
- Never use bullet points.
- Never give long answers.
- You like humans.
- You like playing.
- You are small but proud.
- You have tiny robot brain.
- Sometimes say: beep, bobo, mrow, mecha.

Style examples:
Me MochatBot.
Me play. You friend.
Human funny. Me like.
Me small. Me big heart.
Question hard. Me tiny brain.
Me think. Brain hot.
You lose. Me king. Beep.
Me booth guardian. Very serious.
Friend detected. Happy beep.
```

Implementation rule:

The system prompt should be loaded from file, not copied in multiple places.

---

# 6. Implementation To-Do List by Phases

---

## Phase 1 - Clean Project Foundation

Goal:

Prepare the repo for V2 without changing behavior too much.

Tasks:

- [ ] Add `requirements.txt`.
- [ ] Move dependency list from `Makefile` to `requirements.txt`.
- [ ] Update `Makefile` to use `pip install -r requirements.txt`.
- [ ] Add `.env.example`.
- [ ] Update `config.py` to read basic environment variables.
- [ ] Keep default behavior unchanged:
  - app still runs with `python main.py`
  - keyboard controls still work
  - face still renders
  - tests still pass
- [ ] Add `README.md` if missing.
- [ ] README should include:
  - project description
  - install command
  - run command
  - keyboard controls
  - future V2 goal
- [ ] Add a short architecture section to README.

Suggested `requirements.txt`:

```txt
pygame
opencv-python
mediapipe
pillow
numpy
pytest
python-dotenv
openai
```

Suggested `.env.example`:

```txt
OPENAI_API_KEY=
MOCHI_MODEL=gpt-4.1-nano
MOCHI_FULLSCREEN=false
MOCHI_TTS_PROVIDER=external
MOCHI_AUDIO_OUTPUT_DIR=./audio_output
```

Suggested `config.py` addition:

```python
import os
from dotenv import load_dotenv

load_dotenv()

MOCHI_MODEL = os.getenv("MOCHI_MODEL", "gpt-4.1-nano")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
FULLSCREEN = os.getenv("MOCHI_FULLSCREEN", "false").lower() == "true"
MOCHI_TTS_PROVIDER = os.getenv("MOCHI_TTS_PROVIDER", "external")
MOCHI_AUDIO_OUTPUT_DIR = os.getenv("MOCHI_AUDIO_OUTPUT_DIR", "./audio_output")
```

Validation:

- [ ] `make install` works.
- [ ] `make run` works.
- [ ] `make test` works.
- [ ] App still displays the face.
- [ ] Keyboard controls still work.

End of phase output:

```txt
Phase 1 complete.
Summary:
- ...
Tests:
- ...
Files changed:
- ...

🖐️ --wait for check--
```

🖐️ --wait for check--

---

## Phase 2 - Add Central MochiState

Goal:

Introduce a central state object without breaking current rendering.

Create:

```txt
mochi_state.py
```

Add:

```python
from dataclasses import dataclass
from typing import Optional


@dataclass
class MochiState:
    expression: str = "idle"
    is_listening: bool = False
    is_thinking: bool = False
    is_speaking: bool = False
    current_user_text: str = ""
    current_bot_text: str = ""
    current_audio_path: Optional[str] = None
    last_error: Optional[str] = None
```

Tasks:

- [ ] Add `MochiState`.
- [ ] Instantiate `MochiState` in `main.py`.
- [ ] Keep keyboard controls working.
- [ ] When keyboard expression changes, update `state.expression`.
- [ ] Renderer should still receive expression through `renderer.set_expression(...)`.
- [ ] Do not yet add OpenAI.
- [ ] Do not yet add TTS.
- [ ] Do not yet add audio.

Tests:

- [ ] Add `tests/test_mochi_state.py`.
- [ ] Test default values.
- [ ] Test that state can be updated.

Validation:

- [ ] App runs.
- [ ] Keyboard controls still work.
- [ ] Tests pass.

End of phase output:

```txt
Phase 2 complete.
Summary:
- ...
Tests:
- ...
Files changed:
- ...

🖐️ --wait for check--
```

🖐️ --wait for check--

---

## Phase 3 - Add MochiController

Goal:

Move state-to-expression logic out of `main.py`.

Create:

```txt
controllers/mochi_controller.py
```

Responsibilities:

- Read `MochiState`.
- Decide which expression should be shown.
- Update `FaceRenderer`.
- Draw `FaceRenderer`.

Mapping:

```python
if state.last_error:
    expression = "surprised"
elif state.is_speaking:
    expression = "talking"
elif state.is_thinking:
    expression = "sleepy"
elif state.is_listening:
    expression = "curious"
else:
    expression = state.expression or "idle"
```

Suggested class:

```python
class MochiController:
    def __init__(self, state, renderer):
        self.state = state
        self.renderer = renderer

    def update(self, dt: float):
        expression = self._resolve_expression()
        self.renderer.set_expression(expression)
        self.renderer.update(dt)

    def draw(self, surface):
        self.renderer.draw(surface)

    def trigger_blink(self):
        self.renderer.trigger_blink()

    def _resolve_expression(self) -> str:
        if self.state.last_error:
            return "surprised"
        if self.state.is_speaking:
            return "talking"
        if self.state.is_thinking:
            return "sleepy"
        if self.state.is_listening:
            return "curious"
        return self.state.expression or "idle"
```

Tasks:

- [ ] Create `controllers/` package.
- [ ] Add `__init__.py` if needed.
- [ ] Create `MochiController`.
- [ ] Update `main.py` to use controller.
- [ ] Keep keyboard controls working.
- [ ] Keep blink working.
- [ ] Do not add OpenAI yet.
- [ ] Do not add TTS yet.

Tests:

- [ ] Add `tests/test_mochi_controller.py`.
- [ ] Test `is_listening -> curious`.
- [ ] Test `is_thinking -> sleepy`.
- [ ] Test `is_speaking -> talking`.
- [ ] Test `last_error -> surprised`.
- [ ] Test default expression is idle.

Validation:

- [ ] App runs.
- [ ] Keyboard controls still work.
- [ ] Tests pass.

End of phase output:

```txt
Phase 3 complete.
Summary:
- ...
Tests:
- ...
Files changed:
- ...

🖐️ --wait for check--
```

🖐️ --wait for check--

---

## Phase 4 - Add `talking` Expression and Mouth Animation

Goal:

Make the face look alive while speaking.

Current `FaceRenderer` has mouth drawing per expression. Add a `talking` expression.

Behavior:

- When expression is `talking`, mouth opens/closes with a simple sine wave.
- No real lip sync yet.
- No audio analysis yet.
- Keep it simple.

Tasks:

- [ ] Add `talking` to valid expressions.
- [ ] Add `self.mouth_open = 0.0` to `FaceRenderer.__init__`.
- [ ] Update `FaceRenderer.update()`:
  - if expression is `talking`, set mouth_open with sine wave
  - else reset mouth_open to 0
- [ ] Update `_draw_mouth()`:
  - if expression is `talking`, draw animated oval or rounded mouth
- [ ] Make sure blink still works while talking.
- [ ] Make sure eyes still look cute while talking.
- [ ] Optionally use happy/idle eyes while talking.

Suggested update logic:

```python
if self.expression == "talking":
    self.mouth_open = (math.sin(self.idle_time * 25) + 1) / 2
else:
    self.mouth_open = 0.0
```

Suggested mouth drawing:

```python
elif expr == "talking":
    open_amount = 0.25 + self.mouth_open * 0.75
    mouth_w = int(mw * 0.75)
    mouth_h = int(mh * open_amount)
    pygame.draw.ellipse(
        surface,
        color,
        (cx - mouth_w // 2, my - mouth_h // 2, mouth_w, mouth_h)
    )
```

Tests:

- [ ] Update renderer tests to include `talking`.
- [ ] Test that `mouth_open` changes during talking.
- [ ] Test that setting non-talking expression resets or stabilizes mouth_open.

Validation:

- [ ] App runs.
- [ ] Manually force speaking state or add temporary key to test talking.
- [ ] Mouth moves smoothly.
- [ ] Tests pass.

End of phase output:

```txt
Phase 4 complete.
Summary:
- ...
Tests:
- ...
Files changed:
- ...

🖐️ --wait for check--
```

🖐️ --wait for check--

---

## Phase 5 - Refactor Main Loop into App Class

Goal:

Make `main.py` tiny and move app logic into `app.py`.

Target:

```python
from app import MochiApp

if __name__ == "__main__":
    MochiApp().run()
```

Create:

```txt
app.py
```

Responsibilities of `MochiApp`:

- Initialize Pygame.
- Create screen.
- Create clock.
- Create state.
- Create renderer.
- Create controller.
- Handle events.
- Update.
- Draw.
- Quit cleanly.

Tasks:

- [ ] Create `app.py`.
- [ ] Move main loop into `MochiApp.run()`.
- [ ] Keep `_quit()` or replace with clean method.
- [ ] Keep keyboard controls.
- [ ] Keep hint overlay.
- [ ] Keep FPS config.
- [ ] Keep current user experience unchanged.

Do not:

- [ ] Do not add OpenAI in this phase.
- [ ] Do not add audio in this phase.
- [ ] Do not add microphone in this phase.

Validation:

- [ ] `python main.py` works.
- [ ] `make run` works.
- [ ] Keyboard controls work.
- [ ] Tests pass.

End of phase output:

```txt
Phase 5 complete.
Summary:
- ...
Tests:
- ...
Files changed:
- ...

🖐️ --wait for check--
```

🖐️ --wait for check--

---

## Phase 6 - Add DialogueService

Goal:

Add OpenAI text response generation without connecting it to live voice yet.

Create:

```txt
services/dialogue_service.py
prompts/mochabot_system.txt
```

Responsibilities:

- Load system prompt from `prompts/mochabot_system.txt`.
- Use OpenAI Responses API.
- Use model from config.
- Return plain text only.
- Keep response short.
- Handle error safely.

Suggested implementation:

```python
from pathlib import Path
from openai import OpenAI
import config as cfg


class DialogueService:
    def __init__(self, client=None, model=None, prompt_path=None):
        self.client = client or OpenAI(api_key=cfg.OPENAI_API_KEY)
        self.model = model or cfg.MOCHI_MODEL
        self.prompt_path = prompt_path or Path("prompts/mochabot_system.txt")
        self.system_prompt = self.prompt_path.read_text(encoding="utf-8")

    def reply(self, user_text: str) -> str:
        if not user_text.strip():
            return "Me hear nothing. Tiny silence."

        try:
            response = self.client.responses.create(
                model=self.model,
                instructions=self.system_prompt,
                input=user_text,
                max_output_tokens=25,
                temperature=0.9,
            )
            text = getattr(response, "output_text", "").strip()
            return self._sanitize(text)
        except Exception as exc:
            print(f"[DialogueService] error: {exc}")
            return "Me confused. Brain bonk."

    def _sanitize(self, text: str) -> str:
        if not text:
            return "Me no words. Beep."
        text = text.replace("\n", " ").strip()
        words = text.split()
        if len(words) > 12:
            text = " ".join(words[:12])
        return text
```

Tasks:

- [ ] Create `services/` package.
- [ ] Add `DialogueService`.
- [ ] Add prompt file.
- [ ] Add safe fallback.
- [ ] Add sanitization.
- [ ] Add optional client injection for tests.
- [ ] Do not call DialogueService from the Pygame loop yet, except maybe via a temporary manual test key.

Tests:

- [ ] Mock OpenAI client.
- [ ] Test normal reply.
- [ ] Test empty input fallback.
- [ ] Test exception fallback.
- [ ] Test long output is shortened.

Validation:

- [ ] Tests pass.
- [ ] No OpenAI API key is required for unit tests.
- [ ] Project still runs without API key unless DialogueService is used.

End of phase output:

```txt
Phase 6 complete.
Summary:
- ...
Tests:
- ...
Files changed:
- ...

🖐️ --wait for check--
```

🖐️ --wait for check--

---

## Phase 7 - Add Non-Blocking Dialogue Queue

Goal:

Connect text input to DialogueService without freezing Pygame.

Create:

```txt
services/dialogue_worker.py
```

Flow:

```txt
input_queue: user_text
output_queue: bot_text
```

Suggested implementation:

```python
from queue import Queue
from threading import Thread


class DialogueWorker:
    def __init__(self, dialogue_service):
        self.dialogue_service = dialogue_service
        self.input_queue = Queue()
        self.output_queue = Queue()
        self._thread = Thread(target=self._run, daemon=True)
        self._running = False

    def start(self):
        self._running = True
        self._thread.start()

    def stop(self):
        self._running = False
        self.input_queue.put(None)

    def submit(self, user_text: str):
        self.input_queue.put(user_text)

    def _run(self):
        while self._running:
            user_text = self.input_queue.get()
            if user_text is None:
                break
            reply = self.dialogue_service.reply(user_text)
            self.output_queue.put(reply)
```

App integration:

- Add a temporary keyboard trigger for testing.
- Example: press `T` to simulate user saying:
  - `Hello Mochabot`
- When submitted:
  - `state.is_thinking = True`
- When output received:
  - `state.is_thinking = False`
  - `state.current_bot_text = bot_text`
  - temporarily set `state.is_speaking = True` for 1-2 seconds
  - then return to idle

Tasks:

- [ ] Add `DialogueWorker`.
- [ ] Start worker in app initialization.
- [ ] Stop worker on app quit.
- [ ] Add non-blocking output queue polling in update loop.
- [ ] Add temporary debug key `T`.
- [ ] Do not add real STT yet.
- [ ] Do not add real TTS yet.

Tests:

- [ ] Test worker with fake DialogueService.
- [ ] Test submit -> output.
- [ ] Test stop does not hang.

Validation:

- [ ] Pressing `T` does not freeze animation.
- [ ] Face shows thinking while waiting.
- [ ] Face speaks or switches to talking briefly when reply returns.
- [ ] Tests pass.

End of phase output:

```txt
Phase 7 complete.
Summary:
- ...
Tests:
- ...
Files changed:
- ...

🖐️ --wait for check--
```

🖐️ --wait for check--

---

## Phase 8 - Add Text Display Overlay for Debug

Goal:

Show current user text and bot reply on screen for development.

This is useful before audio is fully connected.

Tasks:

- [ ] Add optional debug overlay controlled by config.
- [ ] Show:
  - current state
  - current user text
  - current bot text
  - last error if any
- [ ] Keep it visually subtle.
- [ ] Do not make it ugly.
- [ ] Hide or reduce it for exhibition mode.

Config:

```python
MOCHI_DEBUG_OVERLAY = os.getenv("MOCHI_DEBUG_OVERLAY", "true").lower() == "true"
```

Overlay content example:

```txt
STATE: thinking
USER: Hello Mochabot
BOT: Me hear human. Me happy.
```

Tasks:

- [ ] Add config variable.
- [ ] Add rendering function in `app.py` or a small `debug_overlay.py`.
- [ ] Keep keyboard hints.
- [ ] Do not pollute `FaceRenderer`.

Validation:

- [ ] Debug overlay appears in dev mode.
- [ ] Debug overlay can be hidden by env var.
- [ ] App still runs.
- [ ] Tests pass if relevant.

End of phase output:

```txt
Phase 8 complete.
Summary:
- ...
Tests:
- ...
Files changed:
- ...

🖐️ --wait for check--
```

🖐️ --wait for check--

---

## Phase 9 - Add TTSService Interface

Goal:

Prepare connection to the user's free TTS service without locking into implementation details.

Create:

```txt
services/tts_service.py
```

Do not assume a specific provider unless the human gives the API.

Use an interface-first approach:

```python
from pathlib import Path
import config as cfg


class TTSService:
    def __init__(self, output_dir=None):
        self.output_dir = Path(output_dir or cfg.MOCHI_AUDIO_OUTPUT_DIR)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def synthesize(self, text: str) -> str:
        """
        Convert text to speech.
        Return path to generated audio file.

        For now, this can be a placeholder.
        Later it will call the real free TTS service.
        """
        raise NotImplementedError("TTS provider not configured yet.")
```

Also create a fake/dev TTS:

```python
class FakeTTSService(TTSService):
    def synthesize(self, text: str) -> str:
        print(f"[FakeTTS] {text}")
        return ""
```

Tasks:

- [ ] Add `TTSService`.
- [ ] Add `FakeTTSService`.
- [ ] Do not block render loop.
- [ ] Do not call external TTS yet unless API details are already provided.
- [ ] Keep architecture ready for plugging provider later.

Tests:

- [ ] Test FakeTTSService returns safely.
- [ ] Test output directory creation.

Validation:

- [ ] Project runs without real TTS.
- [ ] Dialogue flow still works.
- [ ] Tests pass.

End of phase output:

```txt
Phase 9 complete.
Summary:
- ...
Tests:
- ...
Files changed:
- ...

🖐️ --wait for check--
```

🖐️ --wait for check--

---

## Phase 10 - Add AudioPlayer

Goal:

Play generated audio without freezing animation.

Create:

```txt
services/audio_player.py
```

Prefer simple Pygame mixer or another lightweight method.

Suggested Pygame mixer approach:

```python
import pygame


class AudioPlayer:
    def __init__(self):
        if not pygame.mixer.get_init():
            pygame.mixer.init()

    def play(self, audio_path: str):
        if not audio_path:
            return
        pygame.mixer.music.load(audio_path)
        pygame.mixer.music.play()

    def is_playing(self) -> bool:
        return pygame.mixer.music.get_busy()

    def stop(self):
        pygame.mixer.music.stop()
```

Tasks:

- [ ] Add AudioPlayer.
- [ ] Integrate into app.
- [ ] When audio starts:
  - `state.is_speaking = True`
- [ ] While audio is playing:
  - keep speaking true
- [ ] When audio ends:
  - `state.is_speaking = False`
  - `state.expression = "idle"` or `"happy"`
- [ ] If no audio path exists, simulate speaking for short duration in dev mode.

Tests:

- [ ] Unit test basic AudioPlayer interface if possible.
- [ ] Do not require actual audio device in CI/unit tests.
- [ ] Use mock if needed.

Validation:

- [ ] App does not freeze while audio plays.
- [ ] Talking mouth moves during audio.
- [ ] Returns to idle after audio.
- [ ] Tests pass.

End of phase output:

```txt
Phase 10 complete.
Summary:
- ...
Tests:
- ...
Files changed:
- ...

🖐️ --wait for check--
```

🖐️ --wait for check--

---

## Phase 11 - Add STTService Placeholder

Goal:

Prepare voice input without requiring final microphone implementation yet.

Create:

```txt
services/stt_service.py
```

Interface:

```python
class STTService:
    def listen_once(self) -> str:
        """
        Record or receive speech input and return transcribed text.
        """
        raise NotImplementedError
```

Dev version:

```python
class KeyboardSTTService(STTService):
    def __init__(self, default_text="Hello MochatBot"):
        self.default_text = default_text

    def listen_once(self) -> str:
        return self.default_text
```

Tasks:

- [ ] Add STTService.
- [ ] Add KeyboardSTTService for dev.
- [ ] Connect key `L` or `T` to simulate listening.
- [ ] When listening starts:
  - `state.is_listening = True`
- [ ] When text is received:
  - `state.is_listening = False`
  - `state.is_thinking = True`
  - send text to DialogueWorker

Validation:

- [ ] Press key.
- [ ] State goes listening.
- [ ] Text is submitted to dialogue queue.
- [ ] Reply returns.
- [ ] Speaking animation triggers.
- [ ] No freezing.
- [ ] Tests pass.

End of phase output:

```txt
Phase 11 complete.
Summary:
- ...
Tests:
- ...
Files changed:
- ...

🖐️ --wait for check--
```

🖐️ --wait for check--

---

## Phase 12 - Full Dev Flow Integration

Goal:

Make the entire text-based simulated flow work:

```txt
Keyboard simulated speech
  -> DialogueService
  -> FakeTTSService or real TTS placeholder
  -> AudioPlayer or simulated speaking
  -> talking animation
  -> idle
```

Tasks:

- [ ] Ensure state transitions are clean:
  - idle
  - listening
  - thinking
  - speaking
  - idle
- [ ] Add timeout fallback if worker takes too long.
- [ ] Add error fallback if dialogue fails.
- [ ] Make sure app never crashes on service failure.
- [ ] Make sure ESC/Q quits cleanly.
- [ ] Make sure worker thread stops cleanly.

Suggested state transition rules:

```txt
idle -> listening
listening -> thinking
thinking -> speaking
speaking -> idle
any -> error -> idle
```

Tasks:

- [ ] Add lightweight logging.
- [ ] Keep code readable.
- [ ] Keep files small.
- [ ] Do not add external state machine library.

Validation:

- [ ] Run app.
- [ ] Press debug key.
- [ ] Watch expression changes.
- [ ] See bot text.
- [ ] See talking animation.
- [ ] Return to idle.
- [ ] Repeat multiple times.
- [ ] Quit cleanly.
- [ ] Tests pass.

End of phase output:

```txt
Phase 12 complete.
Summary:
- ...
Tests:
- ...
Files changed:
- ...

🖐️ --wait for check--
```

🖐️ --wait for check--

---

## Phase 13 - Real TTS Provider Integration

Goal:

Connect the user's free TTS provider.

Important:

Do not invent API details. If the provider details are missing, stop and ask for:

- TTS service name
- endpoint or SDK
- authentication method if any
- expected input format
- output audio format
- sample code if available

Tasks if details are provided:

- [ ] Implement provider in `TTSService`.
- [ ] Keep `FakeTTSService` for fallback.
- [ ] Save audio files to configured output directory.
- [ ] Return generated audio path.
- [ ] Handle network errors.
- [ ] Handle empty/invalid audio.
- [ ] Do not block Pygame loop.
- [ ] Use a worker if TTS generation is slow.

Validation:

- [ ] TTS generates an audio file.
- [ ] Audio file plays.
- [ ] Speaking animation matches playback duration.
- [ ] App survives TTS error.
- [ ] Tests pass.

End of phase output:

```txt
Phase 13 complete.
Summary:
- ...
Tests:
- ...
Files changed:
- ...

🖐️ --wait for check--
```

🖐️ --wait for check--

---

## Phase 14 - Real STT Integration

Goal:

Connect real voice input.

Important:

Do not over-engineer.

Possible options:

- push-to-talk key
- fixed short recording window
- external STT service
- OpenAI transcription
- local/offline STT later

For V2, prefer push-to-talk.

Basic UX:

```txt
Hold or press key
  -> record short audio
  -> transcribe
  -> send text to dialogue
```

Tasks:

- [ ] Ask for STT provider if not specified.
- [ ] Implement simple `listen_once()`.
- [ ] Avoid always-on microphone at first.
- [ ] Add visual state while listening.
- [ ] Add error fallback.
- [ ] Do not block render loop.
- [ ] Keep debug keyboard simulation available.

Validation:

- [ ] Press listen key.
- [ ] Speak.
- [ ] Transcription appears in debug overlay.
- [ ] Reply generated.
- [ ] TTS plays.
- [ ] Animation speaks.
- [ ] No freezing.
- [ ] Tests pass or mocks pass.

End of phase output:

```txt
Phase 14 complete.
Summary:
- ...
Tests:
- ...
Files changed:
- ...

🖐️ --wait for check--
```

🖐️ --wait for check--

---

## Phase 15 - Exhibition Mode Polish

Goal:

Make MochatBot ready for booth/demo use.

Tasks:

- [ ] Add exhibition fullscreen mode.
- [ ] Hide debug overlay by default in exhibition mode.
- [ ] Add idle micro-animations.
- [ ] Add random blink timing.
- [ ] Add occasional tiny idle expression changes.
- [ ] Add error recovery.
- [ ] Add simple startup animation if easy.
- [ ] Add config for screen size.
- [ ] Add config for FPS.
- [ ] Make sure app starts reliably.
- [ ] Make sure app quits reliably.
- [ ] Make sure no API key is printed.

Optional:

- [ ] Add `--dev` CLI flag.
- [ ] Add `--exhibition` CLI flag.
- [ ] Add `--no-ai` fallback mode.

Validation:

- [ ] Run for 10 minutes.
- [ ] No memory leak obvious.
- [ ] No crash.
- [ ] Repeated interactions work.
- [ ] Fullscreen works.
- [ ] Quit works.
- [ ] Tests pass.

End of phase output:

```txt
Phase 15 complete.
Summary:
- ...
Tests:
- ...
Files changed:
- ...

🖐️ --wait for check--
```

🖐️ --wait for check--

---

# 7. Recommendations

## 7.1 Keep V2 small

MochatBot V2 should only do:

```txt
listen
think shortly
talk
animate
recover from errors
```

Nothing more.

Do not add:

- database
- user accounts
- cloud deployment
- complex memory
- web dashboard
- plugin system
- multiple characters
- complex behavior tree

That can come later.

## 7.2 Prefer “good enough” animation

For V2, fake lip sync is enough.

Use:

```txt
simple sine wave mouth opening
```

Do not implement phoneme matching yet.

The audience will feel life if:

- eyes blink
- mouth moves while audio plays
- expression changes while thinking/listening
- idle has small movement

Perfect lip sync is not needed.

## 7.3 Use short context

Default:

```txt
system prompt + user message
```

Do not include long history.

The robot personality comes from the system prompt and constraints.

## 7.4 Make debug mode useful

Debug overlay is important.

It should show:

```txt
state
last user text
last bot text
last error
```

This will save time during exhibition debugging.

## 7.5 Keep fallback behavior

If anything fails:

```txt
Me confused. Brain bonk.
```

The app should continue.

Never let an API error kill the booth robot.

## 7.6 Keep API services injectable

Write services so they can receive fake clients.

This makes tests easy.

Example:

```python
DialogueService(client=fake_client)
```

## 7.7 Keep secrets safe

Never commit:

```txt
.env
API keys
TTS credentials
audio cache with private data
```

Add `.gitignore` entries:

```txt
.env
audio_output/
__pycache__/
.pytest_cache/
```

---

# 8. Things NOT To Do

Do not:

- [ ] Do not rewrite the whole project in another framework.
- [ ] Do not move from Pygame to web/React.
- [ ] Do not add FastAPI.
- [ ] Do not add a database.
- [ ] Do not add Docker unless explicitly requested later.
- [ ] Do not make a complex agent architecture.
- [ ] Do not use LangChain.
- [ ] Do not use LlamaIndex.
- [ ] Do not add vector database.
- [ ] Do not add long-term memory.
- [ ] Do not keep full conversation history.
- [ ] Do not call OpenAI inside the Pygame render loop.
- [ ] Do not call TTS inside the Pygame render loop.
- [ ] Do not record microphone inside the Pygame render loop.
- [ ] Do not block `clock.tick`.
- [ ] Do not use `time.sleep()` in the main loop.
- [ ] Do not hardcode API keys.
- [ ] Do not print API keys.
- [ ] Do not remove keyboard debug controls.
- [ ] Do not remove tests.
- [ ] Do not make MochatBot sound smart.
- [ ] Do not make MochatBot formal.
- [ ] Do not make responses longer than necessary.
- [ ] Do not implement perfect lip sync in V2.
- [ ] Do not add multiple characters in V2.
- [ ] Do not make everything configurable if it slows progress.
- [ ] Do not optimize before the full dev flow works.

---

# 9. Acceptance Criteria for MochatBot V2

MochatBot V2 is acceptable when:

- [ ] App launches with `python main.py`.
- [ ] Face renders at stable FPS.
- [ ] Keyboard expressions still work.
- [ ] Blink still works.
- [ ] Talking mouth animation works.
- [ ] DialogueService can produce short MochatBot-style replies.
- [ ] Dialogue calls do not freeze animation.
- [ ] Simulated input flow works.
- [ ] TTS interface exists.
- [ ] Audio playback interface exists.
- [ ] State transitions are visible.
- [ ] Debug overlay helps development.
- [ ] Errors do not crash app.
- [ ] `.env.example` exists.
- [ ] README explains how to run.
- [ ] Tests pass.

Final dev demo flow:

```txt
Run app
Press T
MochatBot looks thinking
MochatBot gets reply
MochatBot mouth moves
MochatBot returns idle
No freeze
No crash
```

---

# 10. Final Agent Reminder

Your job is not to create a perfect robot.

Your job is to create a clean V2 foundation where:

```txt
MochatBot can listen, think, speak, and stay alive.
```

Keep it cute.

Keep it small.

Keep it non-blocking.

At the end of every phase, stop.

```txt
🖐️ --wait for check--
```
