"""
training/evaluate.py
===================
Evaluate a trained emotion model on the FER2013 test split.

Outputs
-------
- Overall test accuracy & loss
- Per-class precision / recall / F1 (classification report)
- Confusion matrix image -> training/confusion_matrix.png

Usage:
    python training/evaluate.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

import numpy as np  # noqa: E402

from model_arch import EMOTION_LABELS  # noqa: E402
from preprocess import prepare_datasets  # noqa: E402

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
MODEL_PATH = os.path.join(PROJECT_ROOT, "models", "emotion_model.h5")
CM_PLOT = os.path.join(os.path.dirname(__file__), "confusion_matrix.png")


def plot_confusion_matrix(cm):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(8, 7))
    im = ax.imshow(cm, interpolation="nearest", cmap="Blues")
    fig.colorbar(im, ax=ax)
    ticks = np.arange(len(EMOTION_LABELS))
    ax.set_xticks(ticks)
    ax.set_yticks(ticks)
    ax.set_xticklabels(EMOTION_LABELS, rotation=45, ha="right")
    ax.set_yticklabels(EMOTION_LABELS)
    ax.set_ylabel("True label")
    ax.set_xlabel("Predicted label")
    ax.set_title("Confusion Matrix")

    thresh = cm.max() / 2.0 if cm.max() else 0.5
    for i in range(cm.shape[0]):
        for j in range(cm.shape[1]):
            ax.text(j, i, format(cm[i, j], "d"), ha="center",
                    color="white" if cm[i, j] > thresh else "black")
    fig.tight_layout()
    fig.savefig(CM_PLOT, dpi=120)
    print(f"[evaluate] saved confusion matrix -> {CM_PLOT}")


def main():
    if not os.path.exists(MODEL_PATH):
        raise FileNotFoundError(
            f"No model at {MODEL_PATH}. Train first with `python training/train.py`."
        )

    from tensorflow.keras.models import load_model
    from sklearn.metrics import classification_report, confusion_matrix

    print("[evaluate] loading datasets & model ...")
    *_, X_test, y_test = prepare_datasets()
    model = load_model(MODEL_PATH, compile=False)

    y_prob = model.predict(X_test, verbose=0)
    y_pred = np.argmax(y_prob, axis=1)
    y_true = np.argmax(y_test, axis=1)

    acc = float(np.mean(y_pred == y_true))
    print(f"\n[evaluate] TEST accuracy: {acc * 100:.2f}%\n")
    print(classification_report(y_true, y_pred, target_names=EMOTION_LABELS, digits=4))

    cm = confusion_matrix(y_true, y_pred)
    print("Confusion matrix:\n", cm)
    plot_confusion_matrix(cm)


if __name__ == "__main__":
    main()
