"""Office-hours appointment queue."""
from datetime import datetime

from sqlalchemy import func, select

from core.exceptions import PermissionDenied, ValidationError
from core.managers import AuditLogger
from core.notifications import NotificationService
from core.roles import Role
from core.users import BaseUser
from database.models import AppointmentModel, AppointmentStatus as S

BOOKABLE_ROLES = (Role.DEPT_HEAD, Role.RAPPORTEUR)
ACTIVE = (S.PENDING, S.CONFIRMED)


class AppointmentManager:
    def __init__(self, session, audit: AuditLogger, notifier: NotificationService):
        self._s, self._audit, self._n = session, audit, notifier

    # ---------------------------------------------------------------- helpers
    def _get(self, appointment_id) -> AppointmentModel:
        item = self._s.get(AppointmentModel, int(appointment_id))
        if item is None:
            raise ValidationError("الموعد غير موجود")
        return item

    @staticmethod
    def _staff_link(role_value: int) -> str:
        return "/head/#appointments" if role_value == Role.DEPT_HEAD else "/rapporteur/#appointments"

    def _guard_staff(self, actor: BaseUser, item: AppointmentModel) -> None:
        if not actor.has_permission("manage_appointments"):
            raise PermissionDenied("ليست لديك صلاحية إدارة المواعيد")
        if actor.role != Role.HOST and actor.role != item.target_role:
            raise PermissionDenied("هذا الموعد موجّه لمسؤول آخر")

    # ------------------------------------------------------------------ book
    def book(self, actor: BaseUser, target_role, scheduled_at: str, reason: str) -> AppointmentModel:
        if not actor.has_permission("book_appointment"):
            raise PermissionDenied("ليست لديك صلاحية حجز المواعيد")
        try:
            role = Role(int(target_role))
        except (TypeError, ValueError):
            raise ValidationError("الجهة المطلوبة غير صالحة")
        if role not in BOOKABLE_ROLES:
            raise ValidationError("الجهة المطلوبة غير صالحة")
        try:
            when = datetime.strptime((scheduled_at or "").strip(), "%Y-%m-%dT%H:%M")
        except ValueError:
            raise ValidationError("صيغة التاريخ والوقت غير صالحة")
        if when <= datetime.now():
            raise ValidationError("يجب أن يكون الموعد في المستقبل")
        reason = (reason or "").strip()
        if len(reason) < 5:
            raise ValidationError("يرجى كتابة سبب المقابلة")
        item = AppointmentModel(student_id=actor.account_id, target_role=int(role),
                                scheduled_at=when, reason=reason[:500])
        self._s.add(item)
        self._s.flush()
        self._n.notify_role(role, "طلب موعد جديد",
                            f"{actor.full_name} ({actor.display_code}) يطلب موعداً في {when:%Y-%m-%d %H:%M}",
                            NotificationService.APPOINTMENT, self._staff_link(int(role)))
        self._s.commit()
        return item

    # ------------------------------------------------------------ staff actions
    def _transition(self, actor, appointment_id, allowed_from, new_status, note, require_note,
                    title, audit_text) -> AppointmentModel:
        item = self._get(appointment_id)
        self._guard_staff(actor, item)
        if item.status not in allowed_from:
            raise ValidationError("لا يمكن تنفيذ هذا الإجراء على حالة الموعد الحالية")
        note = (note or "").strip()
        if require_note and not note:
            raise ValidationError("ملاحظة الإلغاء مطلوبة")
        item.status = new_status
        item.staff_note = note or item.staff_note
        self._n.push(item.student_id, title,
                     f"{item.target_label} - {item.scheduled_at:%Y-%m-%d %H:%M}" + (f" | {note}" if note else ""),
                     NotificationService.APPOINTMENT, "/portal#appointments")
        self._audit.log(AuditLogger.APPOINTMENT, actor.account_id, item.student_id,
                        f"{audit_text} #{item.id}")
        self._s.commit()
        return item

    def confirm(self, actor, appointment_id, note="") -> AppointmentModel:
        return self._transition(actor, appointment_id, (S.PENDING,), S.CONFIRMED, note, False,
                                "تم تأكيد موعدك", "تأكيد الموعد")

    def complete(self, actor, appointment_id, note="") -> AppointmentModel:
        return self._transition(actor, appointment_id, (S.CONFIRMED,), S.COMPLETED, note, False,
                                "تمت المقابلة", "إتمام المقابلة")

    def cancel(self, actor, appointment_id, note="") -> AppointmentModel:
        return self._transition(actor, appointment_id, ACTIVE, S.CANCELLED, note, True,
                                "تم إلغاء موعدك", "إلغاء الموعد")

    def cancel_own(self, actor: BaseUser, appointment_id) -> AppointmentModel:
        item = self._get(appointment_id)
        if item.student_id != actor.account_id:
            raise PermissionDenied("لا يمكنك إلغاء موعد غيرك")
        if item.status not in ACTIVE:
            raise ValidationError("لا يمكن إلغاء هذا الموعد")
        item.status = S.CANCELLED
        item.staff_note = "ألغاه الطالب"
        self._n.notify_role(Role(item.target_role), "ألغى طالب موعده",
                            f"{actor.full_name} ({actor.display_code}) - {item.scheduled_at:%Y-%m-%d %H:%M}",
                            NotificationService.APPOINTMENT, self._staff_link(item.target_role))
        self._s.commit()
        return item

    # ---------------------------------------------------------------- queries
    def for_student(self, student_id: int) -> list[AppointmentModel]:
        return list(self._s.scalars(select(AppointmentModel).where(AppointmentModel.student_id == student_id)
                                    .order_by(AppointmentModel.scheduled_at.desc())))

    def queue_for(self, actor: BaseUser, limit: int = 50) -> list[AppointmentModel]:
        """Active appointments addressed to the actor's role, soonest first."""
        stmt = select(AppointmentModel).where(AppointmentModel.status.in_(ACTIVE))
        if actor.role != Role.HOST:
            stmt = stmt.where(AppointmentModel.target_role == int(actor.role))
        return list(self._s.scalars(stmt.order_by(AppointmentModel.scheduled_at).limit(limit)))

    def upcoming_count(self, role: Role | None = None) -> int:
        stmt = select(func.count()).select_from(AppointmentModel).where(
            AppointmentModel.status.in_(ACTIVE), AppointmentModel.scheduled_at >= datetime.now())
        if role is not None:
            stmt = stmt.where(AppointmentModel.target_role == int(role))
        return self._s.scalar(stmt) or 0
