"""
routes/detection.py
====================
Emotion-detection blueprint:
  - GET  /detect         : detection page (webcam + image upload UI)
  - POST /detect/upload  : handle an uploaded image, run inference, save result
  - POST /detect/webcam  : handle a base64 webcam frame, run inference, save

Both handlers support multi-face detection and persist the dominant face's
result to the detection history.
"""

import os

from flask import (
    Blueprint,
    render_template,
    request,
    jsonify,
    current_app,
)
from flask_login import login_required, current_user

from extensions import db
from db_models import EmotionDetection, log_action
from forms import UploadForm
from utils import save_upload, allowed_file
from ai_engine import get_detector

detection_bp = Blueprint("detection", __name__)


def _persist_detection(result, source, image_path=None):
    """Save the dominant (highest-confidence) face to history; return summary."""
    if result["count"] == 0:
        return None
    dominant = max(result["faces"], key=lambda f: f["confidence"])
    record = EmotionDetection(
        user_id=current_user.id,
        emotion=dominant["emotion"],
        confidence=dominant["confidence"],
        source=source,
        image_path=image_path,
        faces_count=result["count"],
    )
    db.session.add(record)
    db.session.commit()
    log_action(
        f"Detection ({source}): {dominant['emotion']} {dominant['confidence']:.0f}%",
        user_id=current_user.id,
        ip_address=request.remote_addr,
    )
    return record


@detection_bp.route("/detect")
@login_required
def detect():
    return render_template("detect.html", form=UploadForm())


@detection_bp.route("/detect/upload", methods=["POST"])
@login_required
def detect_upload():
    if "image" not in request.files:
        return jsonify(success=False, error="No image provided."), 400

    file = request.files["image"]
    if file.filename == "" or not allowed_file(file.filename):
        return jsonify(success=False, error="Invalid or unsupported file."), 400

    rel_path, abs_path = save_upload(file)

    try:
        detector = get_detector(current_app)
        result = detector.predict_file(abs_path, annotate=False)
    except FileNotFoundError as e:
        return jsonify(success=False, error=str(e)), 503
    except Exception as e:  # pragma: no cover - defensive
        current_app.logger.exception("Upload detection failed")
        return jsonify(success=False, error=f"Detection failed: {e}"), 500

    if result["count"] == 0:
        # Remove the saved file if no face was found.
        try:
            os.remove(abs_path)
        except OSError:
            pass
        return jsonify(success=False, error="No face detected in the image."), 200

    record = _persist_detection(result, "image", rel_path)
    return jsonify(
        success=True,
        count=result["count"],
        faces=result["faces"],
        image_url=f"/static/{rel_path}",
        record_id=record.id if record else None,
    )


@detection_bp.route("/detect/webcam", methods=["POST"])
@login_required
def detect_webcam():
    payload = request.get_json(silent=True) or {}
    data_url = payload.get("image")
    save_history = payload.get("save", False)
    if not data_url:
        return jsonify(success=False, error="No frame data received."), 400

    try:
        detector = get_detector(current_app)
        result = detector.predict_base64(data_url, annotate=False)
    except FileNotFoundError as e:
        return jsonify(success=False, error=str(e)), 503
    except Exception as e:  # pragma: no cover - defensive
        current_app.logger.exception("Webcam detection failed")
        return jsonify(success=False, error=f"Detection failed: {e}"), 500

    record = None
    if save_history and result["count"] > 0:
        record = _persist_detection(result, "webcam", None)

    return jsonify(
        success=True,
        count=result["count"],
        faces=result["faces"],
        record_id=record.id if record else None,
    )
