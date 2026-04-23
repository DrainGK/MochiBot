# robot_state.py - State machine for MochiBot
# States: IDLE -> GREETING -> GAME -> QR (-> IDLE)
import time
from enum import Enum


class State(Enum):
    IDLE = "idle"
    GREETING = "greeting"
    GAME = "game"
    QR = "qr"


class RobotState:
    EXPRESSION_MAP = {
        State.IDLE:     "curious",
        State.GREETING: "happy",
        State.GAME:     "thinking",
        State.QR:       "surprised",
    }

    TIMEOUT = {
        State.IDLE:     None,
        State.GREETING: 3.0,
        State.GAME:     None,
        State.QR:       10.0,
    }

    NEXT_STATE = {
        State.GREETING: State.GAME,
        State.QR:       State.IDLE,
    }

    def __init__(self):
        self.state = State.IDLE
        self._entered_at = time.time()

    @property
    def expression(self):
        return self.EXPRESSION_MAP[self.state]

    @property
    def state_name(self):
        return self.state.value

    def transition_to(self, new_state):
        if new_state is not self.state:
            self.state = new_state
            self._entered_at = time.time()

    def update(self, dt):
        timeout = self.TIMEOUT.get(self.state)
        if timeout is not None:
            if time.time() - self._entered_at >= timeout:
                next_s = self.NEXT_STATE.get(self.state)
                if next_s is not None:
                    self.transition_to(next_s)

    def on_face_detected(self):
        if self.state == State.IDLE:
            self.transition_to(State.GREETING)

    def on_face_lost(self):
        if self.state == State.GREETING:
            self.transition_to(State.IDLE)

    def start_game(self):
        if self.state in (State.GREETING, State.IDLE):
            self.transition_to(State.GAME)

    def show_qr(self):
        self.transition_to(State.QR)

    def go_idle(self):
        self.transition_to(State.IDLE)
