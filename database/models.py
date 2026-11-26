"""SQLAlchemy models."""
from datetime import datetime

from flask_sqlalchemy import SQLAlchemy

from core.roles import Role

db = SQLAlchemy()


class RequestStatus:
    PENDING_RAPPORTEUR = "pending_rapporteur"
    PENDING_HEAD = "pending_head"
    APPROVED = "approved"
    REJECTED = "rejected"

    LABELS = {
        PENDING_RAPPORTEUR: "بانتظار مقرر القسم",
        PENDING_HEAD: "بانتظار رئيس القسم",
        APPROVED: "مقبول",
        REJECTED: "مرفوض",
    }


class UserModel(db.Model):
    __tablename__ = "users"
    # AUTOINCREMENT => IDs are never re-used, even after a hard delete.
    __table_args__ = {"sqlite_autoincrement": True}

    account_id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.Integer, nullable=False, default=int(Role.STUDENT))
    stage = db.Column(db.Integer, nullable=True)
    is_deleted = db.Column(db.Boolean, nullable=False, default=False)
    deleted_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    requests = db.relationship("OfficialRequestModel", back_populates="student",
                               cascade="all, delete-orphan")

    @property
    def role_enum(self) -> Role:
        return Role(self.role)

    @property
    def display_code(self) -> str:
        """Prefix follows the current role; the integer ID never changes."""
        return f"{self.role_enum.prefix}-{self.account_id}"


class OfficialRequestModel(db.Model):
    __tablename__ = "official_requests"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("users.account_id"), nullable=False)
    req_type = db.Column(db.String(60), nullable=False)
    details = db.Column(db.Text, nullable=False, default="")
    status = db.Column(db.String(30), nullable=False, default=RequestStatus.PENDING_RAPPORTEUR)
    rejected_by = db.Column(db.String(20), nullable=True)  # rapporteur | head
    verification_code = db.Column(db.String(32), unique=True, nullable=True, index=True)
    approved_at = db.Column(db.DateTime, nullable=True)
    approved_by_name = db.Column(db.String(120), nullable=True)
    rapporteur_note = db.Column(db.Text, nullable=True)
    head_note = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)
    updated_at = db.Column(db.DateTime, nullable=False, default=datetime.now, onupdate=datetime.now)

    student = db.relationship("UserModel", back_populates="requests")

    @property
    def reference_no(self) -> str:
        year = (self.approved_at or self.created_at).year
        return f"DOC-{year}-{self.id:05d}"

    @property
    def status_label(self) -> str:
        return RequestStatus.LABELS.get(self.status, self.status)

    @property
    def step_states(self) -> list[str]:
        """State of the 4 tracker steps: done / active / pending / failed."""
        if self.status == RequestStatus.PENDING_RAPPORTEUR:
            return ["done", "active", "pending", "pending"]
        if self.status == RequestStatus.PENDING_HEAD:
            return ["done", "done", "active", "pending"]
        if self.status == RequestStatus.APPROVED:
            return ["done", "done", "done", "done"]
        if self.rejected_by == "rapporteur":
            return ["done", "failed", "pending", "pending"]
        return ["done", "done", "failed", "pending"]


class AnnouncementModel(db.Model):
    __tablename__ = "announcements"

    id = db.Column(db.Integer, primary_key=True)
    author_id = db.Column(db.Integer, nullable=False)
    author_name = db.Column(db.String(120), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    body = db.Column(db.Text, nullable=False)
    stage = db.Column(db.Integer, nullable=True)  # None => whole department
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)


class ScheduleModel(db.Model):
    __tablename__ = "schedules"

    id = db.Column(db.Integer, primary_key=True)
    stage = db.Column(db.Integer, nullable=False)
    day = db.Column(db.Integer, nullable=False)  # index into DAYS
    start_time = db.Column(db.String(5), nullable=False)
    end_time = db.Column(db.String(5), nullable=False)
    subject = db.Column(db.String(150), nullable=False)
    instructor = db.Column(db.String(120), nullable=True)
    room = db.Column(db.String(60), nullable=True)


class ComplaintModel(db.Model):
    """Deliberately has NO reference to the author (anonymous)."""
    __tablename__ = "complaints"

    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)


class AuditLogModel(db.Model):
    __tablename__ = "audit_logs"

    id = db.Column(db.Integer, primary_key=True)
    timestamp = db.Column(db.DateTime, nullable=False, default=datetime.now, index=True)
    action = db.Column(db.String(40), nullable=False)
    actor_id = db.Column(db.Integer, nullable=True)
    target_id = db.Column(db.Integer, nullable=True)
    details = db.Column(db.Text, nullable=False, default="")


class NotificationModel(db.Model):
    __tablename__ = "notifications"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.account_id"), nullable=False, index=True)
    title = db.Column(db.String(200), nullable=False)
    message = db.Column(db.Text, nullable=False, default="")
    category = db.Column(db.String(30), nullable=False, default="info")
    link_url = db.Column(db.String(300), nullable=True)
    is_read = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now, index=True)


class AppointmentStatus:
    PENDING = "pending"
    CONFIRMED = "confirmed"
    COMPLETED = "completed"
    CANCELLED = "cancelled"

    LABELS = {PENDING: "بانتظار التأكيد", CONFIRMED: "مؤكد",
              COMPLETED: "تمت المقابلة", CANCELLED: "ملغى"}
    COLORS = {PENDING: "amber", CONFIRMED: "sky", COMPLETED: "emerald", CANCELLED: "rose"}


class AppointmentModel(db.Model):
    __tablename__ = "appointments"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("users.account_id"), nullable=False, index=True)
    target_role = db.Column(db.Integer, nullable=False)  # Role.RAPPORTEUR or Role.DEPT_HEAD
    scheduled_at = db.Column(db.DateTime, nullable=False)
    reason = db.Column(db.String(500), nullable=False)
    status = db.Column(db.String(20), nullable=False, default=AppointmentStatus.PENDING)
    staff_note = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    student = db.relationship("UserModel")

    @property
    def target_label(self) -> str:
        return Role(self.target_role).label_ar

    @property
    def status_label(self) -> str:
        return AppointmentStatus.LABELS[self.status]

    @property
    def status_color(self) -> str:
        return AppointmentStatus.COLORS[self.status]


class DepartmentSettingsModel(db.Model):
    """Single-row table holding the department identity."""
    __tablename__ = "department_settings"

    id = db.Column(db.Integer, primary_key=True)
    university_name = db.Column(db.String(150), nullable=False, default="الجامعة التقنية")
    college_name = db.Column(db.String(150), nullable=False, default="كلية العلوم")
    department_name = db.Column(db.String(150), nullable=False, default="قسم علوم الحاسوب")