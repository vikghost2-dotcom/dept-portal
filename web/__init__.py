"""Flask application factory."""
import secrets
from types import SimpleNamespace

from flask import Flask, flash, g, redirect, render_template, request, session, url_for

from config import Config
from core.exceptions import DomainError
from core.appointments import AppointmentManager
from core.documents import DocumentVerificationService
from core.managers import AccountManager, AuditLogger
from core.notifications import NotificationService
from core.settings import DepartmentSettingsService, StatisticsService
from core.roles import Role
from core.services import DAYS, AnnouncementService, ComplaintService, ScheduleService
from core.users import UserFactory
from core.workflow import RequestWorkflow
from database.models import RequestStatus, UserModel, db
from database.seed import seed_database


def create_app(config_object=Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_object)
    db.init_app(app)

    audit = AuditLogger(db.session)
    notifier = NotificationService(db.session)
    documents = DocumentVerificationService(db.session)
    appointments = AppointmentManager(db.session, audit, notifier)
    app.extensions["services"] = SimpleNamespace(
        audit=audit,
        notifications=notifier,
        documents=documents,
        appointments=appointments,
        settings=DepartmentSettingsService(db.session, audit),
        stats=StatisticsService(db.session, appointments),
        accounts=AccountManager(db.session, audit, notifier),
        workflow=RequestWorkflow(db.session, audit, notifier, documents),
        announcements=AnnouncementService(db.session, audit, notifier),
        schedules=ScheduleService(db.session, audit),
        complaints=ComplaintService(db.session, audit),
    )
    from .routes import appointments as appointments_routes, auth, documents as documents_routes, head, host, notifications, rapporteur, student
    for module in (auth, host, head, rapporteur, student, notifications, documents_routes, appointments_routes):
        app.register_blueprint(module.bp)

    _register_hooks(app)
    with app.app_context():
        db.create_all()
        app.extensions['services'].settings.get()  # ensure the identity row exists
        seed_database(app.extensions["services"])
    return app


def _csrf_token() -> str:
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(16)
    return session["csrf"]


def _register_hooks(app: Flask) -> None:
    @app.before_request
    def load_user_and_check_csrf():
        if request.method == "POST":
            sent = request.form.get("csrf_token", "")
            if not sent or not secrets.compare_digest(sent, session.get("csrf", "")):
                flash("انتهت صلاحية الجلسة، حاول مرة أخرى.", "error")
                return redirect(request.referrer or url_for("auth.login"))
        g.user = g.actor = None
        account_id = session.get("account_id")
        if account_id:
            model = db.session.get(UserModel, account_id)
            if model is None or model.is_deleted:
                session.pop("account_id", None)
            else:
                g.user = model
                g.actor = UserFactory.from_model(model)

    def consume_intro() -> bool:
        """True exactly once per login: pops the flag set by the /login route."""
        return bool(session.pop("play_wireframe_intro", False))

    @app.context_processor
    def inject_globals():
        svc = app.extensions["services"]
        user = g.get("user")
        unread = svc.notifications.unread_count(user.account_id) if user else 0
        return dict(consume_intro=consume_intro, dept=svc.settings.get(), unread_count=unread, csrf_token=_csrf_token, Role=Role,
                    DAYS=DAYS, RequestStatus=RequestStatus, current_user=user, actor=g.get("actor"))

    @app.template_filter("dt")
    def fmt_dt(value):
        return value.strftime("%Y-%m-%d %H:%M") if value else ""

    @app.errorhandler(DomainError)
    def handle_domain_error(exc):
        flash(str(exc), "error")
        return redirect(request.referrer or url_for("auth.index"))

    @app.errorhandler(403)
    def forbidden(_):
        return render_template("error.html", code=403, message="ليست لديك صلاحية للوصول إلى هذه الصفحة"), 403

    @app.errorhandler(404)
    def not_found(_):
        return render_template("error.html", code=404, message="الصفحة غير موجودة"), 404
