# MochatBot V2 — Phases

> Source: `mochatbot_v2_agent_prompt.md` (uploaded 2026-05-01).
> Goal: evolve MochiBot V1 into MochatBot V2 — a simple, cute, voice-ready booth robot.
> Rule: one phase at a time, stop at every ✋ PAUSE.

---

## Phase 1 — Clean Project Foundation
- [x] 1.1 add `requirements.txt`
- [x] 1.2 update `Makefile` to use `pip install -r requirements.txt`
- [x] 1.3 add `.env.example`
- [x] 1.4 extend `config.py` to read env vars (`MOCHI_MODEL`, `OPENAI_API_KEY`, `MOCHI_FULLSCREEN`, `MOCHI_TTS_PROVIDER`, `MOCHI_AUDIO_OUTPUT_DIR`)
- [x] 1.5 add `README.md` (description, install, run, keyboard controls, V2 goal, architecture)
- [x] 1.6 keep default behavior unchanged (`python main.py` still works, keyboard still works, tests still pass)
- [ ] ✋ PAUSE — `make install`, `make run`, `make test`

## Phase 2 — Add Central MochiState
- [x] 2.1 create `mochi_state.py` with `MochiState` dataclass (expression, is_listening, is_thinking, is_speaking, current_user_text, current_bot_text, current_audio_path, last_error)
- [x] 2.2 instantiate in `main.py`, keep keyboard controls working
- [x] 2.3 add `tests/test_mochi_state.py` (defaults + updates)
- [ ] ✋ PAUSE — app runs, keyboard works, tests pass

## Phase 3 — Add MochiController
- [ ] 3.1 create `controllers/` package with `mochi_controller.py`
- [ ] 3.2 `MochiController` resolves expression from state (error→surprised, speaking→talking, thinking→sleepy, listening→curious, else→state.expression)
- [ ] 3.3 update `main.py` to use controller
- [ ] 3.4 add `tests/test_mochi_controller.py`
- [ ] ✋ PAUSE — app runs, expressions still mappable

## Phase 4 — Add `talking` Expression and Mouth Animation
- [ ] 4.1 add `talking` to valid expressions, `mouth_open` field, sine-wave update
- [ ] 4.2 update `_draw_mouth()` for talking
- [ ] 4.3 update renderer tests
- [ ] ✋ PAUSE — talking mouth moves smoothly

## Phase 5 — Refactor Main Loop into App Class
- [ ] 5.1 create `app.py` with `MochiApp` class (init, run, quit)
- [ ] 5.2 reduce `main.py` to `MochiApp().run()`
- [ ] 5.3 keep keyboard, hint overlay, FPS, behavior unchanged
- [ ] ✋ PAUSE — `python main.py` still works

## Phase 6 — Add DialogueService
- [ ] 6.1 create `prompts/mochabot_system.txt`
- [ ] 6.2 create `services/dialogue_service.py` (OpenAI Responses API, model from config, max 25 tokens, fallback on error)
- [ ] 6.3 add sanitization (max ~12 words)
- [ ] 6.4 add tests with mock OpenAI client (normal reply / empty / exception / long output)
- [ ] ✋ PAUSE — tests pass without API key

## Phase 7 — Add Non-Blocking Dialogue Queue
- [ ] 7.1 create `services/dialogue_worker.py` with input/output queues + daemon thread
- [ ] 7.2 wire in `app.py` (start on init, stop on quit)
- [ ] 7.3 temporary key `T` simulates user → thinking → reply → brief speaking
- [ ] 7.4 tests with fake DialogueService
- [ ] ✋ PAUSE — pressing T doesn't freeze animation

## Phase 8 — Add Text Display Overlay for Debug
- [ ] 8.1 add `MOCHI_DEBUG_OVERLAY` env var
- [ ] 8.2 render state / user text / bot text / last error subtly
- [ ] ✋ PAUSE — overlay visible in dev, hidden in exhibition

## Phase 9 — Add TTSService Interface
- [ ] 9.1 create `services/tts_service.py` (abstract `TTSService` + `FakeTTSService`)
- [ ] 9.2 ensure output dir is created
- [ ] 9.3 tests for FakeTTSService and dir creation
- [ ] ✋ PAUSE — runs without real TTS

## Phase 10 — Add AudioPlayer
- [ ] 10.1 create `services/audio_player.py` (pygame mixer wrapper)
- [ ] 10.2 wire into app: audio start → `is_speaking=True`, end → idle/happy
- [ ] 10.3 tests with mocked mixer
- [ ] ✋ PAUSE — no freeze during playback, returns to idle

## Phase 11 — Add STTService Placeholder
- [ ] 11.1 create `services/stt_service.py` (abstract + `KeyboardSTTService`)
- [ ] 11.2 wire L/T key → listening → submit → thinking
- [ ] ✋ PAUSE — full simulated flow works without freezing

## Phase 12 — Full Dev Flow Integration
- [ ] 12.1 verify state transitions: idle → listening → thinking → speaking → idle
- [ ] 12.2 add timeout fallback for slow workers
- [ ] 12.3 add error fallback paths everywhere
- [ ] 12.4 ensure ESC/Q quits cleanly, worker stops cleanly
- [ ] 12.5 lightweight logging
- [ ] ✋ PAUSE — repeat 5+ cycles without crash

## Phase 13 — Real TTS Provider Integration
- [ ] 13.1 ⚠️ if provider details missing, ASK and STOP
- [ ] 13.2 implement provider in `TTSService` (keep `FakeTTSService` as fallback)
- [ ] 13.3 save audio files to configured output dir
- [ ] 13.4 handle network/empty-audio errors
- [ ] 13.5 use a worker if generation is slow
- [ ] ✋ PAUSE — TTS audio plays, animation matches duration

## Phase 14 — Real STT Integration
- [ ] 14.1 ⚠️ if STT provider unspecified, ASK and STOP
- [ ] 14.2 implement push-to-talk `listen_once()`
- [ ] 14.3 add visual listening state, error fallback
- [ ] 14.4 don't block render loop
- [ ] ✋ PAUSE — full voice flow works end-to-end

## Phase 15 — Exhibition Mode Polish
- [ ] 15.1 fullscreen mode + hide debug overlay
- [ ] 15.2 idle micro-animations + random blink timing
- [ ] 15.3 error recovery + startup animation
- [ ] 15.4 config for screen size and FPS
- [ ] 15.5 reliable startup/shutdown, no API key in logs
- [ ] 15.6 (optional) `--dev`, `--exhibition`, `--no-ai` CLI flags
- [ ] ✋ PAUSE — 10-minute soak run, ready for booth

---

## V1 Phases — completed (archived from previous TASKS.md)

V1 phases 1–7 (visage Pygame, state machine, webcam, eye tracking, audio, jankenpon, QR code) were completed before V2 began. See git history on `dev` and `feature/phase-1..7` branches.
