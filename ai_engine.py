"""
ai_engine.py
============
Computer-vision + deep-learning inference engine.

Responsibilities
----------------
1. Lazy-load the trained Keras CNN model (`models/emotion_model.h5`).
2. Load the Haar cascade face detector (project copy, else OpenCV's bundled one).
3. Detect one or many faces in an image (multi-face support).
4. Predict the emotion + confidence for each detected face.

The model is loaded once and cached (singleton) so requests stay fast.
If no model file exists yet, `EmotionDetector` still constructs but raises a
clear error on prediction — run `python training/build_model.py` (bootstrap)
or `python training/train.py` (real training) first.
"""

import os

# Use the Keras 2 compatibility layer when available so we can load proven
# pre-trained FER2013 models (most are saved in the legacy Keras 2 format,
# which Keras 3 cannot load directly). Must be set before TensorFlow imports.
os.environ.setdefault("TF_USE_LEGACY_KERAS", "1")

import threading

import cv2
import numpy as np

# Image size the CNN expects (FER2013 standard).
IMG_SIZE = 48

EMOTION_LABELS = ["Angry", "Disgust", "Fear", "Happy", "Sad", "Surprise", "Neutral"]

# Friendly insight shown alongside each detected emotion.
EMOTION_INSIGHTS = {
    "Happy": "Great energy! Positive emotions boost focus and creativity.",
    "Sad": "Take a short break — a walk or some music may help lift your mood.",
    "Angry": "Try a few slow, deep breaths to reset and regain calm.",
    "Fear": "You seem anxious. Grounding exercises can ease the tension.",
    "Surprise": "Something caught your attention — stay curious!",
    "Disgust": "Step away from the trigger for a moment to reset.",
    "Neutral": "Calm and balanced — a good baseline state.",
}

EMOTION_EMOJI = {
    "Happy": "\U0001F60A",
    "Sad": "\U0001F622",
    "Angry": "\U0001F620",
    "Fear": "\U0001F628",
    "Surprise": "\U0001F632",
    "Disgust": "\U0001F922",
    "Neutral": "\U0001F610",
}


class EmotionDetector:
    """Thread-safe singleton wrapper around the Keras model + face detector."""

    _instance = None
    _lock = threading.Lock()

    def __new__(cls, *args, **kwargs):
        # Standard double-checked-locking singleton.
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialised = False
        return cls._instance

    def __init__(self, model_path=None, cascade_path=None):
        if self._initialised:
            return
        self.model_path = model_path
        self.cascade_path = cascade_path
        self.model = None
        self.img_size = IMG_SIZE  # auto-updated from the model on load
        self._face_cascade = self._load_cascade(cascade_path)
        self._initialised = True

    # ------------------------------------------------------------------ #
    # Loading helpers
    # ------------------------------------------------------------------ #
    @staticmethod
    def _load_cascade(cascade_path):
        """Load Haar cascade; fall back to OpenCV's bundled copy."""
        candidate_paths = []
        if cascade_path and os.path.exists(cascade_path):
            candidate_paths.append(cascade_path)
        # OpenCV ships the cascade with the wheel.
        candidate_paths.append(
            os.path.join(cv2.data.haarcascades, "haarcascade_frontalface_default.xml")
        )
        for path in candidate_paths:
            if os.path.exists(path):
                cascade = cv2.CascadeClassifier(path)
                if not cascade.empty():
                    return cascade
        raise RuntimeError("Could not load any Haar cascade for face detection.")

    def _ensure_model(self):
        """Lazily import TensorFlow and load the model on first use."""
        if self.model is not None:
            return
        if not self.model_path or not os.path.exists(self.model_path):
            raise FileNotFoundError(
                "Emotion model not found. Run `python training/build_model.py` "
                "(bootstrap) or `python training/train.py` to create "
                f"'{self.model_path}'."
            )
        # Imported here so the web app starts even without TF available for
        # non-detection routes, and to keep cold-start light.
        from tensorflow.keras.models import load_model

        with self._lock:
            if self.model is None:
                self.model = load_model(self.model_path, compile=False)
                # Auto-detect the spatial input size the model expects
                # (e.g. 48 for our CNN, 64 for mini-XCEPTION).
                try:
                    shape = self.model.input_shape  # (None, H, W, C)
                    if shape and shape[1]:
                        self.img_size = int(shape[1])
                except Exception:
                    self.img_size = IMG_SIZE

    # ------------------------------------------------------------------ #
    # Core inference
    # ------------------------------------------------------------------ #
    def detect_faces(self, gray_image):
        """Return a list of (x, y, w, h) face bounding boxes."""
        faces = self._face_cascade.detectMultiScale(
            gray_image, scaleFactor=1.1, minNeighbors=5, minSize=(48, 48)
        )
        return list(faces)

    def _preprocess_face(self, gray_face):
        """
        Resize + normalise a grayscale face crop into a model tensor.

        Normalisation is to [-1, 1] (x/127.5 - 1), matching the pre-trained
        mini-Xception FER2013 model and our training pipeline.
        """
        size = self.img_size
        face = cv2.resize(gray_face, (size, size))
        face = face.astype("float32") / 255.0
        face = (face - 0.5) * 2.0             # -> [-1, 1]
        face = np.expand_dims(face, axis=-1)  # (H,W,1)
        face = np.expand_dims(face, axis=0)   # (1,H,W,1)
        return face

    def predict_array(self, bgr_image, annotate=False):
        """
        Run full pipeline on a BGR (OpenCV) image array.

        Returns
        -------
        dict with:
          - faces: list of per-face results (emotion, confidence, box, scores)
          - count: number of faces detected
          - annotated: BGR image with boxes/labels drawn (if annotate=True)
        """
        self._ensure_model()

        gray = cv2.cvtColor(bgr_image, cv2.COLOR_BGR2GRAY)
        boxes = self.detect_faces(gray)
        results = []

        annotated = bgr_image.copy() if annotate else None

        for (x, y, w, h) in boxes:
            roi = gray[y : y + h, x : x + w]
            tensor = self._preprocess_face(roi)
            preds = self.model.predict(tensor, verbose=0)[0]
            idx = int(np.argmax(preds))
            emotion = EMOTION_LABELS[idx]
            confidence = float(preds[idx] * 100.0)

            results.append(
                {
                    "emotion": emotion,
                    "confidence": round(confidence, 2),
                    "emoji": EMOTION_EMOJI.get(emotion, ""),
                    "insight": EMOTION_INSIGHTS.get(emotion, ""),
                    "box": [int(x), int(y), int(w), int(h)],
                    "scores": {
                        EMOTION_LABELS[i]: round(float(p) * 100.0, 2)
                        for i, p in enumerate(preds)
                    },
                }
            )

            if annotate:
                cv2.rectangle(annotated, (x, y), (x + w, y + h), (99, 102, 241), 2)
                label = f"{emotion} {confidence:.0f}%"
                cv2.putText(
                    annotated,
                    label,
                    (x, max(20, y - 10)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (99, 102, 241),
                    2,
                    cv2.LINE_AA,
                )

        return {"faces": results, "count": len(results), "annotated": annotated}

    def predict_file(self, image_path, annotate=False):
        """Run the pipeline on an image file path."""
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"Could not read image: {image_path}")
        return self.predict_array(img, annotate=annotate)

    def predict_base64(self, data_url, annotate=False):
        """Run the pipeline on a base64 data-URL (used by the webcam client)."""
        import base64

        if "," in data_url:
            data_url = data_url.split(",", 1)[1]
        raw = base64.b64decode(data_url)
        arr = np.frombuffer(raw, dtype=np.uint8)
        img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if img is None:
            raise ValueError("Could not decode base64 image data.")
        return self.predict_array(img, annotate=annotate)


def get_detector(app=None):
    """Factory returning the configured singleton detector."""
    if app is not None:
        return EmotionDetector(
            model_path=app.config.get("MODEL_PATH"),
            cascade_path=app.config.get("HAARCASCADE_PATH"),
        )
    return EmotionDetector()
