"""Account lifecycle management and audit logging."""
from datetime import datetime

from sqlalchemy import delete, select
from werkzeug.security import generate_password_hash

from core.exceptions import AccountError, PermissionDenied, ValidationError
from core.roles import Role
from core.users import BaseUser, UserFactory
from database.models import AppointmentModel, AuditLogModel, NotificationModel, UserModel


class AuditLogger:
    """Records every sensitive action. Callers commit the surrounding unit of work."""

    ROLE_CHANGE = "ROLE_CHANGE"
    SOFT_DELETE = "SOFT_DELETE"
    RESTORE = "RESTORE"
    HARD_DELETE = "HARD_DELETE"
    CREATE_ACCOUNT = "CREATE_ACCOUNT"
    SCHEDULE_UPDATE = "SCHEDULE_UPDATE"
    REQUEST_APPROVAL = "REQUEST_APPROVAL"
    REQUEST_REVIEW = "REQUEST_REVIEW"
    ANNOUNCEMENT = "ANNOUNCEMENT"
    PASSWORD_CHANGE = "PASSWORD_CHANGE"
    APPOINTMENT = "APPOINTMENT"
    SETTINGS_UPDATE = "SETTINGS_UPDATE"

    def __init__(self, session):
        self._session = session

    def log(self, action: str, actor_id: int | None, target_id: int | None, details: str = "") -> AuditLogModel:
        entry = AuditLogModel(timestamp=datetime.now(), action=action,
                              actor_id=actor_id, target_id=target_id, details=details)
        self._session.add(entry)
        return entry

    def recent(self, limit: int = 100) -> list[AuditLogModel]:
        stmt = select(AuditLogModel).order_by(AuditLogModel.id.desc()).limit(limit)
        return list(self._session.scalars(stmt))


class AccountManager:
    ROOT_ID = 1000
    MIN_PASSWORD_LEN = 6
    STAGES = (1, 2, 3, 4)

    def __init__(self, session, audit: AuditLogger, notifier):
        self._s = session
        self._audit = audit
        self._notifier = notifier

    # ----------------------------------------------------------------- helpers
    @staticmethod
    def build_display_code(role: Role, account_id: int) -> str:
        return f"{Role(role).prefix}-{account_id}"

    def display_code(self, account_id: int) -> str:
        return self._get(account_id).display_code

    def _get(self, account_id: int) -> UserModel:
        user = self._s.get(UserModel, int(account_id))
        if user is None:
            raise AccountError("الحساب غير موجود")
        return user

    def get_user_object(self, account_id: int) -> BaseUser:
        return UserFactory.from_model(self._get(account_id))

    def _validate_password(self, password: str) -> None:
        if not password or len(password) < self.MIN_PASSWORD_LEN:
            raise ValidationError(f"كلمة المرور يجب ألا تقل عن {self.MIN_PASSWORD_LEN} أحرف")

    def _normalize_stage(self, role: Role, stage) -> int | None:
        if role >= Role.RAPPORTEUR:
            return None
        try:
            stage = int(stage)
        except (TypeError, ValueError):
            stage = 1
        if stage not in self.STAGES:
            raise ValidationError("المرحلة يجب أن تكون بين 1 و 4")
        return stage

    def _guard_manage(self, actor: BaseUser, target: UserModel) -> None:
        """Security rules shared by role change / soft delete / restore / hard delete."""
        if not actor.has_permission("manage_accounts"):
            raise PermissionDenied("ليست لديك صلاحية إدارة الحسابات")
        if target.account_id == self.ROOT_ID:
            raise PermissionDenied("الحساب الجذر (1000) محمي ولا يمكن تعديله أو حذفه")
        if actor.account_id == target.account_id:
            raise PermissionDenied("لا يمكنك تعديل حسابك الشخصي")
        if actor.role <= target.role_enum:
            raise PermissionDenied("يمكنك فقط إدارة حسابات ذات مستوى أدنى من مستواك")

    # ------------------------------------------------------------------ create
    def bootstrap_root(self, full_name: str, password: str) -> UserModel:
        """Creates the locked Root Host (ID 1000). Only possible on an empty table."""
        if self._s.scalar(select(UserModel.account_id).limit(1)) is not None:
            raise AccountError("قاعدة البيانات ليست فارغة")
        self._validate_password(password)
        root = UserModel(account_id=self.ROOT_ID, full_name=full_name,
                         password_hash=generate_password_hash(password), role=int(Role.HOST))
        self._s.add(root)
        self._audit.log(AuditLogger.CREATE_ACCOUNT, None, root.account_id, "إنشاء الحساب الجذر")
        self._s.commit()
        return root

    def create_account(self, actor: BaseUser, full_name: str, password: str,
                       role: Role, stage=None) -> UserModel:
        if not actor.has_permission("manage_accounts"):
            raise PermissionDenied("ليست لديك صلاحية إنشاء الحسابات")
        role = Role.from_value(role)
        if role >= actor.role:
            raise PermissionDenied("لا يمكنك إنشاء حساب بمستوى مساوٍ لمستواك أو أعلى")
        full_name = (full_name or "").strip()
        if not full_name:
            raise ValidationError("الاسم مطلوب")
        self._validate_password(password)
        user = UserModel(full_name=full_name, password_hash=generate_password_hash(password),
                         role=int(role), stage=self._normalize_stage(role, stage))
        self._s.add(user)
        self._s.flush()  # assigns the auto-generated account_id
        self._audit.log(AuditLogger.CREATE_ACCOUNT, actor.account_id, user.account_id,
                        f"{full_name} - {user.display_code}")
        self._s.commit()
        return user

    # ------------------------------------------------------------- role change
    def promote_or_demote_id(self, actor: BaseUser, target_id: int, new_role, stage=None) -> UserModel:
        target = self._get(target_id)
        self._guard_manage(actor, target)
        new_role = Role.from_value(new_role)
        if new_role >= actor.role:
            raise PermissionDenied("لا يمكنك منح دور مساوٍ لدورك أو أعلى")
        if target.is_deleted:
            raise AccountError("الحساب معطّل، استعده أولاً")
        if new_role == target.role_enum:
            raise AccountError("الحساب يملك هذا الدور بالفعل")
        old_code = target.display_code
        old_role = target.role_enum
        target.role = int(new_role)
        target.stage = self._normalize_stage(new_role, stage if stage else target.stage)
        self._audit.log(AuditLogger.ROLE_CHANGE, actor.account_id, target.account_id,
                        f"{old_role.label_ar} ({old_code}) ← {new_role.label_ar} ({target.display_code})")
        direction = "ترقية" if new_role > old_role else "تخفيض"
        self._notifier.push(target.account_id, f"تم تغيير دور حسابك ({direction})",
                            f"دورك الآن: {new_role.label_ar} - رمز الحساب {target.display_code}",
                            "account", "/profile")
        self._s.commit()
        return target

    # ----------------------------------------------------------- delete/restore
    def soft_delete_id(self, actor: BaseUser, target_id: int) -> UserModel:
        target = self._get(target_id)
        self._guard_manage(actor, target)
        if target.is_deleted:
            raise AccountError("الحساب معطّل بالفعل")
        target.is_deleted = True
        target.deleted_at = datetime.now()
        self._audit.log(AuditLogger.SOFT_DELETE, actor.account_id, target.account_id,
                        f"تعطيل الحساب {target.display_code}")
        self._s.commit()
        return target

    def restore_id(self, actor: BaseUser, target_id: int) -> UserModel:
        target = self._get(target_id)
        self._guard_manage(actor, target)
        if not target.is_deleted:
            raise AccountError("الحساب غير معطّل")
        target.is_deleted = False
        target.deleted_at = None
        self._audit.log(AuditLogger.RESTORE, actor.account_id, target.account_id,
                        f"استعادة الحساب {target.display_code}")
        self._notifier.push(target.account_id, "تمت استعادة حسابك",
                            f"تم تفعيل حسابك {target.display_code} من جديد", "account", "/profile")
        self._s.commit()
        return target

    def hard_delete_id(self, actor: BaseUser, target_id: int) -> None:
        target = self._get(target_id)
        self._guard_manage(actor, target)
        if actor.role != Role.HOST:
            raise PermissionDenied("الحذف النهائي متاح لمدير النظام فقط")
        details = f"حذف نهائي للحساب {target.display_code} ({target.full_name})"
        tid = target.account_id
        self._s.execute(delete(NotificationModel).where(NotificationModel.user_id == tid))
        self._s.execute(delete(AppointmentModel).where(AppointmentModel.student_id == tid))
        self._s.delete(target)  # cascades to the user's requests
        self._audit.log(AuditLogger.HARD_DELETE, actor.account_id, tid, details)
        self._s.commit()

    # --------------------------------------------------------------- queries
    def search(self, query: str | None = None) -> list[UserModel]:
        stmt = select(UserModel).order_by(UserModel.account_id)
        query = (query or "").strip()
        if query:
            digits = query.upper().split("-")[-1]
            if digits.isdigit():
                stmt = stmt.where(UserModel.account_id == int(digits))
            else:
                stmt = stmt.where(UserModel.full_name.contains(query))
        return list(self._s.scalars(stmt))

    # -------------------------------------------------- self-service (profile)
    def change_password(self, user: BaseUser, old: str, new: str) -> None:
        if not user.verify_password(old):
            raise ValidationError("كلمة المرور الحالية غير صحيحة")
        self._validate_password(new)
        self._get(user.account_id).password_hash = generate_password_hash(new)
        self._audit.log(AuditLogger.PASSWORD_CHANGE, user.account_id, user.account_id, "تغيير كلمة المرور")
        self._s.commit()
