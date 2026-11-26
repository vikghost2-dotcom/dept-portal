from flask import Blueprint, flash, g, redirect, render_template, request, session, url_for

from core.roles import Role
from database.models import UserModel, db

from ..helpers import login_required

bp = Blueprint("auth", __name__)

HOME_BY_ROLE = {
    Role.HOST: "host.dashboard",
    Role.DEPT_HEAD: "head.dashboard",
    Role.RAPPORTEUR: "rapporteur.dashboard",
}


@bp.get("/")
def index():
    if g.actor is None:
        return redirect(url_for("auth.login"))
    return redirect(url_for(HOME_BY_ROLE.get(g.actor.role, "student.portal")))


@bp.route("/login", methods=["GET", "POST"])
def login():
    if g.actor is not None:
        return redirect(url_for("auth.index"))
    if request.method == "POST":
        raw_id = request.form.get("account_id", "").strip()
        password = request.form.get("password", "")
        user = db.session.get(UserModel, int(raw_id)) if raw_id.isdigit() and len(raw_id) < 10 else None
        from core.users import UserFactory
        domain = UserFactory.from_model(user) if user else None
        if domain is None or not domain.verify_password(password):
            flash("رقم الحساب أو كلمة المرور غير صحيحة", "error")
        elif user.is_deleted:
            flash("هذا الحساب معطّل. يرجى مراجعة إدارة النظام.", "error")
        else:
            csrf = session.get("csrf")
            session.clear()
            session["csrf"] = csrf
            session["account_id"] = user.account_id
            session["play_wireframe_intro"] = True  # one-shot post-login animation
            return redirect(url_for("auth.index"))
    return render_template("login.html")


@bp.post("/logout")
@login_required
def logout():
    session.clear()
    return redirect(url_for("auth.login"))
