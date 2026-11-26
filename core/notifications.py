"""In-app notification system."""
from sqlalchemy import func, select, update

from core.exceptions import AccountError
from core.roles import Role
from database.models import NotificationModel, UserModel


class NotificationService:
    """Creates and reads notifications. Writers only ``add`` to the session;
    the calling service commits so everything lands in one transaction."""

    ACCOUNT = "account"
    REQUEST = "request"
    ANNOUNCEMENT = "announcement"
    APPOINTMENT = "appointment"
    ICONS = {ACCOUNT: "👤", REQUEST: "📄", ANNOUNCEMENT: "📢", APPOINTMENT: "📅"}

    def __init__(self, session):
        self._s = session

    # ---------------------------------------------------------------- push
    def push(self, user_id: int, title: str, message: str = "", category: str = "info",
             link_url: str | None = None) -> NotificationModel:
        item = NotificationModel(user_id=user_id, title=title, message=message,
                                 category=category, link_url=link_url)
        self._s.add(item)
        return item

    def push_many(self, user_ids, title, message="", category="info", link_url=None) -> int:
        count = 0
        for uid in set(user_ids):
            self.push(uid, title, message, category, link_url)
            count += 1
        return count

    def notify_role(self, role: Role, title, message="", category="info", link_url=None) -> int:
        ids = self._s.scalars(select(UserModel.account_id).where(
            UserModel.role == int(role), UserModel.is_deleted.is_(False)))
        return self.push_many(list(ids), title, message, category, link_url)

    def notify_announcement(self, announcement, exclude_id: int | None = None) -> int:
        """Whole department => every active user; stage-specific => students of that stage."""
        stmt = select(UserModel.account_id).where(UserModel.is_deleted.is_(False))
        if announcement.stage is not None:
            stmt = stmt.where(UserModel.role <= int(Role.STAGE_REP), UserModel.stage == announcement.stage)
        ids = [i for i in self._s.scalars(stmt) if i != exclude_id]
        scope = "للقسم" if announcement.stage is None else f"للمرحلة {announcement.stage}"
        return self.push_many(ids, f"إعلان جديد {scope}", announcement.title,
                              self.ANNOUNCEMENT, "/portal#announcements")

    # ---------------------------------------------------------------- read
    def unread_count(self, user_id: int) -> int:
        return self._s.scalar(select(func.count()).select_from(NotificationModel).where(
            NotificationModel.user_id == user_id, NotificationModel.is_read.is_(False))) or 0

    def list_for(self, user_id: int, limit: int = 100) -> list[NotificationModel]:
        stmt = (select(NotificationModel).where(NotificationModel.user_id == user_id)
                .order_by(NotificationModel.id.desc()).limit(limit))
        return list(self._s.scalars(stmt))

    def mark_read(self, user_id: int, notification_id: int) -> NotificationModel:
        item = self._s.get(NotificationModel, int(notification_id))
        if item is None or item.user_id != user_id:
            raise AccountError("الإشعار غير موجود")
        item.is_read = True
        self._s.commit()
        return item

    def mark_all_read(self, user_id: int) -> int:
        result = self._s.execute(update(NotificationModel).where(
            NotificationModel.user_id == user_id, NotificationModel.is_read.is_(False))
            .values(is_read=True))
        self._s.commit()
        return result.rowcount
