import os
import sys
import types

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


cv2_stub = types.ModuleType("cv2")
sys.modules["cv2"] = cv2_stub

mp_stub = types.ModuleType("mediapipe")
mp_tasks_stub = types.ModuleType("mediapipe.tasks")
mp_python_stub = types.ModuleType("mediapipe.tasks.python")
mp_vision_stub = types.ModuleType("mediapipe.tasks.python.vision")
mp_tasks_stub.python = mp_python_stub
mp_python_stub.vision = mp_vision_stub
sys.modules["mediapipe"] = mp_stub
sys.modules["mediapipe.tasks"] = mp_tasks_stub
sys.modules["mediapipe.tasks.python"] = mp_python_stub
sys.modules["mediapipe.tasks.python.vision"] = mp_vision_stub

from vision import _classify_hand


class Landmark:
    def __init__(self, x, y, z=0.0):
        self.x = x
        self.y = y
        self.z = z


def _set_finger(landmarks, joints, is_open, direction):
    mcp, pip, dip, tip = joints
    base = landmarks[mcp]
    dx, dy = direction
    if is_open:
        landmarks[pip] = Landmark(base.x + dx * 0.28, base.y + dy * 0.28)
        landmarks[dip] = Landmark(base.x + dx * 0.55, base.y + dy * 0.55)
        landmarks[tip] = Landmark(base.x + dx * 0.82, base.y + dy * 0.82)
    else:
        landmarks[pip] = Landmark(base.x + dx * 0.24, base.y + dy * 0.24)
        landmarks[dip] = Landmark(base.x + dx * 0.10, base.y + dy * 0.10)
        landmarks[tip] = Landmark(base.x - dx * 0.02, base.y - dy * 0.02)


def _hand(open_fingers, direction=(0.0, -1.0)):
    landmarks = [Landmark(0.0, 0.0) for _ in range(21)]
    landmarks[0] = Landmark(0.0, 0.0)
    landmarks[5] = Landmark(-0.18, -0.42)
    landmarks[9] = Landmark(0.0, -0.48)
    landmarks[13] = Landmark(0.18, -0.42)
    landmarks[17] = Landmark(0.34, -0.32)

    # Thumb landmarks are not used by the RPS classifier.
    landmarks[1] = Landmark(-0.35, -0.18)
    landmarks[2] = Landmark(-0.42, -0.24)
    landmarks[3] = Landmark(-0.48, -0.30)
    landmarks[4] = Landmark(-0.54, -0.34)

    fingers = {
        "index": (5, 6, 7, 8),
        "middle": (9, 10, 11, 12),
        "ring": (13, 14, 15, 16),
        "pinky": (17, 18, 19, 20),
    }
    for name, joints in fingers.items():
        _set_finger(landmarks, joints, name in open_fingers, direction)
    return landmarks


def test_classify_paper_when_hand_is_upright():
    assert _classify_hand(_hand({"index", "middle", "ring", "pinky"})) == "paper"


def test_classify_paper_when_hand_is_sideways():
    hand = _hand({"index", "middle", "ring", "pinky"}, direction=(1.0, 0.0))
    assert _classify_hand(hand) == "paper"


def test_classify_scissors_when_hand_is_sideways():
    hand = _hand({"index", "middle"}, direction=(1.0, 0.0))
    assert _classify_hand(hand) == "scissors"


def test_classify_rock_with_folded_fingers():
    assert _classify_hand(_hand(set())) == "rock"


def test_classify_ambiguous_two_finger_pose_as_none():
    hand = _hand({"index", "ring"})
    assert _classify_hand(hand) is None
