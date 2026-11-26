"""Content services: announcements, schedules, complaints."""
import re

from sqlalchemy import or_, select

from core.exceptions import PermissionDenied, ValidationError
from core.managers import AuditLogger
from core.roles import Role
from core.users import BaseUser
from database.models import AnnouncementModel, ComplaintModel, ScheduleModel

DAYS = ["السبت", "الأحد", "الاثنين", "الثلاثاء", "الأربعاء", "الخميس"]
STAGES = (1, 2, 3, 4)
_TIME_RE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


def _parse_stage(value, allow_none=False):
    if allow_none and value in (None, "", "all"):
        return None
    try:
        stage = int(value)
    except (TypeError, ValueError):
        raise ValidationError("المرحلة غير صالحة")
    if stage not in STAGES:
        raise ValidationError("المرحلة يجب أن تكون بين 1 و 4")
    return stage


class AnnouncementService:
    def __init__(self, session, audit: AuditLogger, notifier):
        self._s, self._audit, self._n = session, audit, notifier

    def publish(self, actor: BaseUser, title: str, body: str, stage=None) -> AnnouncementModel:
        if not actor.has_permission("publish_announcement"):
            raise PermissionDenied("ليست لديك صلاحية نشر الإعلانات")
        title, body = (title or "").strip(), (body or "").strip()
        if not title or not body:
            raise ValidationError("العنوان والنص مطلوبان")
        item = AnnouncementModel(author_id=actor.account_id, author_name=actor.full_name,
                                 title=title, body=body, stage=_parse_stage(stage, allow_none=True))
        self._s.add(item)
        self._s.flush()
        scope = "عام للقسم" if item.stage is None else f"المرحلة {item.stage}"
        self._audit.log(AuditLogger.ANNOUNCEMENT, actor.account_id, None, f"نشر إعلان «{title}» ({scope})")
        self._n.notify_announcement(item, exclude_id=actor.account_id)
        self._s.commit()
        return item

    def delete(self, actor: BaseUser, announcement_id: int) -> None:
        item = self._s.get(AnnouncementModel, int(announcement_id))
        if item is None:
            raise ValidationError("الإعلان غير موجود")
        if item.author_id != actor.account_id and actor.role < Role.DEPT_HEAD:
            raise PermissionDenied("يمكنك حذف إعلاناتك فقط")
        self._audit.log(AuditLogger.ANNOUNCEMENT, actor.account_id, None, f"حذف إعلان «{item.title}»")
        self._s.delete(item)
        self._s.commit()

    def visible_for(self, stage: int | None, limit: int = 20) -> list[AnnouncementModel]:
        stmt = select(AnnouncementModel).order_by(AnnouncementModel.created_at.desc()).limit(limit)
        if stage is not None:
            stmt = stmt.where(or_(AnnouncementModel.stage.is_(None), AnnouncementModel.stage == stage))
        return list(self._s.scalars(stmt))


class ScheduleService:
    def __init__(self, session, audit: AuditLogger):
        self._s, self._audit = session, audit

    def _clean(self, stage, day, start, end, subject, instructor, room) -> dict:
        stage = _parse_stage(stage)
        try:
            day = int(day)
        except (TypeError, ValueError):
            raise ValidationError("اليوم غير صالح")
        if not 0 <= day < len(DAYS):
            raise ValidationError("اليوم غير صالح")
        if not (_TIME_RE.match(start or "") and _TIME_RE.match(end or "")):
            raise ValidationError("صيغة الوقت غير صالحة")
        if start >= end:
            raise ValidationError("وقت النهاية يجب أن يكون بعد وقت البداية")
        subject = (subject or "").strip()
        if not subject:
            raise ValidationError("اسم المادة مطلوب")
        return dict(stage=stage, day=day, start_time=start, end_time=end, subject=subject,
                    instructor=(instructor or "").strip() or None, room=(room or "").strip() or None)

    def _guard(self, actor: BaseUser):
        if not actor.has_permission("manage_schedule"):
            raise PermissionDenied("ليست لديك صلاحية إدارة الجداول")

    def add(self, actor, stage, day, start, end, subject, instructor="", room="") -> ScheduleModel:
        self._guard(actor)
        item = ScheduleModel(**self._clean(stage, day, start, end, subject, instructor, room))
        self._s.add(item)
        self._audit.log(AuditLogger.SCHEDULE_UPDATE, actor.account_id, None,
                        f"إضافة «{item.subject}» للمرحلة {item.stage} ({DAYS[item.day]} {start}-{end})")
        self._s.commit()
        return item

    def update(self, actor, schedule_id, stage, day, start, end, subject, instructor="", room="") -> ScheduleModel:
        self._guard(actor)
        item = self._s.get(ScheduleModel, int(schedule_id))
        if item is None:
            raise ValidationError("الحصة غير موجودة")
        for key, val in self._clean(stage, day, start, end, subject, instructor, room).items():
            setattr(item, key, val)
        self._audit.log(AuditLogger.SCHEDULE_UPDATE, actor.account_id, None,
                        f"تعديل «{item.subject}» للمرحلة {item.stage}")
        self._s.commit()
        return item

    def delete(self, actor, schedule_id) -> None:
        self._guard(actor)
        item = self._s.get(ScheduleModel, int(schedule_id))
        if item is None:
            raise ValidationError("الحصة غير موجودة")
        self._audit.log(AuditLogger.SCHEDULE_UPDATE, actor.account_id, None,
                        f"حذف «{item.subject}» من المرحلة {item.stage}")
        self._s.delete(item)
        self._s.commit()

    def for_stage(self, stage: int) -> dict[int, list[ScheduleModel]]:
        stmt = (select(ScheduleModel).where(ScheduleModel.stage == stage)
                .order_by(ScheduleModel.day, ScheduleModel.start_time))
        grouped: dict[int, list[ScheduleModel]] = {i: [] for i in range(len(DAYS))}
        for item in self._s.scalars(stmt):
            grouped[item.day].append(item)
        return grouped


class ComplaintService:
    def __init__(self, session, audit: AuditLogger):
        self._s, self._audit = session, audit

    def submit(self, content: str) -> ComplaintModel:
        """Anonymous: the author is intentionally never recorded."""
        content = (content or "").strip()
        if len(content) < 10:
            raise ValidationError("يرجى كتابة نص لا يقل عن 10 أحرف")
        item = ComplaintModel(content=content[:3000])
        self._s.add(item)
        self._s.commit()
        return item

    def list_all(self, actor: BaseUser) -> list[ComplaintModel]:
        if not actor.has_permission("view_complaints"):
            raise PermissionDenied("ليست لديك صلاحية عرض الشكاوى")
        return list(self._s.scalars(select(ComplaintModel).order_by(ComplaintModel.created_at.desc())))
