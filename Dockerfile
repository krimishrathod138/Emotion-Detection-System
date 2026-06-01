# ===== EmotionAI — production Docker image =====
FROM python:3.11-slim

# System deps for OpenCV (headless) + build tools.
RUN apt-get update && apt-get install -y --no-install-recommends \
        libglib2.0-0 libgl1 libsm6 libxext6 libxrender1 \
    && rm -rf /var/lib/apt/lists/*

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    FLASK_CONFIG=production \
    PORT=8000

WORKDIR /app

# Install Python deps first (layer caching).
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code.
COPY . .

# Build an initialised model so the container runs out of the box.
# Replace with a trained model by mounting models/emotion_model.h5.
RUN python training/build_model.py || true

EXPOSE 8000

CMD ["gunicorn", "-c", "gunicorn_config.py", "app:create_app()"]
