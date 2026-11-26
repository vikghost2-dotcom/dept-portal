from flask import Blueprint, flash, g, redirect, render_template, request, url_for

from core.workflow import RequestWorkflow

from ..helpers import login_required, permission_required, services

bp = Blueprint("student", __name__)


@bp.get("/portal")
@permission_required("view_schedule")
def portal():
    svc = services()
    stage = g.user.stage or 1
    try:
        stage = int(request.args.get("stage", stage))
    except ValueError:
        pass
    stage = stage if stage in (1, 2, 3, 4) else 1
    can_submit = g.actor.has_permission("submit_request")
    return render_template(
        "student/portal.html",
        stage=stage, schedule=svc.schedules.for_stage(stage),
        announcements=svc.announcements.visible_for(g.user.stage),
        my_requests=svc.workflow.for_student(g.user.account_id),
        request_types=RequestWorkflow.REQUEST_TYPES, can_submit=can_submit,
        can_complain=g.actor.has_permission("submit_complaint"),
        can_book=g.actor.has_permission("book_appointment"),
        appointments=svc.appointments.for_student(g.user.account_id),
    )


@bp.post("/portal/request")
@permission_required("submit_request")
def submit_request():
    f = request.form
    req = services().workflow.submit(g.actor, f.get("req_type"), f.get("details"))
    flash(f"تم تقديم طلبك (رقم #{req.id}) بنجاح", "success")
    return redirect(url_for("student.portal") + "#requests")


@bp.post("/portal/complaint")
@permission_required("submit_complaint")
def submit_complaint():
    services().complaints.submit(request.form.get("content"))
    flash("تم إرسال رسالتك إلى رئيس القسم بشكل مجهول", "success")
    return redirect(url_for("student.portal") + "#complaint")


@bp.get("/profile")
@login_required
def profile():
    return render_template("student/profile.html", permissions=g.actor.get_permissions())


@bp.post("/profile/password")
@login_required
def change_password():
    f = request.form
    if f.get("new_password") != f.get("confirm_password"):
        flash("تأكيد كلمة المرور غير مطابق", "error")
    else:
        services().accounts.change_password(g.actor, f.get("old_password"), f.get("new_password"))
        flash("تم تغيير كلمة المرور", "success")
    return redirect(url_for("student.profile"))
