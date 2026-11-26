from flask import Blueprint, g, jsonify, redirect, render_template, url_for

from core.notifications import NotificationService

from ..helpers import login_required, services

bp = Blueprint("notifications", __name__, url_prefix="/notifications")


@bp.get("/")
@login_required
def index():
    return render_template("notifications.html",
                           items=services().notifications.list_for(g.user.account_id),
                           icons=NotificationService.ICONS)


@bp.get("/api")
@login_required
def api():
    """Polled by the navbar bell for the live unread badge + dropdown."""
    svc = services().notifications
    items = svc.list_for(g.user.account_id, limit=6)
    return jsonify(
        unread=svc.unread_count(g.user.account_id),
        items=[{"id": n.id, "title": n.title, "message": n.message, "read": n.is_read,
                "icon": NotificationService.ICONS.get(n.category, "🔔"),
                "time": n.created_at.strftime("%Y-%m-%d %H:%M"),
                "url": url_for("notifications.open", notification_id=n.id)} for n in items])


@bp.get("/<int:notification_id>/open")
@login_required
def open(notification_id):
    item = services().notifications.mark_read(g.user.account_id, notification_id)
    return redirect(item.link_url or url_for("notifications.index"))


@bp.post("/read-all")
@login_required
def read_all():
    services().notifications.mark_all_read(g.user.account_id)
    return redirect(url_for("notifications.index"))
