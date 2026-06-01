"""
training/model_arch.py
======================
CNN architecture definition for FER2013 emotion classification.

A compact but effective VGG-style convolutional network:
  - 4 convolutional blocks (Conv-BN-Conv-BN-Pool-Dropout) with growing depth
  - Global feature head with dense + dropout
  - Softmax over 7 emotion classes

Input : 48x48x1 grayscale face crops (FER2013 standard)
Output: 7-way softmax (Angry, Disgust, Fear, Happy, Sad, Surprise, Neutral)

Shared by `build_model.py` (bootstrap) and `train.py` (real training) so the
saved .h5 always matches what `ai_engine.py` loads.
"""

import os

# Keras 2 compatibility (consistent with the shipped pre-trained model).
os.environ.setdefault("TF_USE_LEGACY_KERAS", "1")

NUM_CLASSES = 7
IMG_SIZE = 48
EMOTION_LABELS = ["Angry", "Disgust", "Fear", "Happy", "Sad", "Surprise", "Neutral"]


def build_emotion_model(num_classes: int = NUM_CLASSES):
    """Construct and return the (uncompiled) Keras CNN model."""
    from tensorflow.keras.models import Sequential
    from tensorflow.keras.layers import (
        Conv2D,
        BatchNormalization,
        MaxPooling2D,
        Dropout,
        Flatten,
        Dense,
        Input,
    )

    model = Sequential(name="EmotionCNN")
    model.add(Input(shape=(IMG_SIZE, IMG_SIZE, 1)))

    # Block 1
    model.add(Conv2D(64, (3, 3), padding="same", activation="relu"))
    model.add(BatchNormalization())
    model.add(Conv2D(64, (3, 3), padding="same", activation="relu"))
    model.add(BatchNormalization())
    model.add(MaxPooling2D(pool_size=(2, 2)))
    model.add(Dropout(0.25))

    # Block 2
    model.add(Conv2D(128, (3, 3), padding="same", activation="relu"))
    model.add(BatchNormalization())
    model.add(Conv2D(128, (3, 3), padding="same", activation="relu"))
    model.add(BatchNormalization())
    model.add(MaxPooling2D(pool_size=(2, 2)))
    model.add(Dropout(0.3))

    # Block 3
    model.add(Conv2D(256, (3, 3), padding="same", activation="relu"))
    model.add(BatchNormalization())
    model.add(Conv2D(256, (3, 3), padding="same", activation="relu"))
    model.add(BatchNormalization())
    model.add(MaxPooling2D(pool_size=(2, 2)))
    model.add(Dropout(0.35))

    # Block 4
    model.add(Conv2D(512, (3, 3), padding="same", activation="relu"))
    model.add(BatchNormalization())
    model.add(Conv2D(512, (3, 3), padding="same", activation="relu"))
    model.add(BatchNormalization())
    model.add(MaxPooling2D(pool_size=(2, 2)))
    model.add(Dropout(0.4))

    # Classification head
    model.add(Flatten())
    model.add(Dense(256, activation="relu"))
    model.add(BatchNormalization())
    model.add(Dropout(0.5))
    model.add(Dense(num_classes, activation="softmax"))

    return model


def compile_model(model, learning_rate: float = 1e-3):
    """Compile the model with Adam + categorical cross-entropy."""
    from tensorflow.keras.optimizers import Adam

    model.compile(
        optimizer=Adam(learning_rate=learning_rate),
        loss="categorical_crossentropy",
        metrics=["accuracy"],
    )
    return model
