# FER2013 Dataset

This folder holds the training data. The dataset is **not** bundled with the
repository because of its size and licensing — download it from Kaggle.

## Download

- Primary: https://www.kaggle.com/datasets/msambare/fer2013
- Alternative (single CSV): https://www.kaggle.com/datasets/deadskull7/fer2013

## Expected layout

Place the CSV here:

```
training/dataset/fer2013.csv
```

The CSV has three columns:

| Column   | Description                                              |
|----------|----------------------------------------------------------|
| emotion  | Integer label 0–6                                        |
| pixels   | 2304 space-separated grayscale values (48×48 image)      |
| Usage    | `Training` / `PublicTest` / `PrivateTest`                |

## Label mapping (canonical FER2013 order)

| Index | Emotion  |
|-------|----------|
| 0     | Angry    |
| 1     | Disgust  |
| 2     | Fear     |
| 3     | Happy    |
| 4     | Sad      |
| 5     | Surprise |
| 6     | Neutral  |

## Train

```bash
python training/train.py --epochs 60 --batch-size 64
python training/evaluate.py
```
