"""
utils.py
========
Shared helpers: access-control decorators, file-upload safety, JWT issuing /
verification, and report (PDF / Excel) generation.
"""

import os
import uuid
import datetime
from functools import wraps

import jwt
from flask import current_app, abort, request, jsonify
from flask_login import current_user
from werkzeug.utils import secure_filename


# --------------------------------------------------------------------------- #
# Access control
# --------------------------------------------------------------------------- #
def admin_required(f):
    """Restrict a view to authenticated admins (role-based access control)."""

    @wraps(f)
    def wrapper(*args, **kwargs):
        if not current_user.is_authenticated:
            abort(401)
        if not current_user.is_admin:
            abort(403)
        return f(*args, **kwargs)

    return wrapper


# --------------------------------------------------------------------------- #
# Secure file uploads
# --------------------------------------------------------------------------- #
def allowed_file(filename: str) -> bool:
    allowed = current_app.config["ALLOWED_EXTENSIONS"]
    return "." in filename and filename.rsplit(".", 1)[1].lower() in allowed


def save_upload(file_storage) -> str:
    """
    Safely persist an uploaded file and return its web-relative path
    (e.g. 'uploads/abc123.jpg'). Filenames are randomised to avoid
    collisions and path-traversal.
    """
    original = secure_filename(file_storage.filename)
    ext = original.rsplit(".", 1)[1].lower() if "." in original else "jpg"
    unique = f"{uuid.uuid4().hex}.{ext}"
    abs_path = os.path.join(current_app.config["UPLOAD_FOLDER"], unique)
    file_storage.save(abs_path)
    return f"uploads/{unique}", abs_path


# --------------------------------------------------------------------------- #
# JWT (stateless API auth)
# --------------------------------------------------------------------------- #
def generate_jwt(user) -> str:
    payload = {
        "sub": str(user.id),
        "email": user.email,
        "role": user.role,
        "iat": datetime.datetime.utcnow(),
        "exp": datetime.datetime.utcnow()
        + datetime.timedelta(hours=current_app.config["JWT_EXPIRES_HOURS"]),
    }
    return jwt.encode(payload, current_app.config["JWT_SECRET_KEY"], algorithm="HS256")


def decode_jwt(token: str):
    return jwt.decode(
        token, current_app.config["JWT_SECRET_KEY"], algorithms=["HS256"]
    )


def jwt_required(f):
    """Decorator for REST endpoints — expects 'Authorization: Bearer <token>'."""

    @wraps(f)
    def wrapper(*args, **kwargs):
        from db_models import User

        auth = request.headers.get("Authorization", "")
        if not auth.startswith("Bearer "):
            return jsonify(error="Missing or invalid Authorization header"), 401
        token = auth.split(" ", 1)[1].strip()
        try:
            payload = decode_jwt(token)
        except jwt.ExpiredSignatureError:
            return jsonify(error="Token expired"), 401
        except jwt.InvalidTokenError:
            return jsonify(error="Invalid token"), 401

        user = User.query.get(int(payload["sub"]))
        if user is None:
            return jsonify(error="User not found"), 401
        request.jwt_user = user
        return f(*args, **kwargs)

    return wrapper


# --------------------------------------------------------------------------- #
# Report generation
# --------------------------------------------------------------------------- #
def build_pdf_report(user, detections):
    """Return an in-memory PDF (BytesIO) summarising a user's detections."""
    import io
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import cm
    from reportlab.platypus import (
        SimpleDocTemplate,
        Table,
        TableStyle,
        Paragraph,
        Spacer,
    )
    from reportlab.lib.styles import getSampleStyleSheet

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, title="Emotion Detection Report")
    styles = getSampleStyleSheet()
    elements = []

    elements.append(Paragraph("EmotionAI — Detection Report", styles["Title"]))
    elements.append(Spacer(1, 0.4 * cm))
    elements.append(Paragraph(f"User: {user.fullname} ({user.email})", styles["Normal"]))
    elements.append(
        Paragraph(
            f"Generated: {datetime.datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}",
            styles["Normal"],
        )
    )
    elements.append(Paragraph(f"Total records: {len(detections)}", styles["Normal"]))
    elements.append(Spacer(1, 0.5 * cm))

    data = [["#", "Emotion", "Confidence", "Source", "Date", "Time"]]
    for i, d in enumerate(detections, start=1):
        data.append(
            [
                str(i),
                d.emotion,
                f"{d.confidence:.1f}%",
                d.source,
                d.created_at.strftime("%Y-%m-%d"),
                d.created_at.strftime("%H:%M:%S"),
            ]
        )

    table = Table(data, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#6366F1")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F1F5F9")]),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elements.append(table)
    doc.build(elements)
    buffer.seek(0)
    return buffer


def build_excel_report(user, detections):
    """Return an in-memory XLSX (BytesIO) of a user's detections."""
    import io
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill

    wb = Workbook()
    ws = wb.active
    ws.title = "Detections"

    headers = ["#", "Emotion", "Confidence (%)", "Source", "Faces", "Date", "Time"]
    ws.append(headers)
    header_fill = PatternFill("solid", fgColor="6366F1")
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = header_fill

    for i, d in enumerate(detections, start=1):
        ws.append(
            [
                i,
                d.emotion,
                round(d.confidence, 2),
                d.source,
                d.faces_count,
                d.created_at.strftime("%Y-%m-%d"),
                d.created_at.strftime("%H:%M:%S"),
            ]
        )

    for col in ws.columns:
        width = max(len(str(c.value)) for c in col) + 4
        ws.column_dimensions[col[0].column_letter].width = width

    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer
