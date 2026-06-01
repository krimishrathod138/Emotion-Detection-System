"""
routes/api.py
=============
REST API (JSON) with JWT authentication. Mounted under /api by the app
factory and exempted from form-CSRF (tokens are sent in the Authorization
header instead).

Endpoints
---------
POST /api/register   -> create account
POST /api/login      -> obtain JWT
POST /api/logout     -> stateless ack (client discards token)
POST /api/detect     -> detect emotion from a base64 image (JWT)
POST /api/upload     -> detect emotion from a multipart image (JWT)
GET  /api/history    -> list the caller's detections (JWT)
GET  /api/analytics  -> caller's emotion distribution (JWT)
GET  /api/profile    -> caller's profile (JWT)
"""

from flask import Blueprint, request, jsonify, current_app

from extensions import db
from db_models import User, EmotionDetection, log_action
from utils import generate_jwt, jwt_required, allowed_file, save_upload
from ai_engine import get_detector, EMOTION_LABELS

api_bp = Blueprint("api", __name__)


def _save_detection(user, result, source, image_path=None):
    if result["count"] == 0:
        return None
    dominant = max(result["faces"], key=lambda f: f["confidence"])
    rec = EmotionDetection(
        user_id=user.id,
        emotion=dominant["emotion"],
        confidence=dominant["confidence"],
        source=source,
        image_path=image_path,
        faces_count=result["count"],
    )
    db.session.add(rec)
    db.session.commit()
    return rec


@api_bp.route("/register", methods=["POST"])
def api_register():
    data = request.get_json(silent=True) or {}
    fullname = (data.get("fullname") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not fullname or not email or len(password) < 8:
        return jsonify(error="fullname, valid email and password (>=8) required"), 400
    if User.query.filter_by(email=email).first():
        return jsonify(error="Email already registered"), 409

    user = User(fullname=fullname, email=email, role="user")
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    log_action("API register", user_id=user.id, ip_address=request.remote_addr)
    return jsonify(message="Account created", user=user.to_dict()), 201


@api_bp.route("/login", methods=["POST"])
def api_login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    user = User.query.filter_by(email=email).first()
    if not user or not user.check_password(password):
        return jsonify(error="Invalid credentials"), 401

    token = generate_jwt(user)
    log_action("API login", user_id=user.id, ip_address=request.remote_addr)
    return jsonify(token=token, token_type="Bearer", user=user.to_dict())


@api_bp.route("/logout", methods=["POST"])
@jwt_required
def api_logout():
    # Stateless JWT: client simply discards the token.
    return jsonify(message="Logged out")


@api_bp.route("/detect", methods=["POST"])
@jwt_required
def api_detect():
    data = request.get_json(silent=True) or {}
    image = data.get("image")
    save = bool(data.get("save", True))
    if not image:
        return jsonify(error="'image' (base64 data URL) required"), 400
    try:
        detector = get_detector(current_app)
        result = detector.predict_base64(image)
    except FileNotFoundError as e:
        return jsonify(error=str(e)), 503
    except Exception as e:
        return jsonify(error=f"Detection failed: {e}"), 500

    rec = _save_detection(request.jwt_user, result, "webcam") if save else None
    return jsonify(count=result["count"], faces=result["faces"],
                   record_id=rec.id if rec else None)


@api_bp.route("/upload", methods=["POST"])
@jwt_required
def api_upload():
    if "image" not in request.files:
        return jsonify(error="multipart 'image' file required"), 400
    file = request.files["image"]
    if file.filename == "" or not allowed_file(file.filename):
        return jsonify(error="Invalid or unsupported file"), 400

    rel_path, abs_path = save_upload(file)
    try:
        detector = get_detector(current_app)
        result = detector.predict_file(abs_path)
    except FileNotFoundError as e:
        return jsonify(error=str(e)), 503
    except Exception as e:
        return jsonify(error=f"Detection failed: {e}"), 500

    rec = _save_detection(request.jwt_user, result, "image", rel_path)
    return jsonify(count=result["count"], faces=result["faces"],
                   image_url=f"/static/{rel_path}",
                   record_id=rec.id if rec else None)


@api_bp.route("/history", methods=["GET"])
@jwt_required
def api_history():
    limit = min(request.args.get("limit", 50, type=int), 200)
    rows = (
        EmotionDetection.query.filter_by(user_id=request.jwt_user.id)
        .order_by(EmotionDetection.created_at.desc())
        .limit(limit)
        .all()
    )
    return jsonify(count=len(rows), detections=[r.to_dict() for r in rows])


@api_bp.route("/analytics", methods=["GET"])
@jwt_required
def api_analytics():
    distribution = {label: 0 for label in EMOTION_LABELS}
    rows = EmotionDetection.query.filter_by(user_id=request.jwt_user.id).all()
    for r in rows:
        if r.emotion in distribution:
            distribution[r.emotion] += 1
    return jsonify(total=len(rows), distribution=distribution)


@api_bp.route("/profile", methods=["GET"])
@jwt_required
def api_profile():
    return jsonify(user=request.jwt_user.to_dict())
