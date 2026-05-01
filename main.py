import pygame
import sys
import time
import config as cfg
from face_renderer import FaceRenderer
from robot_state import RobotState, State
from mochi_state import MochiState
from controllers.mochi_controller import MochiController
from vision import VisionTracker
from audio import AudioManager
from janken import JankenGame
from qr_screen import QRScreen
from tts import TTSManager

KEY_EXPRESSIONS = {
    pygame.K_1: "curious",
    pygame.K_2: "happy",
    pygame.K_3: "excited",
    pygame.K_4: "surprised",
    pygame.K_5: "sleepy",
    pygame.K_6: "shocked",
    pygame.K_7: "sad",
}

# Janken keyboard shortcuts (only active in GAME state)
KEY_JANKEN = {
    pygame.K_a: "rock",
    pygame.K_z: "scissors",
    pygame.K_e: "paper",
}

# Dialogue keys cycled by pressing T (in order)
DIALOGUE_CYCLE = ["hello", "how_are_you", "play", "vnext"]

HINT_LINES = [
    "1-7=expression  SPACE=blink  Q=quit  T=speak",
    "G=greeting  M=game  R=qr  I=idle",
    "Janken: A=rock  Z=scissors  E=paper  (or show hand to camera)",
]

# Eye tracking
EYE_LERP      = 8.0
NO_FACE_DELAY = 2.0

# After a hand gesture triggers janken, ignore further gestures for this long
HAND_COOLDOWN = 2.0

# Minimum delay between automatic TTS greetings on face detection
GREET_COOLDOWN = 15.0


def main():
    pygame.init()

    # Detect actual screen resolution and override config
    info = pygame.display.Info()
    if cfg.FULLSCREEN:
        flags = pygame.FULLSCREEN
        cfg.SCREEN_WIDTH  = info.current_w
        cfg.SCREEN_HEIGHT = info.current_h
    else:
        margin = 60
        cfg.SCREEN_WIDTH  = min(cfg.SCREEN_WIDTH,  info.current_w  - margin)
        cfg.SCREEN_HEIGHT = min(cfg.SCREEN_HEIGHT, info.current_h  - margin)
        flags = 0
    cfg.FACE_CX = cfg.SCREEN_WIDTH  // 2
    cfg.FACE_CY = cfg.SCREEN_HEIGHT // 2

    screen = pygame.display.set_mode((cfg.SCREEN_WIDTH, cfg.SCREEN_HEIGHT), flags)
    pygame.display.set_caption("MochiBot")
    clock  = pygame.time.Clock()

    renderer   = FaceRenderer()
    robot      = RobotState()
    state      = MochiState()                                # V2 central state (Phase 2)
    controller = MochiController(state, renderer)            # V2 controller (Phase 3)
    vision     = VisionTracker()
    audio      = AudioManager()
    janken     = JankenGame()
    qr_screen  = QRScreen()
    tts        = TTSManager()
    tts.set_renderer(renderer)   # auto-drive talking mouth animation
    vision.start()

    # Pre-generate MP3 cache in background (runs once, then fully offline)
    tts.precache()

    font_large = pygame.font.SysFont(None, 64)
    font_small = pygame.font.SysFont(None, 28)

    eye_x            = 0.0
    eye_y            = 0.0
    last_face_seen   = 0.0
    last_hand_played = 0.0
    last_greeted     = 0.0      # wall-clock of last automatic greeting
    dialogue_idx     = 0        # index into DIALOGUE_CYCLE for T key
    prev_state       = robot.state
    last_time        = time.time()
    hand             = None

    while True:
        now = time.time()
        dt  = now - last_time
        last_time = now

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                _quit(vision)
            elif event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_q, pygame.K_ESCAPE):
                    _quit(vision)
                elif event.key == pygame.K_SPACE:
                    controller.trigger_blink()
                elif event.key in KEY_EXPRESSIONS:
                    state.expression = KEY_EXPRESSIONS[event.key]
                elif event.key in KEY_JANKEN and robot.state == State.GAME:
                    result = janken.play(KEY_JANKEN[event.key])
                    state.expression = result.expression
                    audio.play(result.outcome)
                    tts.say(result.outcome)   # win / lose / draw
                elif event.key == pygame.K_g:
                    robot.on_face_detected()
                elif event.key == pygame.K_m:
                    robot.start_game()
                elif event.key == pygame.K_r:
                    robot.show_qr()
                elif event.key == pygame.K_i:
                    robot.go_idle()
                elif event.key == pygame.K_t:
                    # Cycle through dialogue phrases
                    key = DIALOGUE_CYCLE[dialogue_idx % len(DIALOGUE_CYCLE)]
                    tts.say(key)
                    dialogue_idx += 1

        # State machine — RobotState drives the default expression for V2 state
        robot.update(dt)
        state.expression = robot.expression

        # Audio + TTS on state entry
        if robot.state != prev_state:
            _STATE_SOUNDS = {
                State.GREETING: "greeting",
                State.GAME:     "game_start",
                State.QR:       "qr",
                State.IDLE:     "idle",
            }
            snd = _STATE_SOUNDS.get(robot.state)
            if snd:
                audio.play(snd)
            # Speak on game start
            if robot.state == State.GAME:
                tts.say("play")
            prev_state = robot.state

        # Vision: face tracking
        face_pos = vision.get_face_position()
        if face_pos is not None:
            last_face_seen = now
            was_detected   = robot._face_detected if hasattr(robot, '_face_detected') else False
            robot.on_face_detected()
            renderer.set_face_detected(True)

            # Auto-greet when a face first appears (with cooldown)
            if now - last_greeted >= GREET_COOLDOWN:
                last_greeted = now
                tts.say("hello")

            target_x = (0.5 - face_pos[0]) * 1.6
            target_y = (face_pos[1] - 0.5) * 1.0
            alpha  = min(1.0, EYE_LERP * dt)
            eye_x += (target_x - eye_x) * alpha
            eye_y += (target_y - eye_y) * alpha
            renderer.eye_look_x = eye_x
            renderer.eye_look_y = eye_y
        else:
            if now - last_face_seen > NO_FACE_DELAY:
                robot.on_face_lost()
                renderer.set_face_detected(False)
            eye_x *= 0.97
            eye_y *= 0.97

        # Vision: hand gesture -> janken (only in GAME state, with cooldown)
        hand = vision.get_hand_gesture()
        if (hand is not None
                and robot.state == State.GAME
                and now - last_hand_played >= HAND_COOLDOWN):
            last_hand_played = now
            result = janken.play(hand)
            state.expression = result.expression
            audio.play(result.outcome)
            tts.say(result.outcome)   # win / lose / draw

        # Janken bounce display
        janken.update()
        if robot.state == State.GAME and janken.current is not None:
            state.expression = janken.current.expression

        # Controller drives the renderer from state (Phase 3)
        controller.update(dt)

        # ---- Draw ----
        screen.fill(cfg.BACKGROUND_COLOR)
        controller.draw(screen)

        # HUD top line
        face_str = "face: ({:.2f}, {:.2f})".format(*face_pos) if face_pos else "face: --"
        hud_parts = ["State: {}".format(robot.state_name.upper()), face_str]
        if robot.state == State.GAME:
            hud_parts.append("hand: {}".format(hand or "--"))
        state_text = font_small.render("   ".join(hud_parts), True, (160, 200, 220))
        screen.blit(state_text, (20, 20))

        if robot.state == State.GAME:
            janken.draw(screen, font_large, font_small, cfg.SCREEN_WIDTH, cfg.SCREEN_HEIGHT)
        elif robot.state == State.QR:
            qr_screen.draw(screen, cfg.SCREEN_WIDTH, cfg.SCREEN_HEIGHT)
        else:
            line_h = 26
            y0 = cfg.SCREEN_HEIGHT - line_h * len(HINT_LINES) - 10
            for i, line in enumerate(HINT_LINES):
                text = font_small.render(line, True, (100, 130, 160))
                screen.blit(text, (20, y0 + i * line_h))

        pygame.display.flip()
        clock.tick(cfg.FPS)


def _quit(vision=None):
    if vision:
        vision.stop()
    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
