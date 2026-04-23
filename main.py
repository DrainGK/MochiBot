import pygame
import sys
import time
import config as cfg
from face_renderer import FaceRenderer
from robot_state import RobotState, State
from vision import VisionTracker
from audio import AudioManager

KEY_EXPRESSIONS = {
    pygame.K_1: "idle",
    pygame.K_2: "happy",
    pygame.K_3: "curious",
    pygame.K_4: "surprised",
    pygame.K_5: "sleepy",
    pygame.K_6: "win",
    pygame.K_7: "lose",
}

HINT_LINES = [
    "1-7=expression  SPACE=blink  Q=quit",
    "G=greeting  M=game  R=qr  I=idle",
]

# Eye tracking
EYE_LERP       = 8.0   # smoothing speed (higher = snappier)
NO_FACE_DELAY  = 2.0   # seconds before declaring face lost


def main():
    pygame.init()

    flags = pygame.FULLSCREEN if cfg.FULLSCREEN else 0
    screen = pygame.display.set_mode((cfg.SCREEN_WIDTH, cfg.SCREEN_HEIGHT), flags)
    pygame.display.set_caption("MochiBot")
    clock = pygame.time.Clock()

    renderer = FaceRenderer()
    robot    = RobotState()
    vision   = VisionTracker()
    audio    = AudioManager()
    vision.start()

    font = pygame.font.SysFont(None, 28)

    # Smoothed eye target
    eye_x = 0.0
    eye_y = 0.0
    last_face_seen = 0.0   # timestamp of last detected face

    # State transition tracking for audio cues
    prev_state = robot.state

    last_time = time.time()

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
                elif event.key == pygame.K_g:
                    robot.on_face_detected()
                elif event.key == pygame.K_m:
                    robot.start_game()
                elif event.key == pygame.K_r:
                    robot.show_qr()
                elif event.key == pygame.K_i:
                    robot.go_idle()

        # --- State machine ---
        robot.update(dt)
        renderer.set_expression(robot.expression)

        # --- Audio: fire sound on state entry ---
        if robot.state != prev_state:
            _STATE_SOUNDS = {
                State.GREETING: "greeting",
                State.GAME:     "game_start",
                State.QR:       "qr",
                State.IDLE:     "idle",
            }
            sound_name = _STATE_SOUNDS.get(robot.state)
            if sound_name:
                audio.play(sound_name)
            prev_state = robot.state

        # --- Renderer update (sets idle drift internally) ---
        renderer.update(dt)

        # --- Vision: override eye direction if face detected ---
        face_pos = vision.get_face_position()

        if face_pos is not None:
            last_face_seen = now
            robot.on_face_detected()

            # face_pos is (x,y) in [0,1]. Webcam is mirrored so flip x.
            # Map to eye_look range ~[-1, 1]
            target_x = (0.5 - face_pos[0]) * 1.6
            target_y = (face_pos[1] - 0.5) * 1.0

            # Smooth lerp toward target
            alpha = min(1.0, EYE_LERP * dt)
            eye_x += (target_x - eye_x) * alpha
            eye_y += (target_y - eye_y) * alpha

            # Override the idle drift set by renderer.update()
            renderer.eye_look_x = eye_x
            renderer.eye_look_y = eye_y

        else:
            # No face — notify state machine after delay
            if now - last_face_seen > NO_FACE_DELAY:
                robot.on_face_lost()
            # Slowly drift eye_x/y back to 0 when no face
            eye_x *= 0.97
            eye_y *= 0.97
            # renderer keeps its own idle drift (set in update() above)

        # --- Draw ---
        screen.fill(cfg.BACKGROUND_COLOR)
        renderer.draw(screen)

        # HUD
        face_str = "face: ({:.2f}, {:.2f})".format(*face_pos) if face_pos else "face: --"
        state_text = font.render(
            "State: {}   {}".format(robot.state_name.upper(), face_str),
            True, (160, 200, 220)
        )
        screen.blit(state_text, (20, 20))

        for i, line in enumerate(HINT_LINES):
            text = font.render(line, True, (100, 130, 160))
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
