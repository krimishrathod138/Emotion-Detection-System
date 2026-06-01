"""
training/predict.py
==================
Command-line emotion prediction for a single image — handy for testing the
trained model outside the web app.

Usage:
    python training/predict.py path/to/face.jpg
"""

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from ai_engine import EmotionDetector  # noqa: E402

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
MODEL_PATH = os.path.join(PROJECT_ROOT, "models", "emotion_model.h5")
CASCADE_PATH = os.path.join(PROJECT_ROOT, "models", "haarcascade.xml")


def main():
    if len(sys.argv) < 2:
        print("Usage: python training/predict.py <image_path>")
        sys.exit(1)

    image_path = sys.argv[1]
    if not os.path.exists(image_path):
        print(f"Image not found: {image_path}")
        sys.exit(1)

    detector = EmotionDetector(model_path=MODEL_PATH, cascade_path=CASCADE_PATH)
    result = detector.predict_file(image_path)

    if result["count"] == 0:
        print("No face detected.")
        return

    print(f"\nDetected {result['count']} face(s):\n")
    for i, face in enumerate(result["faces"], start=1):
        print(f"  Face {i}: {face['emotion']} ({face['confidence']:.1f}%)")
        top = sorted(face["scores"].items(), key=lambda kv: kv[1], reverse=True)[:3]
        print("    Top scores: " + ", ".join(f"{k} {v:.1f}%" for k, v in top))


if __name__ == "__main__":
    main()
