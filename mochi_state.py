"""Central state of MochatBot V2.

A single, plain dataclass that represents what the robot is doing right
now. Renderers, controllers, services, and workers all read from and
write to this one object so behaviour is observable from a single place.

This is intentionally small — no methods, no validation, no events. The
controller (added in Phase 3) is responsible for turning state changes
into visible behaviour.
"""

from dataclasses import dataclass
from typing import Optional


@dataclass
class MochiState:
    """Observable state of MochatBot V2.

    Attributes:
        expression:
            Default expression to display when no special mode (listening,
            thinking, speaking, error) is active. Free-form string so the
            existing FaceRenderer expression vocabulary still works.
        is_listening:
            True while the STT service is recording / receiving input.
        is_thinking:
            True while DialogueService is generating a reply.
        is_speaking:
            True while audio is playing back.
        current_user_text:
            Last transcribed user input, for debug overlay and dialogue.
        current_bot_text:
            Last MochatBot reply, for debug overlay and TTS.
        current_audio_path:
            Path to the most recently generated TTS audio file, or None.
        last_error:
            Human-readable description of the most recent failure (TTS,
            STT, dialogue, audio) so the controller can switch the face
            to ``surprised``. Cleared once the error has been surfaced.
    """

    expression: str = "idle"
    is_listening: bool = False
    is_thinking: bool = False
    is_speaking: bool = False
    current_user_text: str = ""
    current_bot_text: str = ""
    current_audio_path: Optional[str] = None
    last_error: Optional[str] = None
