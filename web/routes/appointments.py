from flask import Blueprint, flash, g, redirect, request, url_for

from ..helpers import login_required, permission_required, services

bp = Blueprint("appointments", __name__, url_prefix="/appointments")


@bp.post("/book")
@permission_required("book_appointment")
def book():
    f = request.form
    services().appointments.book(g.actor, f.get("target_role"), f.get("scheduled_at"), f.get("reason"))
    flash("تم إرسال طلب الموعد", "success")
    return redirect(url_for("student.portal") + "#appointments")


@bp.post("/<int:appointment_id>/cancel-own")
@login_required
def cancel_own(appointment_id):
    services().appointments.cancel_own(g.actor, appointment_id)
    flash("تم إلغاء الموعد", "success")
    return redirect(url_for("student.portal") + "#appointments")


@bp.post("/<int:appointment_id>/<action>")
@permission_required("manage_appointments")
def handle(appointment_id, action):
    mgr, note = services().appointments, request.form.get("note", "")
    actions = {"confirm": (mgr.confirm, "تم تأكيد الموعد"),
               "complete": (mgr.complete, "تم تسجيل المقابلة كمكتملة"),
               "cancel": (mgr.cancel, "تم إلغاء الموعد")}
    if action not in actions:
        flash("إجراء غير معروف", "error")
    else:
        func, msg = actions[action]
        func(g.actor, appointment_id, note)
        flash(msg, "success")
    return redirect((request.referrer or url_for("auth.index")).split("#")[0] + "#appointments")
