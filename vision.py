# vision.py - Webcam + MediaPipe face detection (v0.10+ Tasks API)
# Returns normalized (x, y) in [0.0, 1.0] or None if no face.
# Runs in a background thread. Safe if camera/model unavailable.
#
# NOTE: MediaPipe C++ cannot open files with non-ASCII paths.
# The model is stored in %LOCALAPPDATA%/MochiBot/ to avoid that issue.

import os
import threading
import urllib.request
import cv2
import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision as mp_vision

MODEL_URL  = (
    "https://storage.googleapis.com/mediapipe-models/"
    "face_detector/blaze_face_short_range/float16/1/"
    "blaze_face_short_range.tflite"
)

# Use LOCALAPPDATA (e.g. C:\Users\vnext\AppData\Local) — always ASCII-safe
_cache_dir = os.path.join(
    os.environ.get("LOCALAPPDATA", os.path.expanduser("~")),
    "MochiBot"
)
MODEL_PATH = os.path.join(_cache_dir, "blaze_face_short_range.tflite")


def _ensure_model():
    os.makedirs(_cache_dir, exist_ok=True)
    if os.path.exists(MODEL_PATH) and os.path.getsize(MODEL_PATH) > 10000:
        print("[vision] Model found at", MODEL_PATH)
        return True
    print("[vision] Downloading face detection model (~800 Ko)...")
    try:
        urllib.request.urlretrieve(MODEL_URL, MODEL_PATH)
        print("[vision] Model saved to", MODEL_PATH)
        return True
    except Exception as e:
        print("[vision] Model download failed:", e)
        return False


class VisionTracker:
    def __init__(self, camera_index=0, min_confidence=0.3):
        self._camera_index   = camera_index
        self._min_confidence = min_confidence
        self._lock      = threading.Lock()
        self._face_pos  = None
        self._running   = False
        self._thread    = None
        self.available  = False

    def start(self):
        self._running = True
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self):
        self._running = False

    def get_face_position(self):
        with self._lock:
            return self._face_pos

    def _run(self):
        if not _ensure_model():
            print("[vision] No model - face detection disabled")
            return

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

            base_opts = mp_python.BaseOptions(model_asset_path=MODEL_PATH)
            opts = mp_vision.FaceDetectorOptions(
                base_options=base_opts,
                running_mode=mp_vision.RunningMode.IMAGE,
                min_detection_confidence=self._min_confidence,
                min_suppression_threshold=0.3,
            )

            with mp_vision.FaceDetector.create_from_options(opts) as detector:
                print("[vision] Detector ready\!")
                while self._running:
                    ret, frame = cap.read()
                    if not ret:
                        continue

                    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    mp_img = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
                    result = detector.detect(mp_img)

                    pos = None
                    if result.detections:
                        bb = result.detections[0].bounding_box
                        cx = (bb.origin_x + bb.width  / 2.0) / w
                        cy = (bb.origin_y + bb.height / 2.0) / h
                        pos = (round(max(0.0, min(1.0, cx)), 3),
                               round(max(0.0, min(1.0, cy)), 3))

                    with self._lock:
                        self._face_pos = pos

        except Exception as e:
            import traceback
            print("[vision] Error:", e)
            traceback.print_exc()
        finally:
            if cap is not None:
                cap.release()
            with self._lock:
                self._face_pos = None


if __name__ == "__main__":
    import time
    print("Model path:", MODEL_PATH)
    v = VisionTracker(min_confidence=0.3)
    v.start()
    time.sleep(2.0)
    print("Camera available:", v.available)
    print("Ctrl+C to stop")
    try:
        while True:
            pos = v.get_face_position()
            print("FACE:", pos if pos else "none", end="\r", flush=True)
            time.sleep(0.15)
    except KeyboardInterrupt:
        v.stop()
        print()
