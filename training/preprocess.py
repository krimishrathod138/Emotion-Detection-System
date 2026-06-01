"""
training/preprocess.py
=====================
Data preprocessing, cleaning and augmentation for the FER2013 dataset.

FER2013 is distributed as a single CSV (`fer2013.csv`) with columns:
    emotion (0-6), pixels (space-separated 48x48 grayscale), Usage

Place the CSV at:  training/dataset/fer2013.csv
(Download: https://www.kaggle.com/datasets/msambare/fer2013 or
 https://www.kaggle.com/datasets/deadskull7/fer2013)

This module:
  1. Loads & validates the CSV.
  2. Cleans rows (drops malformed / wrong-length pixel strings).
  3. Reshapes pixels -> (48,48,1) float tensors, normalised to [0,1].
  4. One-hot encodes the 7 emotion labels.
  5. Splits into train / validation / test sets.
  6. Builds an augmenting ImageDataGenerator for the training set.
"""

import os

os.environ.setdefault("TF_USE_LEGACY_KERAS", "1")

import numpy as np
import pandas as pd

IMG_SIZE = 48
NUM_CLASSES = 7
# FER2013 label index -> name (this is the canonical FER2013 order).
EMOTION_LABELS = ["Angry", "Disgust", "Fear", "Happy", "Sad", "Surprise", "Neutral"]

DATASET_DIR = os.path.join(os.path.dirname(__file__), "dataset")
DEFAULT_CSV = os.path.join(DATASET_DIR, "fer2013.csv")


def load_fer2013(csv_path: str = DEFAULT_CSV):
    """Load and clean the FER2013 CSV. Returns a cleaned DataFrame."""
    if not os.path.exists(csv_path):
        raise FileNotFoundError(
            f"FER2013 CSV not found at '{csv_path}'.\n"
            "Download it from Kaggle and place it at training/dataset/fer2013.csv"
        )

    df = pd.read_csv(csv_path)
    required = {"emotion", "pixels"}
    if not required.issubset(df.columns):
        raise ValueError(f"CSV must contain columns {required}, got {list(df.columns)}")

    # --- Cleaning ---
    before = len(df)
    df = df.dropna(subset=["emotion", "pixels"])
    df = df[df["emotion"].between(0, NUM_CLASSES - 1)]

    def _valid_pixels(p):
        return len(str(p).split()) == IMG_SIZE * IMG_SIZE

    df = df[df["pixels"].apply(_valid_pixels)]
    after = len(df)
    print(f"[preprocess] cleaned dataset: kept {after}/{before} rows "
          f"({before - after} dropped).")
    return df.reset_index(drop=True)


def _pixels_to_array(pixel_strings):
    """Convert a series of space-separated pixel strings into a tensor."""
    data = np.array(
        [np.fromstring(p, sep=" ", dtype=np.float32) for p in pixel_strings]
    )
    data = data.reshape(-1, IMG_SIZE, IMG_SIZE, 1)
    data = (data / 255.0 - 0.5) * 2.0  # normalise to [-1, 1] (matches inference)
    return data


def prepare_datasets(csv_path: str = DEFAULT_CSV, val_split: float = 0.1):
    """
    Returns (X_train, y_train, X_val, y_val, X_test, y_test).

    Uses FER2013's own 'Usage' column when present (Training / PublicTest /
    PrivateTest); otherwise falls back to a random split.
    """
    from tensorflow.keras.utils import to_categorical

    df = load_fer2013(csv_path)
    X = _pixels_to_array(df["pixels"].values)
    y = to_categorical(df["emotion"].values, num_classes=NUM_CLASSES)

    if "Usage" in df.columns:
        train_mask = df["Usage"] == "Training"
        val_mask = df["Usage"] == "PublicTest"
        test_mask = df["Usage"] == "PrivateTest"
        X_train, y_train = X[train_mask.values], y[train_mask.values]
        X_val, y_val = X[val_mask.values], y[val_mask.values]
        X_test, y_test = X[test_mask.values], y[test_mask.values]
        # If the official split is empty, fall back below.
        if len(X_train) and len(X_val) and len(X_test):
            print(f"[preprocess] official split -> train={len(X_train)}, "
                  f"val={len(X_val)}, test={len(X_test)}")
            return X_train, y_train, X_val, y_val, X_test, y_test

    # Random split fallback
    from sklearn.model_selection import train_test_split

    X_train, X_tmp, y_train, y_tmp = train_test_split(
        X, y, test_size=2 * val_split, random_state=42, stratify=y
    )
    X_val, X_test, y_val, y_test = train_test_split(
        X_tmp, y_tmp, test_size=0.5, random_state=42, stratify=y_tmp
    )
    print(f"[preprocess] random split -> train={len(X_train)}, "
          f"val={len(X_val)}, test={len(X_test)}")
    return X_train, y_train, X_val, y_val, X_test, y_test


def build_augmenter():
    """Return a Keras ImageDataGenerator with sensible face augmentations."""
    from tensorflow.keras.preprocessing.image import ImageDataGenerator

    return ImageDataGenerator(
        rotation_range=12,
        width_shift_range=0.1,
        height_shift_range=0.1,
        zoom_range=0.1,
        horizontal_flip=True,
        fill_mode="nearest",
    )


def class_weights(y_train):
    """Compute balanced class weights to offset FER2013's class imbalance."""
    from sklearn.utils.class_weight import compute_class_weight

    y_int = np.argmax(y_train, axis=1)
    weights = compute_class_weight(
        class_weight="balanced", classes=np.unique(y_int), y=y_int
    )
    return {int(c): float(w) for c, w in zip(np.unique(y_int), weights)}


if __name__ == "__main__":
    # Quick sanity check when run directly.
    Xtr, ytr, Xv, yv, Xte, yte = prepare_datasets()
    print("Shapes:", Xtr.shape, ytr.shape, Xv.shape, Xte.shape)
    print("Class weights:", class_weights(ytr))
