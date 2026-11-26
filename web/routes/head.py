from flask import Blueprint, flash, g, redirect, render_template, request, url_for

from database.models import RequestStatus

from ..helpers import permission_required, services

bp = Blueprint("head", __name__, url_prefix="/head")


@bp.get("/")
@permission_required("approve_requests")
def dashboard():
    svc = services()
    return render_template(
        "head/dashboard.html",
        pending=svc.workflow.by_status(RequestStatus.PENDING_HEAD),
        decided=svc.workflow.recently_decided(),
        ov=svc.stats.overview(g.actor.role),
        appointments=svc.appointments.queue_for(g.actor),
        complaints=svc.complaints.list_all(g.actor),
        announcements=svc.announcements.visible_for(None, 30),
    )


@bp.post("/requests/<int:request_id>/decide")
@permission_required("approve_requests")
def decide(request_id):
    wf, note = services().workflow, request.form.get("note", "")
    if request.form.get("action") == "approve":
        wf.head_approve(g.actor, request_id, note)
        flash("تمت الموافقة على الطلب", "success")
    else:
        wf.head_reject(g.actor, request_id, note)
        flash("تم رفض الطلب", "success")
    return redirect(url_for("head.dashboard"))


@bp.post("/announcements")
@permission_required("publish_announcement")
def publish():
    f = request.form
    services().announcements.publish(g.actor, f.get("title"), f.get("body"), f.get("stage"))
    flash("تم نشر الإعلان", "success")
    return redirect(url_for("head.dashboard"))


@bp.post("/announcements/<int:announcement_id>/delete")
@permission_required("publish_announcement")
def delete_announcement(announcement_id):
    services().announcements.delete(g.actor, announcement_id)
    flash("تم حذف الإعلان", "success")
    return redirect(request.referrer or url_for("head.dashboard"))
