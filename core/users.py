"""Pure OOP user domain model.

Pillars demonstrated:
* Abstraction     - ``BaseUser`` is an ABC with an abstract ``get_permissions``.
* Encapsulation   - private ``__password_hash``, protected ``_is_active``.
* Inheritance     - every concrete user type extends ``BaseUser``.
* Polymorphism    - each subclass answers ``get_permissions`` differently.
"""
from abc import ABC, abstractmethod

from werkzeug.security import check_password_hash

from .roles import Role

# Permission vocabulary -------------------------------------------------------
STUDENT_PERMS = [
    "view_schedule", "view_announcements", "submit_request",
    "submit_complaint", "book_appointment",
]
RAPPORTEUR_PERMS = [
    "view_schedule", "view_announcements", "review_requests",
    "manage_schedule", "publish_announcement", "manage_appointments",
]
HEAD_PERMS = [
    "view_schedule", "view_announcements", "approve_requests",
    "review_requests", "view_complaints", "publish_announcement",
    "manage_schedule", "manage_appointments",
]


class BaseUser(ABC):
    ROLE: Role  # set by every concrete subclass

    def __init__(self, account_id: int, full_name: str, password_hash: str,
                 stage: int | None = None, is_active: bool = True):
        self.account_id = account_id
        self.full_name = full_name
        self.stage = stage
        self._is_active = is_active           # protected
        self.__password_hash = password_hash  # private (encapsulated)

    # -- identity -------------------------------------------------------------
    @property
    def role(self) -> Role:
        return self.ROLE

    @property
    def class_label(self) -> str:
        """e.g. ``HostAdmin(BaseUser)`` - shown in the post-login intro."""
        return f"{type(self).__name__}(BaseUser)"

    @property
    def display_code(self) -> str:
        return f"{self.ROLE.prefix}-{self.account_id}"

    @property
    def is_active(self) -> bool:
        return self._is_active

    # -- security -------------------------------------------------------------
    def verify_password(self, raw_password: str) -> bool:
        return bool(raw_password) and check_password_hash(self.__password_hash, raw_password)

    # -- permissions ----------------------------------------------------------
    @abstractmethod
    def get_permissions(self) -> list[str]:
        """Return the permission keys granted to this user type."""

    def has_permission(self, permission: str) -> bool:
        return permission in self.get_permissions()

    def __repr__(self) -> str:
        return f"<{type(self).__name__} {self.display_code} {self.full_name!r}>"


class Student(BaseUser):
    ROLE = Role.STUDENT

    def get_permissions(self) -> list[str]:
        return list(STUDENT_PERMS)


class StageRep(BaseUser):
    ROLE = Role.STAGE_REP

    def get_permissions(self) -> list[str]:
        return STUDENT_PERMS + ["represent_stage"]


class Rapporteur(BaseUser):
    ROLE = Role.RAPPORTEUR

    def get_permissions(self) -> list[str]:
        return list(RAPPORTEUR_PERMS)


class DepartmentHead(BaseUser):
    ROLE = Role.DEPT_HEAD

    def get_permissions(self) -> list[str]:
        return list(HEAD_PERMS)


class HostAdmin(BaseUser):
    ROLE = Role.HOST

    def get_permissions(self) -> list[str]:
        return sorted(set(HEAD_PERMS) | {"manage_accounts", "hard_delete", "view_audit_logs", "manage_settings"})


class UserFactory:
    """Builds the right ``BaseUser`` subclass from a persisted ``UserModel``."""

    _registry: dict[Role, type[BaseUser]] = {
        Role.STUDENT: Student,
        Role.STAGE_REP: StageRep,
        Role.RAPPORTEUR: Rapporteur,
        Role.DEPT_HEAD: DepartmentHead,
        Role.HOST: HostAdmin,
    }

    @classmethod
    def from_model(cls, model) -> BaseUser:
        klass = cls._registry[Role(model.role)]
        return klass(
            account_id=model.account_id,
            full_name=model.full_name,
            password_hash=model.password_hash,
            stage=model.stage,
            is_active=not model.is_deleted,
        )
