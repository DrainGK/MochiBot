"""MochiController — turns MochiState into face rendering.

The controller is the only object that should call
``renderer.set_expression`` on a per-frame basis. Everything that wants
to influence what the face shows writes to ``MochiState`` instead, and
the controller resolves the highest-priority intent at draw time.

Priority (highest first):
    last_error    -> "surprised"
    is_speaking   -> "talking"
    is_thinking   -> "sleepy"
    is_listening  -> "curious"
    state.expression (or "idle" if unset)

Memoisation
-----------
``renderer.set_expression`` is *not* idempotent: for animated emotions
it restarts the underlying animation every call. The controller therefore
only forwards the resolved expression to the renderer when it actually
changes from the previous frame. ``state`` mutations between frames are
the source of truth; pushing identical values would visibly stutter the
animation.
"""

from typing import Any, Optional


class MochiController:
    """Bridge between MochiState and FaceRenderer."""

    def __init__(self, state: Any, renderer: Any) -> None:
        self.state = state
        self.renderer = renderer
        self._last_expression: Optional[str] = None

    def update(self, dt: float) -> None:
        """Resolve the current expression from state and tick the renderer.

        ``set_expression`` is only called when the resolved expression
        differs from the previous frame, so animated emotions are not
        restarted on every tick.
        """
        expression = self._resolve_expression()
        if expression != self._last_expression:
            self.renderer.set_expression(expression)
            self._last_expression = expression
        self.renderer.update(dt)

    def draw(self, surface: Any) -> None:
        """Draw the face onto ``surface``."""
        self.renderer.draw(surface)

    def trigger_blink(self) -> None:
        """Manually trigger a blink (e.g. on SPACE keypress)."""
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
