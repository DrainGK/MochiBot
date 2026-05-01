# vision.py - Webcam + MediaPipe face + hand detection (Tasks API v0.10+)
# Returns normalized (x, y) in [0.0, 1.0] or None if no face.
# Hand gesture: 'rock' | 'scissors' | 'paper' | None.
# Runs in a background thread. Safe if camera/model unavailable.
#
# NOTE: MediaPipe C++ cannot open files with non-ASCII paths.
# The model is stored in %LOCALAPPDATA%/MochiBot/ to avoid that issue.

import os
import time
import threading
import urllib.request
import math
import cv2
import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision as mp_vision

# ---- Model URLs & paths ----
FACE_MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/"
    "face_detector/blaze_face_short_range/float16/1/"
    "blaze_face_short_range.tflite"
)
HAND_MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/"
    "hand_landmarker/hand_landmarker/float16/1/"
    "hand_landmarker.task"
)

# Use LOCALAPPDATA (e.g. C:\Users\vnext\AppData\Local) - always ASCII-safe
_cache_dir = os.path.join(
    os.environ.get("LOCALAPPDATA", os.path.expanduser("~")),
    "MochiBot"
)
MODEL_PATH      = os.path.join(_cache_dir, "blaze_face_short_range.tflite")
HAND_MODEL_PATH = os.path.join(_cache_dir, "hand_landmarker.task")

# Hold time: gesture must be stable before being reported (avoids flickering)
HAND_HOLD_SECS = 0.25

# Do not reset the held gesture for a single missed/ambiguous camera frame.
HAND_MISSING_GRACE_SECS = 0.25


def _ensure_model(url, path, label):
    os.makedirs(_cache_dir, exist_ok=True)
    if os.path.exists(path) and os.path.getsize(path) > 10000:
        print("[vision] {} model found at {}".format(label, path))
        return True
    print("[vision] Downloading {} model...".format(label))
    try:
        urllib.request.urlretrieve(url, path)
        print("[vision] {} model saved to {}".format(label, path))
        return True
    except Exception as e:
        print("[vision] {} model download failed: {}".format(label, e))
        return False


def _dist(a, b):
    dz = getattr(a, "z", 0.0) - getattr(b, "z", 0.0)
    return math.sqrt((a.x - b.x) ** 2 + (a.y - b.y) ** 2 + dz ** 2)


def _hand_scale(landmarks):
    wrist = landmarks[0]
    palm_points = [landmarks[i] for i in (5, 9, 13, 17)]
    return max(_dist(wrist, p) for p in palm_points) or 1.0


def _finger_extended(landmarks, mcp, pip, dip, tip, scale):
    wrist = landmarks[0]
    mcp_lm = landmarks[mcp]
    pip_lm = landmarks[pip]
    dip_lm = landmarks[dip]
    tip_lm = landmarks[tip]

    chain_len = (
        _dist(mcp_lm, pip_lm)
        + _dist(pip_lm, dip_lm)
        + _dist(dip_lm, tip_lm)
    )
    if chain_len <= 0:
        return False

    straightness = _dist(mcp_lm, tip_lm) / chain_len
    tip_past_pip = _dist(wrist, tip_lm) - _dist(wrist, pip_lm)
    tip_past_mcp = _dist(wrist, tip_lm) - _dist(wrist, mcp_lm)

    return (
        straightness >= 0.74
        and tip_past_pip > 0.04 * scale
        and tip_past_mcp > 0.12 * scale
    )


def _classify_hand(landmarks) -> str | None:
    """Classify 21 MediaPipe hand landmarks as rock, scissors, paper, or None.

    The classifier is based on landmark distances instead of screen-space
    vertical position, so it still works when the hand is tilted or sideways.
    """
    if landmarks is None or len(landmarks) < 21:
        return None

    scale = _hand_scale(landmarks)
    extended = [
        _finger_extended(landmarks, 5, 6, 7, 8, scale),
        _finger_extended(landmarks, 9, 10, 11, 12, scale),
        _finger_extended(landmarks, 13, 14, 15, 16, scale),
        _finger_extended(landmarks, 17, 18, 19, 20, scale),
    ]
    count = sum(extended)

    # Paper: all four non-thumb fingers are open. This avoids relying on thumb
    # orientation, which varies a lot between left/right hands and camera angle.
    if count >= 4:
        return "paper"

    # Scissors: index + middle open, ring + pinky folded.
    if extended[0] and extended[1] and not extended[2] and not extended[3]:
        return "scissors"

    # Rock: tolerate one slightly misread finger on a fist.
    if count <= 1:
        return "rock"

    return None


class VisionTracker:
    def __init__(self, camera_index=0, min_confidence=0.3):
        self._camera_index   = camera_index
        self._min_confidence = min_confidence
        self._lock           = threading.Lock()
        self._face_pos       = None
        self._hand_gesture   = None
        self._running        = False
        self._thread         = None
        self.available       = False

    # ------------------------------------------------------------------ #
    #  Public API                                                          #
    # ------------------------------------------------------------------ #

    def start(self):
        self._running = True
        self._thread  = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self):
        self._running = False

    def get_face_position(self):
        """Return (norm_x, norm_y) or None."""
        with self._lock:
            return self._face_pos

    def get_hand_gesture(self):
        """Return 'rock', 'scissors', 'paper', or None."""
        with self._lock:
            return self._hand_gesture

    # ------------------------------------------------------------------ #
    #  Background thread                                                   #
    # ------------------------------------------------------------------ #

    def _run(self):
        if not _ensure_model(FACE_MODEL_URL, MODEL_PATH, "face"):
            print("[vision] No face model - face detection disabled")
            return

        # Hand model is optional — if download fails, hand detection is skipped
        hand_ok = _ensure_model(HAND_MODEL_URL, HAND_MODEL_PATH, "hand")

        cap = None
        try:
            cap = cv2.VideoCapture(self._camera_index)
            if not cap.isOpened():
                print("[vision] Webcam not available (index", self._camera_index, ")")
                return

            self.available = True
            h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            print("[vision] Webcam opened -", w, "x", h)

            # -- Face detector (Tasks API) --
            face_base = mp_python.BaseOptions(model_asset_path=MODEL_PATH)
            face_opts = mp_vision.FaceDetectorOptions(
                base_options=face_base,
                running_mode=mp_vision.RunningMode.IMAGE,
                min_detection_confidence=self._min_confidence,
                min_suppression_threshold=0.3,
            )

            # -- Hand landmarker (Tasks API) --
            hand_detector = None
            if hand_ok:
                hand_base = mp_python.BaseOptions(model_asset_path=HAND_MODEL_PATH)
                hand_opts = mp_vision.HandLandmarkerOptions(
                    base_options=hand_base,
                    running_mode=mp_vision.RunningMode.IMAGE,
                    num_hands=1,
                    min_hand_detection_confidence=0.45,
                    min_hand_presence_confidence=0.45,
                    min_tracking_confidence=0.4,
                )
                hand_detector = mp_vision.HandLandmarker.create_from_options(hand_opts)
                print("[vision] Hand landmarker ready")

            # Hold-timer state (in-thread only, no lock needed)
            _candidate     = None
            _hold_start    = 0.0
            _confirmed     = None
            _missing_since = 0.0

            with mp_vision.FaceDetector.create_from_options(face_opts) as face_det:
                print("[vision] Face detector ready!")
                while self._running:
                    ret, frame = cap.read()
                    if not ret:
                        continue

                    rgb    = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    mp_img = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)

                    # ---- Face detection ----
                    face_result = face_det.detect(mp_img)
                    face_pos = None
                    if face_result.detections:
                        bb  = face_result.detections[0].bounding_box
                        cx  = (bb.origin_x + bb.width  / 2.0) / w
                        cy  = (bb.origin_y + bb.height / 2.0) / h
                        face_pos = (
                            round(max(0.0, min(1.0, cx)), 3),
                            round(max(0.0, min(1.0, cy)), 3),
                        )

                    # ---- Hand detection ----
                    now = time.time()
                    raw_gesture = None
                    if hand_detector is not None:
                        hand_result = hand_detector.detect(mp_img)
                        if hand_result.hand_landmarks:
                            lm = hand_result.hand_landmarks[0]
                            raw_gesture = _classify_hand(lm)

                    # Hold-timer: promote to confirmed after HAND_HOLD_SECS
                    if raw_gesture is None:
                        if _missing_since == 0.0:
                            _missing_since = now
                        if now - _missing_since >= HAND_MISSING_GRACE_SECS:
                            _candidate     = None
                            _hold_start    = 0.0
                            _confirmed     = None
                        confirmed = _confirmed
                    elif raw_gesture != _candidate:
                        _candidate     = raw_gesture
                        _hold_start    = now
                        _confirmed     = None
                        _missing_since = 0.0
                        confirmed      = None
                    else:
                        _missing_since = 0.0
                        if now - _hold_start >= HAND_HOLD_SECS:
                            _confirmed = _candidate
                        confirmed = _confirmed

                    with self._lock:
                        self._face_pos     = face_pos
                        self._hand_gesture = confirmed

            if hand_detector is not None:
                hand_detector.close()

        except Exception as e:
            import traceback
            print("[vision] Error:", e)
            traceback.print_exc()
        finally:
            if cap is not None:
                cap.release()
            with self._lock:
                self._face_pos     = None
                self._hand_gesture = None


if __name__ == "__main__":
    print("Face model:", MODEL_PATH)
    print("Hand model:", HAND_MODEL_PATH)
    v = VisionTracker(min_confidence=0.3)
    v.start()
    time.sleep(3.0)
    print("Camera available:", v.available)
    print("Ctrl+C to stop")
    try:
        while True:
            pos     = v.get_face_position()
            gesture = v.get_hand_gesture()
            print(
                "FACE: {}   HAND: {}".format(
                    "({:.2f},{:.2f})".format(*pos) if pos else "--",
                    gesture or "--"
                ),
                end="\r", flush=True,
            )
            time.sleep(0.1)
    except KeyboardInterrupt:
        v.stop()
        print()
