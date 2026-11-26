"""Department identity settings and dashboard statistics."""
from sqlalchemy import func, select

from core.exceptions import PermissionDenied, ValidationError
from core.managers import AuditLogger
from core.roles import Role
from core.users import BaseUser
from database.models import DepartmentSettingsModel, OfficialRequestModel, RequestStatus, UserModel


class DepartmentSettingsService:
    def __init__(self, session, audit: AuditLogger):
        self._s, self._audit = session, audit

    def get(self) -> DepartmentSettingsModel:
        row = self._s.get(DepartmentSettingsModel, 1)
        if row is None:
            row = DepartmentSettingsModel(id=1)
            self._s.add(row)
            self._s.commit()
        return row

    def update(self, actor: BaseUser, university: str, college: str, department: str):
        if not actor.has_permission("manage_settings"):
            raise PermissionDenied("تعديل هوية القسم متاح لمدير النظام فقط")
        values = [(v or "").strip() for v in (university, college, department)]
        if not all(values):
            raise ValidationError("جميع الأسماء مطلوبة")
        if any(len(v) > 150 for v in values):
            raise ValidationError("الاسم طويل جداً")
        row = self.get()
        row.university_name, row.college_name, row.department_name = values
        self._audit.log(AuditLogger.SETTINGS_UPDATE, actor.account_id, None,
                        " / ".join(values))
        self._s.commit()
        return row


class StatisticsService:
    def __init__(self, session, appointments):
        self._s, self._appointments = session, appointments

    def overview(self, role: Role | None = None) -> dict:
        per_stage = {}
        for stage in (1, 2, 3, 4):
            per_stage[stage] = self._s.scalar(select(func.count()).select_from(UserModel).where(
                UserModel.role <= int(Role.STAGE_REP), UserModel.stage == stage,
                UserModel.is_deleted.is_(False))) or 0

        def count_status(*statuses):
            return self._s.scalar(select(func.count()).select_from(OfficialRequestModel)
                                  .where(OfficialRequestModel.status.in_(statuses))) or 0

        return {
            "students_per_stage": per_stage,
            "pending": count_status(RequestStatus.PENDING_RAPPORTEUR, RequestStatus.PENDING_HEAD),
            "approved": count_status(RequestStatus.APPROVED),
            "rejected": count_status(RequestStatus.REJECTED),
            "upcoming_appointments": self._appointments.upcoming_count(
                None if role is None or role == Role.HOST else role),
        }
