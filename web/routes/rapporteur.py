from flask import Blueprint, flash, g, redirect, render_template, request, url_for

from core.services import STAGES
from database.models import RequestStatus

from ..helpers import permission_required, services

bp = Blueprint("rapporteur", __name__, url_prefix="/rapporteur")


@bp.get("/")
@permission_required("review_requests")
def dashboard():
    svc = services()
    try:
        stage = int(request.args.get("stage", 1))
    except ValueError:
        stage = 1
    stage = stage if stage in STAGES else 1
    return render_template(
        "rapporteur/dashboard.html",
        pending=svc.workflow.by_status(RequestStatus.PENDING_RAPPORTEUR),
        stage=stage, stages=STAGES, ov=svc.stats.overview(g.actor.role),
        appointments=svc.appointments.queue_for(g.actor), approved=svc.workflow.recently_approved(),
        schedule=svc.schedules.for_stage(stage),
        announcements=svc.announcements.visible_for(None, 30),
    )


@bp.post("/requests/<int:request_id>/decide")
@permission_required("review_requests")
def decide(request_id):
    wf, note = services().workflow, request.form.get("note", "")
    if request.form.get("action") == "forward":
        wf.rapporteur_forward(g.actor, request_id, note)
        flash("تمت إحالة الطلب إلى رئيس القسم", "success")
    else:
        wf.rapporteur_reject(g.actor, request_id, note)
        flash("تم رفض الطلب", "success")
    return redirect(url_for("rapporteur.dashboard"))


def _schedule_fields(f):
    return (f.get("stage"), f.get("day"), f.get("start_time"), f.get("end_time"),
            f.get("subject"), f.get("instructor"), f.get("room"))


@bp.post("/schedule")
@permission_required("manage_schedule")
def add_schedule():
    item = services().schedules.add(g.actor, *_schedule_fields(request.form))
    flash("تمت إضافة الحصة", "success")
    return redirect(url_for("rapporteur.dashboard", stage=item.stage) + "#schedule")


@bp.post("/schedule/<int:schedule_id>/edit")
@permission_required("manage_schedule")
def edit_schedule(schedule_id):
    item = services().schedules.update(g.actor, schedule_id, *_schedule_fields(request.form))
    flash("تم تعديل الحصة", "success")
    return redirect(url_for("rapporteur.dashboard", stage=item.stage) + "#schedule")


@bp.post("/schedule/<int:schedule_id>/delete")
@permission_required("manage_schedule")
def delete_schedule(schedule_id):
    services().schedules.delete(g.actor, schedule_id)
    flash("تم حذف الحصة", "success")
    return redirect((request.referrer or url_for("rapporteur.dashboard")))


@bp.post("/announcements")
@permission_required("publish_announcement")
def publish():
    f = request.form
    services().announcements.publish(g.actor, f.get("title"), f.get("body"), f.get("stage"))
    flash("تم نشر الإعلان", "success")
    return redirect(url_for("rapporteur.dashboard") + "#announcements")


@bp.post("/announcements/<int:announcement_id>/delete")
@permission_required("publish_announcement")
def delete_announcement(announcement_id):
    services().announcements.delete(g.actor, announcement_id)
    flash("تم حذف الإعلان", "success")
    return redirect(url_for("rapporteur.dashboard") + "#announcements")
