"""Role hierarchy for the Department Management System."""
from enum import IntEnum

from .exceptions import ValidationError


class Role(IntEnum):
    """Hierarchy levels: a higher value means higher authority."""

    STUDENT = 1
    STAGE_REP = 2
    RAPPORTEUR = 3
    DEPT_HEAD = 4
    HOST = 5

    @property
    def prefix(self) -> str:
        return _PREFIXES[self]

    @property
    def label_ar(self) -> str:
        return _LABELS_AR[self]

    @classmethod
    def from_value(cls, value) -> "Role":
        try:
            return cls(int(value))
        except (ValueError, TypeError):
            raise ValidationError("دور غير صالح")


_PREFIXES = {
    Role.STUDENT: "STU",
    Role.STAGE_REP: "REP",
    Role.RAPPORTEUR: "RAP",
    Role.DEPT_HEAD: "HOD",
    Role.HOST: "HST",
}

_LABELS_AR = {
    Role.STUDENT: "طالب",
    Role.STAGE_REP: "ممثل مرحلة",
    Role.RAPPORTEUR: "مقرر القسم",
    Role.DEPT_HEAD: "رئيس القسم",
    Role.HOST: "مدير النظام",
}
