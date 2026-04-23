import pygame
import sys
import time
import config as cfg
from face_renderer import FaceRenderer
from robot_state import RobotState, State
from vision import VisionTracker
from audio import AudioManager
from janken import JankenGame
from qr_screen import QRScreen

KEY_EXPRESSIONS = {
    pygame.K_1: "curious",
    pygame.K_2: "happy",
    pygame.K_3: "excited",
    pygame.K_4: "surprised",
    pygame.K_5: "sleepy",
    pygame.K_6: "shocked",
    pygame.K_7: "sad",
}

# Janken: A=rock  Z=scissors  E=paper  (only active in GAME state)
KEY_JANKEN = {
    pygame.K_a: "rock",
    pygame.K_z: "scissors",
    pygame.K_e: "paper",
}

HINT_LINES = [
    "1-7=expression  SPACE=blink  Q=quit",
    "G=greeting  M=game  R=qr  I=idle",
]

# Eye tracking
EYE_LERP      = 8.0
NO_FACE_DELAY = 2.0


def main():
    pygame.init()

    # Detect actual screen resolution and override config
    info = pygame.display.Info()
    if cfg.FULLSCREEN:
        flags = pygame.FULLSCREEN
        cfg.SCREEN_WIDTH  = info.current_w
        cfg.SCREEN_HEIGHT = info.current_h
    else:
        # Windowed: fit inside the display with a small margin
        margin = 60
        cfg.SCREEN_WIDTH  = min(cfg.SCREEN_WIDTH,  info.current_w  - margin)
        cfg.SCREEN_HEIGHT = min(cfg.SCREEN_HEIGHT, info.current_h  - margin)
        flags = 0
    # Re-center face now that we know the actual dimensions
    cfg.FACE_CX = cfg.SCREEN_WIDTH  // 2
    cfg.FACE_CY = cfg.SCREEN_HEIGHT // 2

    screen = pygame.display.set_mode((cfg.SCREEN_WIDTH, cfg.SCREEN_HEIGHT), flags)
    pygame.display.set_caption("MochiBot")
    clock  = pygame.time.Clock()

    renderer = FaceRenderer()
    robot    = RobotState()
    vision   = VisionTracker()
    audio    = AudioManager()
    janken   = JankenGame()
    qr_screen = QRScreen()
    vision.start()

    font_large = pygame.font.SysFont(None, 64)
    font_small = pygame.font.SysFont(None, 28)

    eye_x = 0.0
    eye_y = 0.0
    last_face_seen = 0.0
    prev_state = robot.state
    last_time  = time.time()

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
                    renderer.trigger_blink()
                elif event.key in KEY_EXPRESSIONS:
                    renderer.set_expression(KEY_EXPRESSIONS[event.key])
                elif event.key in KEY_JANKEN and robot.state == State.GAME:
                    result = janken.play(KEY_JANKEN[event.key])
                    renderer.set_expression(result.expression)
                    audio.play(result.outcome)
                elif event.key == pygame.K_g:
                    robot.on_face_detected()
                elif event.key == pygame.K_m:
                    robot.start_game()
                elif event.key == pygame.K_r:
                    robot.show_qr()
                elif event.key == pygame.K_i:
                    robot.go_idle()

        # State machine
        robot.update(dt)
        renderer.set_expression(robot.expression)

        # Audio on state entry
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
            prev_state = robot.state

        renderer.update(dt)

        # Vision
        face_pos = vision.get_face_position()
        if face_pos is not None:
            last_face_seen = now
            robot.on_face_detected()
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
            eye_x *= 0.97
            eye_y *= 0.97

        # Janken
        janken.update()
        if robot.state == State.GAME and janken.current is not None:
            renderer.set_expression(janken.current.expression)

        # Draw
        screen.fill(cfg.BACKGROUND_COLOR)
        renderer.draw(screen)

        face_str   = "face: ({:.2f}, {:.2f})".format(*face_pos) if face_pos else "face: --"
        state_text = font_small.render(
            "State: {}   {}".format(robot.state_name.upper(), face_str),
            True, (160, 200, 220),
        )
        screen.blit(state_text, (20, 20))

        if robot.state == State.GAME:
            janken.draw(screen, font_large, font_small, cfg.SCREEN_WIDTH, cfg.SCREEN_HEIGHT)
        elif robot.state == State.QR:
            qr_screen.draw(screen, cfg.SCREEN_WIDTH, cfg.SCREEN_HEIGHT)
        else:
            for i, line in enumerate(HINT_LINES):
                text = font_small.render(line, True, (100, 130, 160))
                screen.blit(text, (20, cfg.SCREEN_HEIGHT - 55 + i * 26))

        pygame.display.flip()
        clock.tick(cfg.FPS)


def _quit(vision=None):
    if vision:
        vision.stop()
    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
