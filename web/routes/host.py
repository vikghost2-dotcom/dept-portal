from flask import Blueprint, flash, g, redirect, render_template, request, url_for
from sqlalchemy import func, select

from core.roles import Role
from database.models import (AnnouncementModel, ComplaintModel, OfficialRequestModel,
                             ScheduleModel, UserModel, db)

from ..helpers import permission_required, services

bp = Blueprint("host", __name__, url_prefix="/host")


@bp.get("/")
@permission_required("manage_accounts")
def dashboard():
    svc = services()
    q = request.args.get("q", "")
    count = lambda col: db.session.scalar(select(func.count()).select_from(col)) or 0
    stats = {
        "users": db.session.scalar(select(func.count()).select_from(UserModel).where(UserModel.is_deleted.is_(False))),
        "disabled": db.session.scalar(select(func.count()).select_from(UserModel).where(UserModel.is_deleted.is_(True))),
        "requests": count(OfficialRequestModel),
        "announcements": count(AnnouncementModel),
        "schedules": count(ScheduleModel),
        "complaints": count(ComplaintModel),
    }
    by_role = {r: db.session.scalar(select(func.count()).select_from(UserModel)
                                    .where(UserModel.role == int(r), UserModel.is_deleted.is_(False)))
               for r in Role}
    return render_template("host/dashboard.html", accounts=svc.accounts.search(q), q=q, stats=stats,
                           by_role=by_role, ov=svc.stats.overview(g.actor.role), approved=svc.workflow.recently_approved(), logs=svc.audit.recent(100),
                           assignable=[r for r in Role if r < g.actor.role])


@bp.post("/create")
@permission_required("manage_accounts")
def create():
    f = request.form
    user = services().accounts.create_account(g.actor, f.get("full_name"), f.get("password"),
                                              f.get("role"), f.get("stage"))
    flash(f"تم إنشاء الحساب {user.display_code} بنجاح", "success")
    return redirect(url_for("host.dashboard"))


@bp.post("/<int:account_id>/role")
@permission_required("manage_accounts")
def change_role(account_id):
    user = services().accounts.promote_or_demote_id(g.actor, account_id, request.form.get("role"),
                                                    request.form.get("stage"))
    flash(f"تم تغيير الدور. الرمز الجديد: {user.display_code}", "success")
    return redirect(request.referrer or url_for("host.dashboard"))


@bp.post("/<int:account_id>/disable")
@permission_required("manage_accounts")
def disable(account_id):
    services().accounts.soft_delete_id(g.actor, account_id)
    flash("تم تعطيل الحساب", "success")
    return redirect(request.referrer or url_for("host.dashboard"))


@bp.post("/<int:account_id>/restore")
@permission_required("manage_accounts")
def restore(account_id):
    services().accounts.restore_id(g.actor, account_id)
    flash("تمت استعادة الحساب", "success")
    return redirect(request.referrer or url_for("host.dashboard"))


@bp.post("/<int:account_id>/hard-delete")
@permission_required("hard_delete")
def hard_delete(account_id):
    services().accounts.hard_delete_id(g.actor, account_id)
    flash("تم الحذف النهائي للحساب", "success")
    return redirect(request.referrer or url_for("host.dashboard"))


@bp.post("/settings")
@permission_required("manage_settings")
def update_settings():
    f = request.form
    services().settings.update(g.actor, f.get("university_name"), f.get("college_name"), f.get("department_name"))
    flash("تم حفظ هوية القسم", "success")
    return redirect(url_for("host.dashboard") + "#settings")