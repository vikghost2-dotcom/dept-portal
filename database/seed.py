"""Seeds the database on first run."""
from sqlalchemy import select

from core.managers import AccountManager
from core.roles import Role
from core.services import AnnouncementService
from core.users import UserFactory
from database.models import UserModel, db

SEED_ACCOUNTS = [
    # (name, password, role, stage)
    ("رئيس القسم", "head123", Role.DEPT_HEAD, None),
    ("مقرر القسم", "rap123", Role.RAPPORTEUR, None),
    ("طالب تجريبي", "stu123", Role.STUDENT, 2),
]
ROOT = ("مدير النظام", "host123")


def seed_database(services) -> bool:
    """Returns True if seeding happened."""
    if db.session.scalar(select(UserModel.account_id).limit(1)) is not None:
        return False
    accounts: AccountManager = services.accounts
    root_model = accounts.bootstrap_root(*ROOT)
    root = UserFactory.from_model(root_model)
    rows = [(root_model, ROOT[1])]
    for name, pwd, role, stage in SEED_ACCOUNTS:
        rows.append((accounts.create_account(root, name, pwd, role, stage), pwd))
    head = UserFactory.from_model(rows[1][0])
    services.announcements.publish(head, "مرحباً بكم في بوابة القسم",
                                   "تم إطلاق نظام إدارة القسم. يمكنكم تقديم الطلبات الرسمية ومتابعتها من هنا.")

    line = "=" * 60
    print(f"\n{line}\n  Database created - default login accounts\n{line}")
    for m, pwd in rows:
        print(f"  ID: {m.account_id}   Password: {pwd:<9}  {m.display_code}  ({m.role_enum.name})")
    print(f"{line}\n  Change these passwords after first login!\n{line}\n")
    return True
