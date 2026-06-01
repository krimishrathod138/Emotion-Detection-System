"""
training/train.py
================
End-to-end training pipeline for the FER2013 emotion-detection CNN.

Pipeline
--------
1. Load + clean + split FER2013 (via preprocess.py).
2. Build & compile the CNN (via model_arch.py).
3. Train with data augmentation, class weighting and callbacks
   (EarlyStopping, ReduceLROnPlateau, ModelCheckpoint).
4. Save the best model to models/emotion_model.h5.
5. Plot & save training curves to training/training_history.png.

Usage:
    python training/train.py --epochs 60 --batch-size 64

Target: 85%+ validation accuracy (achievable with ~60-100 epochs on GPU).
"""

import os
import sys
import argparse

sys.path.insert(0, os.path.dirname(__file__))

from model_arch import build_emotion_model, compile_model, EMOTION_LABELS  # noqa: E402
from preprocess import prepare_datasets, build_augmenter, class_weights  # noqa: E402

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
MODEL_PATH = os.path.join(PROJECT_ROOT, "models", "emotion_model.h5")
HISTORY_PLOT = os.path.join(os.path.dirname(__file__), "training_history.png")


def plot_history(history):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4))
    ax1.plot(history.history["accuracy"], label="train")
    ax1.plot(history.history["val_accuracy"], label="val")
    ax1.set_title("Accuracy")
    ax1.set_xlabel("epoch")
    ax1.legend()

    ax2.plot(history.history["loss"], label="train")
    ax2.plot(history.history["val_loss"], label="val")
    ax2.set_title("Loss")
    ax2.set_xlabel("epoch")
    ax2.legend()

    fig.tight_layout()
    fig.savefig(HISTORY_PLOT, dpi=120)
    print(f"[train] saved training curves -> {HISTORY_PLOT}")


def main():
    parser = argparse.ArgumentParser(description="Train FER2013 emotion CNN")
    parser.add_argument("--epochs", type=int, default=60)
    parser.add_argument("--batch-size", type=int, default=64)
    parser.add_argument("--lr", type=float, default=1e-3)
    args = parser.parse_args()

    from tensorflow.keras.callbacks import (
        EarlyStopping,
        ReduceLROnPlateau,
        ModelCheckpoint,
    )

    print("[train] preparing datasets ...")
    X_train, y_train, X_val, y_val, X_test, y_test = prepare_datasets()

    print("[train] building model ...")
    model = build_emotion_model()
    compile_model(model, learning_rate=args.lr)
    model.summary()

    augmenter = build_augmenter()
    weights = class_weights(y_train)
    print(f"[train] class weights: {weights}")

    os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
    callbacks = [
        EarlyStopping(monitor="val_accuracy", patience=12,
                      restore_best_weights=True, verbose=1),
        ReduceLROnPlateau(monitor="val_loss", factor=0.5, patience=5,
                          min_lr=1e-6, verbose=1),
        ModelCheckpoint(MODEL_PATH, monitor="val_accuracy",
                        save_best_only=True, verbose=1),
    ]

    print(f"[train] training for up to {args.epochs} epochs ...")
    history = model.fit(
        augmenter.flow(X_train, y_train, batch_size=args.batch_size),
        validation_data=(X_val, y_val),
        epochs=args.epochs,
        class_weight=weights,
        callbacks=callbacks,
        verbose=1,
    )

    # Final evaluation on the held-out test set.
    test_loss, test_acc = model.evaluate(X_test, y_test, verbose=0)
    print(f"[train] TEST accuracy: {test_acc * 100:.2f}%  loss: {test_loss:.4f}")

    plot_history(history)
    # Ensure best weights are persisted (ModelCheckpoint already saved best).
    model.save(MODEL_PATH)
    print(f"[train] model saved -> {MODEL_PATH}")
    print(f"[train] classes: {EMOTION_LABELS}")


if __name__ == "__main__":
    main()
