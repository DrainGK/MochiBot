# MochiBot Setup Prompt

You are helping me build **MochiBot**, a cute local desktop robot-face demo for a company exhibition in Japan.

## Goal

Build a simple software robot face that runs locally on a computer.

The robot should:
- show a cute animated face on a screen
- detect when a person is in front of the webcam
- move its eyes toward the person
- blink, smile, and react
- play short voice/sound lines
- optionally play Jankenpon
- show a QR code or company message after interaction

This is a **Minimum Valuable Robot**, not a complex humanoid robot.

## Recommended stack

Use:

```txt
Python
Pygame
OpenCV
MediaPipe
Pillow
```

## Project structure

Create this structure:

```txt
mochibot/
  main.py
  config.py
  robot_state.py
  face_renderer.py
  vision.py
  audio.py
  janken.py
  assets/
    sounds/
    expressions/
    qr/
  data/
    expressions.csv
  README.md
```

## Step 1: Create the environment

Use Python 3.10+.

Install dependencies:

```bash
pip install pygame opencv-python mediapipe pillow numpy
```

# config.py — constantes globales
SCREEN_WIDTH = 1920
SCREEN_HEIGHT = 1080
FPS = 60
FACE_COLOR = (80, 180, 220)

## Step 2: Build the face first

Before webcam or AI, create a full-screen Pygame window.

The face should have:
- two big round eyes
- a small mouth
- blinking
- idle movement
- expression modes:
  - idle
  - happy
  - curious
  - surprised
  - sleepy
  - win
  - lose

## Step 3: Add keyboard controls

For testing, add keyboard shortcuts:

```txt
1 = idle
2 = happy
3 = curious
4 = surprised
5 = sleepy
6 = win
7 = lose
SPACE = blink
Q = quit
```

## Step 4: Add webcam detection

Use OpenCV + MediaPipe.

Detect:
- person present: true/false
- face position x/y
- attention time

Use this to move the eyes.

## Step 5: Add robot behavior

Create a simple state machine:

```txt
idle
noticed_person
greeting
inviting_game
playing_janken
reacting
showing_qr
cooldown
```

Rules:

```txt
No person -> idle
Person detected -> eyes follow
Person stays 2 sec -> smile
Person stays 3 sec -> greeting sound
Person stays 5 sec -> invite Jankenpon
After game -> reaction + QR
After 10 sec -> idle
```

## Step 6: Add sounds

Use pre-recorded Japanese lines first.

Example lines:

```txt
こんにちは！
見つけました！
ぼくとじゃんけんしませんか？
最初はグー、じゃんけんぽん！
やった！
まけちゃった…
詳しくはこちらです！
```

## Step 7: Polish for exhibition

Add:
- fullscreen mode
- company logo
- QR code
- auto restart if no interaction
- simple config file
- offline operation

## Important constraints

Do not over-engineer.
Do not add cloud AI in V1.
Do not add speech recognition in V1.
Make it cute, stable, and fast.
