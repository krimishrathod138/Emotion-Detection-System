"""
training/build_model.py
======================
Bootstrap script — creates a VALID but UNTRAINED `models/emotion_model.h5`
so the web application runs end-to-end immediately (face detection works and
the model returns predictions; they just won't be accurate until you train).

Run real training afterwards with `python training/train.py` to overwrite this
file with accurate weights.

Usage:
    python training/build_model.py
"""

import os
import sys

# Allow importing the sibling module when run as a script.
sys.path.insert(0, os.path.dirname(__file__))

from model_arch import build_emotion_model, compile_model  # noqa: E402

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
MODEL_PATH = os.path.join(PROJECT_ROOT, "models", "emotion_model.h5")


def main():
    os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
    print("[build_model] constructing CNN architecture ...")
    model = build_emotion_model()
    compile_model(model)
    model.summary()
    model.save(MODEL_PATH)
    print(f"[build_model] saved initialised model -> {MODEL_PATH}")
    print("[build_model] NOTE: weights are random. Run train.py for real accuracy.")


if __name__ == "__main__":
    main()
