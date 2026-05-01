import sys
import time

import pygame

import config as cfg
from audio import AudioManager
from controllers.mochi_controller import MochiController
from face_renderer import FaceRenderer
from janken import JankenGame
from mochi_state import MochiState
from qr_screen import QRScreen
from robot_state import RobotState, State
from services.dialogue_service import DialogueService
from services.dialogue_worker import DialogueWorker
from tts import TTSManager
from vision import VisionTracker


KEY_EXPRESSIONS = {
    pygame.K_1: "curious",
    pygame.K_2: "happy",
    pygame.K_3: "excited",
    pygame.K_4: "surprised",
    pygame.K_5: "sleepy",
    pygame.K_6: "shocked",
    pygame.K_7: "sad",
}

KEY_JANKEN = {
    pygame.K_a: "rock",
    pygame.K_z: "scissors",
    pygame.K_e: "paper",
}

DEBUG_USER_TEXT = "Hello MochatBot"

HINT_LINES = [
    "1-7=expression  SPACE=blink  Q=quit  T=speak",
    "G=greeting  M=game  R=qr  I=idle",
    "Janken: A=rock  Z=scissors  E=paper  (or show hand to camera)",
]

EYE_LERP = 8.0
NO_FACE_DELAY = 2.0
HAND_COOLDOWN = 2.0
GREET_COOLDOWN = 15.0


class MochiApp:
    def __init__(self):
        pygame.init()

        self._configure_display()
        self.screen = pygame.display.set_mode(
            (cfg.SCREEN_WIDTH, cfg.SCREEN_HEIGHT),
            self.display_flags,
        )
        pygame.display.set_caption("MochiBot")
        self.clock = pygame.time.Clock()

        self.renderer = FaceRenderer()
        self.robot = RobotState()
        self.state = MochiState()
        self.controller = MochiController(self.state, self.renderer)
        self.vision = VisionTracker()
        self.audio = AudioManager()
        self.janken = JankenGame()
        self.qr_screen = QRScreen()
        self.tts = TTSManager()
        self.tts.set_renderer(self.renderer)
        self.dialogue_worker = DialogueWorker(DialogueService())
        self.dialogue_worker.start()
        self.vision.start()

        self.tts.precache()

        self.font_large = pygame.font.SysFont(None, 64)
        self.font_small = pygame.font.SysFont(None, 28)

        self.eye_x = 0.0
        self.eye_y = 0.0
        self.last_face_seen = 0.0
        self.last_hand_played = 0.0
        self.last_greeted = 0.0
        self.speaking_until = 0.0
        self.prev_state = self.robot.state
        self.last_time = time.time()
        self.hand = None

    def _configure_display(self):
        info = pygame.display.Info()
        if cfg.FULLSCREEN:
            self.display_flags = pygame.FULLSCREEN
            cfg.SCREEN_WIDTH = info.current_w
            cfg.SCREEN_HEIGHT = info.current_h
        else:
            margin = 60
            cfg.SCREEN_WIDTH = min(cfg.SCREEN_WIDTH, info.current_w - margin)
            cfg.SCREEN_HEIGHT = min(cfg.SCREEN_HEIGHT, info.current_h - margin)
            self.display_flags = 0

        cfg.FACE_CX = cfg.SCREEN_WIDTH // 2
        cfg.FACE_CY = cfg.SCREEN_HEIGHT // 2

    def run(self):
        while True:
            now = time.time()
            dt = now - self.last_time
            self.last_time = now

            self._handle_events()
            self._update(dt, now)
            self._draw()

            pygame.display.flip()
            self.clock.tick(cfg.FPS)

    def _handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.quit()
            elif event.type == pygame.KEYDOWN:
                self._handle_keydown(event.key)

    def _handle_keydown(self, key):
        if key in (pygame.K_q, pygame.K_ESCAPE):
            self.quit()
        elif key == pygame.K_SPACE:
            self.controller.trigger_blink()
        elif key in KEY_EXPRESSIONS:
            self.state.expression = KEY_EXPRESSIONS[key]
        elif key in KEY_JANKEN and self.robot.state == State.GAME:
            self._play_janken(KEY_JANKEN[key])
        elif key == pygame.K_g:
            self.robot.on_face_detected()
        elif key == pygame.K_m:
            self.robot.start_game()
        elif key == pygame.K_r:
            self.robot.show_qr()
        elif key == pygame.K_i:
            self.robot.go_idle()
        elif key == pygame.K_t:
            self._submit_debug_dialogue()

    def _update(self, dt, now):
        self.robot.update(dt)
        self.state.expression = self.robot.expression

        self._handle_robot_state_entry()
        self._poll_dialogue(now)
        face_pos = self._update_vision_face(dt, now)
        self._update_vision_hand(now)
        self._update_janken()

        self.controller.update(dt)
        self.face_pos = face_pos

    def _submit_debug_dialogue(self):
        self.state.current_user_text = DEBUG_USER_TEXT
        self.state.current_bot_text = ""
        self.state.last_error = None
        self.state.is_listening = False
        self.state.is_thinking = True
        self.state.is_speaking = False
        self.speaking_until = 0.0
        self.dialogue_worker.submit(DEBUG_USER_TEXT)

    def _poll_dialogue(self, now):
        while not self.dialogue_worker.output_queue.empty():
            bot_text = self.dialogue_worker.output_queue.get_nowait()
            self.state.current_bot_text = bot_text
            self.state.is_thinking = False
            self.state.is_speaking = True
            self.speaking_until = now + 2.0

        if self.state.is_speaking and self.speaking_until and now >= self.speaking_until:
            self.state.is_speaking = False
            self.speaking_until = 0.0

    def _handle_robot_state_entry(self):
        if self.robot.state == self.prev_state:
            return

        state_sounds = {
            State.GREETING: "greeting",
            State.GAME: "game_start",
            State.QR: "qr",
            State.IDLE: "idle",
        }
        snd = state_sounds.get(self.robot.state)
        if snd:
            self.audio.play(snd)
        if self.robot.state == State.GAME:
            self.tts.say("play")
        self.prev_state = self.robot.state

    def _update_vision_face(self, dt, now):
        face_pos = self.vision.get_face_position()
        if face_pos is not None:
            self.last_face_seen = now
            self.robot.on_face_detected()
            self.renderer.set_face_detected(True)

            if now - self.last_greeted >= GREET_COOLDOWN:
                self.last_greeted = now
                self.tts.say("hello")

            target_x = (0.5 - face_pos[0]) * 1.6
            target_y = (face_pos[1] - 0.5) * 1.0
            alpha = min(1.0, EYE_LERP * dt)
            self.eye_x += (target_x - self.eye_x) * alpha
            self.eye_y += (target_y - self.eye_y) * alpha
            self.renderer.eye_look_x = self.eye_x
            self.renderer.eye_look_y = self.eye_y
        else:
            if now - self.last_face_seen > NO_FACE_DELAY:
                self.robot.on_face_lost()
                self.renderer.set_face_detected(False)
            self.eye_x *= 0.97
            self.eye_y *= 0.97

        return face_pos

    def _update_vision_hand(self, now):
        self.hand = self.vision.get_hand_gesture()
        if (self.hand is not None
                and self.robot.state == State.GAME
                and now - self.last_hand_played >= HAND_COOLDOWN):
            self.last_hand_played = now
            self._play_janken(self.hand)

    def _play_janken(self, hand):
        result = self.janken.play(hand)
        self.state.expression = result.expression
        self.audio.play(result.outcome)
        self.tts.say(result.outcome)

    def _update_janken(self):
        self.janken.update()
        if self.robot.state == State.GAME and self.janken.current is not None:
            self.state.expression = self.janken.current.expression

    def _draw(self):
        self.screen.fill(cfg.BACKGROUND_COLOR)
        self.controller.draw(self.screen)
        self._draw_hud()
        self._draw_debug_overlay()

        if self.robot.state == State.GAME:
            self.janken.draw(
                self.screen,
                self.font_large,
                self.font_small,
                cfg.SCREEN_WIDTH,
                cfg.SCREEN_HEIGHT,
            )
        elif self.robot.state == State.QR:
            self.qr_screen.draw(self.screen, cfg.SCREEN_WIDTH, cfg.SCREEN_HEIGHT)
        else:
            self._draw_hints()

    def _draw_hud(self):
        face_pos = getattr(self, "face_pos", None)
        face_str = "face: ({:.2f}, {:.2f})".format(*face_pos) if face_pos else "face: --"
        hud_parts = ["State: {}".format(self.robot.state_name.upper()), face_str]
        if self.robot.state == State.GAME:
            hud_parts.append("hand: {}".format(self.hand or "--"))
        state_text = self.font_small.render("   ".join(hud_parts), True, (160, 200, 220))
        self.screen.blit(state_text, (20, 20))

    def _draw_debug_overlay(self):
        if not cfg.MOCHI_DEBUG_OVERLAY:
            return

        state_name = self._debug_state_name()
        lines = [
            f"STATE: {state_name}",
            f"USER: {self.state.current_user_text or '--'}",
            f"BOT: {self.state.current_bot_text or '--'}",
        ]
        if self.state.last_error:
            lines.append(f"ERROR: {self.state.last_error}")

        x = 20
        y = 54
        line_h = 24
        for i, line in enumerate(lines):
            color = (190, 210, 220) if not line.startswith("ERROR:") else (230, 130, 130)
            text = self.font_small.render(line, True, color)
            self.screen.blit(text, (x, y + i * line_h))

    def _debug_state_name(self):
        if self.state.last_error:
            return "error"
        if self.state.is_speaking:
            return "speaking"
        if self.state.is_thinking:
            return "thinking"
        if self.state.is_listening:
            return "listening"
        return self.state.expression or "idle"

    def _draw_hints(self):
        line_h = 26
        y0 = cfg.SCREEN_HEIGHT - line_h * len(HINT_LINES) - 10
        for i, line in enumerate(HINT_LINES):
            text = self.font_small.render(line, True, (100, 130, 160))
            self.screen.blit(text, (20, y0 + i * line_h))

    def quit(self):
        self.vision.stop()
        self.dialogue_worker.stop()
        pygame.quit()
        sys.exit()
