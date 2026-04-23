# MochiBot Beginner Build Prompt

Use this prompt when asking an AI coding assistant to help you build the project step by step.

---

I am a beginner/intermediate developer. Help me build a local desktop app called **MochiBot**.

It is a cute robot face for a company exhibition in Japan.

## Important

Explain every step simply.
Do not assume I know Pygame, OpenCV, or MediaPipe.
Give me one small task at a time.
After each task, give me the full code for the file we changed.
Prefer simple working code over perfect architecture.

## Final goal

The app should run locally on a computer and display a robot face in full screen.

The robot should:
1. show cute animated eyes and mouth
2. blink naturally
3. change expression
4. detect a person with webcam
5. move eyes toward the detected face
6. greet the person with a sound or text
7. optionally play Jankenpon
8. show a QR code/company message after interaction

## Build order

### Phase 1: Face only

Create `main.py` and `face_renderer.py`.

Requirements:
- open a Pygame window
- draw a cute robot face
- draw two big eyes
- draw a small mouth
- blink every few seconds
- allow keyboard expression changes

Expressions:
- idle
- happy
- curious
- surprised
- sleepy
- win
- lose

### Phase 2: State machine

Create `robot_state.py`.

Requirements:
- keep current mode
- keep current expression
- avoid repeating greeting too often
- allow transitions between idle, greeting, game, result, QR

### Phase 3: Webcam

Create `vision.py`.

Requirements:
- open webcam
- detect face using MediaPipe
- return face position between 0.0 and 1.0
- return whether a person is detected
- handle webcam errors gracefully

### Phase 4: Eye tracking

Connect `vision.py` to `face_renderer.py`.

Requirements:
- if face is left, eyes look left
- if face is right, eyes look right
- if no face, eyes slowly idle

### Phase 5: Voice and sound

Create `audio.py`.

Requirements:
- play WAV/MP3 files
- no crash if sound file is missing
- add cute short voice lines later

### Phase 6: Jankenpon

Create `janken.py`.

Do not start 6b before 6a

### Phase 6a: clavier

- user chooses with keyboard:
  - R = rock
  - S = scissors
  - P = paper
- robot randomly chooses
- show result
- change face expression

### Phase 6b: gesture

- detect hand gesture with MediaPipe Hands


### Phase 7: QR/company screen

Add a final screen after interaction.

Requirements:
- show QR image from `assets/qr/company_qr.png`
- show short text:
  - このデモはAIで動いています
  - 詳しくはこちら

## Coding style

Use simple Python.
Use classes only where useful.
Add comments.
Avoid complex abstractions.
Make it easy to modify expressions.

## First task

Start by creating Phase 1:
- `main.py`
- `face_renderer.py`
- a working Pygame face
- keyboard controls
