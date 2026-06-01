"""
routes/admin.py
===============
Admin panel (role-based access control). Provides system-wide analytics,
user management, detection reports, audit-log monitoring and exports.
All routes are guarded by @admin_required.
"""

from collections import Counter

from flask import (
    Blueprint,
    render_template,
    request,
    jsonify,
    redirect,
    url_for,
    flash,
)
from flask_login import login_required, current_user
from sqlalchemy import func

from extensions import db
from db_models import User, EmotionDetection, AuditLog, log_action
from utils import admin_required

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/")
@login_required
@admin_required
def dashboard():
    total_users = User.query.count()
    total_detections = EmotionDetection.query.count()

    emotions = [d.emotion for d in EmotionDetection.query.all()]
    most_common = Counter(emotions).most_common(1)
    most_common_emotion = most_common[0][0] if most_common else "—"

    avg_conf = db.session.query(func.avg(EmotionDetection.confidence)).scalar()

    recent_users = User.query.order_by(User.created_at.desc()).limit(5).all()
    recent_logs = AuditLog.query.order_by(AuditLog.timestamp.desc()).limit(8).all()

    stats = {
        "total_users": total_users,
        "total_detections": total_detections,
        "most_common": most_common_emotion,
        "avg_confidence": round(avg_conf, 1) if avg_conf else 0.0,
    }
    return render_template(
        "admin.html",
        stats=stats,
        recent_users=recent_users,
        recent_logs=recent_logs,
        users=User.query.order_by(User.created_at.desc()).all(),
    )


@admin_bp.route("/analytics-data")
@login_required
@admin_required
def analytics_data():
    """System-wide chart feed for the admin dashboard."""
    from ai_engine import EMOTION_LABELS

    distribution = {label: 0 for label in EMOTION_LABELS}
    for d in EmotionDetection.query.all():
        if d.emotion in distribution:
            distribution[d.emotion] += 1

    # Detections per user (top 8)
    rows = (
        db.session.query(User.fullname, func.count(EmotionDetection.id))
        .join(EmotionDetection, EmotionDetection.user_id == User.id)
        .group_by(User.id)
        .order_by(func.count(EmotionDetection.id).desc())
        .limit(8)
        .all()
    )
    per_user = {"labels": [r[0] for r in rows], "counts": [r[1] for r in rows]}

    return jsonify(distribution=distribution, per_user=per_user)


@admin_bp.route("/users/<int:user_id>/delete", methods=["POST"])
@login_required
@admin_required
def delete_user(user_id):
    if user_id == current_user.id:
        return jsonify(success=False, error="You cannot delete your own account."), 400
    user = User.query.get_or_404(user_id)
    db.session.delete(user)
    db.session.commit()
    log_action(f"Admin deleted user #{user_id}", user_id=current_user.id,
               ip_address=request.remote_addr)
    return jsonify(success=True)


@admin_bp.route("/users/<int:user_id>/role", methods=["POST"])
@login_required
@admin_required
def toggle_role(user_id):
    if user_id == current_user.id:
        return jsonify(success=False, error="You cannot change your own role."), 400
    user = User.query.get_or_404(user_id)
    user.role = "admin" if user.role == "user" else "user"
    db.session.commit()
    log_action(f"Admin set user #{user_id} role to {user.role}",
               user_id=current_user.id, ip_address=request.remote_addr)
    return jsonify(success=True, role=user.role)


@admin_bp.route("/logs")
@login_required
@admin_required
def logs():
    page = request.args.get("page", 1, type=int)
    pagination = AuditLog.query.order_by(AuditLog.timestamp.desc()).paginate(
        page=page, per_page=20, error_out=False
    )
    return render_template("admin_logs.html", pagination=pagination,
                           logs=pagination.items)


@admin_bp.route("/export/<fmt>")
@login_required
@admin_required
def export_reports(fmt):
    from flask import send_file
    from utils import build_pdf_report, build_excel_report

    detections = EmotionDetection.query.order_by(
        EmotionDetection.created_at.desc()
    ).all()
    # Reuse the per-user report builders with the admin as the header.
    if fmt == "pdf":
        buf = build_pdf_report(current_user, detections)
        return send_file(buf, mimetype="application/pdf", as_attachment=True,
                         download_name="system_report.pdf")
    if fmt == "excel":
        buf = build_excel_report(current_user, detections)
        return send_file(
            buf,
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            as_attachment=True,
            download_name="system_report.xlsx",
        )
    return jsonify(error="Unsupported format"), 400
