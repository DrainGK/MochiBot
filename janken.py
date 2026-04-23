# janken.py -- Rock / Scissors / Paper logic for MochiBot

import random
import time

CHOICES = ["rock", "scissors", "paper"]

BEATS = {
    "rock":     "scissors",
    "scissors": "paper",
    "paper":    "rock",
}

LABELS = {
    "rock":     "GUU",
    "scissors": "CHOKI",
    "paper":    "PAA",
}

OUTCOME_EXPRESSION = {
    "win":  "excited",
    "lose": "sad",
    "draw": "thinking",
}

SHOW_PICK_DURATION = 5.0   # seconds to show robot's pick face before outcome

RESULT_DISPLAY_TIME = 7.0


def robot_choice():
    return random.choice(CHOICES)


def evaluate(player, robot):
    if player == robot:
        return "draw"
    return "win" if BEATS[player] == robot else "lose"


class JankenRound:
    def __init__(self, player, robot_pick):
        self.player     = player
        self.robot_pick = robot_pick
        self.outcome    = evaluate(player, robot_pick)
        self._born      = time.time()

    @property
    def expired(self):
        return time.time() - self._born >= RESULT_DISPLAY_TIME

    @property
    def expression(self):
        """Phase 1: show robot pick face; Phase 2: show outcome expression."""
        if time.time() - self._born < SHOW_PICK_DURATION:
            return self.robot_pick          # "rock" / "paper" / "scissors"
        return OUTCOME_EXPRESSION[self.outcome]

    @property
    def player_label(self):
        return LABELS.get(self.player, self.player)

    @property
    def robot_label(self):
        return LABELS.get(self.robot_pick, self.robot_pick)

    @property
    def outcome_text(self):
        return {"win": "YOU WIN!", "lose": "YOU LOSE", "draw": "DRAW"}[self.outcome]


class JankenGame:
    def __init__(self):
        self.current       = None
        self.score_player  = 0
        self.score_robot   = 0
        self.score_draw    = 0

    def play(self, player_choice):
        pick = robot_choice()
        self.current = JankenRound(player_choice, pick)
        if self.current.outcome == "win":
            self.score_player += 1
        elif self.current.outcome == "lose":
            self.score_robot += 1
        else:
            self.score_draw += 1
        return self.current

    def update(self):
        if self.current and self.current.expired:
            self.current = None

    def draw(self, surface, font_large, font_small, screen_w, screen_h):
        import pygame

        # Scoreboard
        score_txt = font_small.render(
            "You {}  --  Robot {}  --  Draw {}".format(
                self.score_player, self.score_robot, self.score_draw),
            True, (160, 200, 220)
        )
        surface.blit(score_txt, (screen_w // 2 - score_txt.get_width() // 2, 28))

        hint = font_small.render(
            "A = GUU (Rock)   Z = CHOKI (Scissors)   E = PAA (Paper)",
            True, (100, 130, 160)
        )
        surface.blit(hint, (screen_w // 2 - hint.get_width() // 2, screen_h - 55))

        if self.current is None:
            return
        import time as _time
        if _time.time() - self.current._born < SHOW_PICK_DURATION:
            return  # still showing pick face — no chatbox yet

        r = self.current
        panel_w = min(700, screen_w - 40)
        panel_h = 220
        px = screen_w // 2 - panel_w // 2
        py = min(screen_h // 2 + 290, screen_h - panel_h - 20)

        panel = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
        panel.fill((10, 15, 30, 210))
        surface.blit(panel, (px, py))
        pygame.draw.rect(surface, (80, 140, 200), (px, py, panel_w, panel_h), 3, border_radius=16)

        color_map = {"win": (120, 230, 140), "lose": (230, 100, 100), "draw": (200, 200, 120)}
        outcome_surf = font_large.render(r.outcome_text, True, color_map[r.outcome])
        surface.blit(outcome_surf, (px + panel_w // 2 - outcome_surf.get_width() // 2, py + 16))

        you_surf   = font_small.render("You:   " + r.player_label,   True, (220, 240, 255))
        robot_surf = font_small.render("Robot: " + r.robot_label, True, (180, 210, 230))
        surface.blit(you_surf,   (px + 60, py + 90))
        surface.blit(robot_surf, (px + 60, py + 140))
