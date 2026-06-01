"""
routes/dashboard.py
===================
User-facing dashboard, analytics, detection history (search / filter /
download) and report exports (PDF / Excel).
"""

from collections import Counter
from datetime import datetime, timedelta

from flask import (
    Blueprint,
    render_template,
    request,
    jsonify,
    send_file,
)
from flask_login import login_required, current_user
from sqlalchemy import func

from extensions import db
from db_models import EmotionDetection
from ai_engine import EMOTION_LABELS, EMOTION_INSIGHTS
from utils import build_pdf_report, build_excel_report

dashboard_bp = Blueprint("dashboard", __name__)


def _user_detections_query():
    return EmotionDetection.query.filter_by(user_id=current_user.id)


@dashboard_bp.route("/dashboard")
@login_required
def home():
    q = _user_detections_query()
    total = q.count()
    emotions = [d.emotion for d in q.all()]
    most_common = Counter(emotions).most_common(1)
    most_common_emotion = most_common[0][0] if most_common else "—"

    recent = q.order_by(EmotionDetection.created_at.desc()).limit(5).all()

    # Average confidence
    avg_conf = (
        db.session.query(func.avg(EmotionDetection.confidence))
        .filter_by(user_id=current_user.id)
        .scalar()
    )

    stats = {
        "total": total,
        "most_common": most_common_emotion,
        "avg_confidence": round(avg_conf, 1) if avg_conf else 0.0,
        "insight": EMOTION_INSIGHTS.get(most_common_emotion, "Start detecting to see insights."),
    }
    return render_template("dashboard.html", stats=stats, recent=recent)


@dashboard_bp.route("/analytics-data")
@login_required
def analytics_data():
    """JSON feed for the dashboard charts (Chart.js)."""
    q = _user_detections_query()

    # Emotion distribution (pie/bar)
    distribution = {label: 0 for label in EMOTION_LABELS}
    for d in q.all():
        if d.emotion in distribution:
            distribution[d.emotion] += 1

    # Last 7 days trend (line)
    today = datetime.utcnow().date()
    days = [(today - timedelta(days=i)) for i in range(6, -1, -1)]
    daily_counts = []
    labels = []
    for day in days:
        start = datetime.combine(day, datetime.min.time())
        end = start + timedelta(days=1)
        count = q.filter(
            EmotionDetection.created_at >= start,
            EmotionDetection.created_at < end,
        ).count()
        daily_counts.append(count)
        labels.append(day.strftime("%a"))

    # Monthly (last 6 months)
    monthly_labels, monthly_counts = [], []
    ref = today.replace(day=1)
    for i in range(5, -1, -1):
        # Compute the month that is `i` months before the current month.
        year = ref.year
        month = ref.month - i
        while month <= 0:
            month += 12
            year -= 1
        m_start = datetime(year, month, 1)
        if month == 12:
            m_end = datetime(year + 1, 1, 1)
        else:
            m_end = datetime(year, month + 1, 1)
        count = q.filter(
            EmotionDetection.created_at >= m_start,
            EmotionDetection.created_at < m_end,
        ).count()
        monthly_labels.append(m_start.strftime("%b"))
        monthly_counts.append(count)

    return jsonify(
        distribution=distribution,
        weekly={"labels": labels, "counts": daily_counts},
        monthly={"labels": monthly_labels, "counts": monthly_counts},
    )


@dashboard_bp.route("/history")
@login_required
def history():
    q = _user_detections_query()

    # --- Search / filter ---
    emotion_filter = request.args.get("emotion", "").strip()
    source_filter = request.args.get("source", "").strip()
    date_filter = request.args.get("date", "").strip()

    if emotion_filter:
        q = q.filter(EmotionDetection.emotion == emotion_filter)
    if source_filter:
        q = q.filter(EmotionDetection.source == source_filter)
    if date_filter:
        try:
            day = datetime.strptime(date_filter, "%Y-%m-%d").date()
            start = datetime.combine(day, datetime.min.time())
            end = start + timedelta(days=1)
            q = q.filter(
                EmotionDetection.created_at >= start,
                EmotionDetection.created_at < end,
            )
        except ValueError:
            pass

    page = request.args.get("page", 1, type=int)
    pagination = q.order_by(EmotionDetection.created_at.desc()).paginate(
        page=page, per_page=10, error_out=False
    )

    return render_template(
        "history.html",
        detections=pagination.items,
        pagination=pagination,
        filters={
            "emotion": emotion_filter,
            "source": source_filter,
            "date": date_filter,
        },
    )


@dashboard_bp.route("/history/export/<fmt>")
@login_required
def export_history(fmt):
    detections = (
        _user_detections_query()
        .order_by(EmotionDetection.created_at.desc())
        .all()
    )
    if fmt == "pdf":
        buf = build_pdf_report(current_user, detections)
        return send_file(
            buf,
            mimetype="application/pdf",
            as_attachment=True,
            download_name="emotion_report.pdf",
        )
    if fmt == "excel":
        buf = build_excel_report(current_user, detections)
        return send_file(
            buf,
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            as_attachment=True,
            download_name="emotion_report.xlsx",
        )
    return jsonify(error="Unsupported format"), 400


@dashboard_bp.route("/history/delete/<int:detection_id>", methods=["POST"])
@login_required
def delete_detection(detection_id):
    record = EmotionDetection.query.filter_by(
        id=detection_id, user_id=current_user.id
    ).first_or_404()
    db.session.delete(record)
    db.session.commit()
    return jsonify(success=True)
