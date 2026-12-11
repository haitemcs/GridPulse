import getpass

from sqlalchemy import or_, select

from app.config import ADMIN_EMAIL
from app.db import SessionLocal, create_tables
from app.models import User, UserRole
from app.security import hash_password


def main():
    print(f"Creating or updating the single GridPulse administrator: {ADMIN_EMAIL}")
    password = getpass.getpass("Choose admin password (minimum 8 characters): ")
    if len(password) < 8:
        raise SystemExit("Password must contain at least 8 characters.")

    create_tables()

    with SessionLocal() as db:
        admin = db.scalar(
            select(User).where(
                or_(
                    User.email == ADMIN_EMAIL,
                    User.employee_id == "GP-MANAGER-001",
                )
            )
        )

        if admin is None:
            admin = User(
                full_name="Haitem",
                email=ADMIN_EMAIL,
                password_hash=hash_password(password),
                role=UserRole.ADMIN,
            )
            db.add(admin)
        else:
            duplicate = db.scalar(
                select(User).where(
                    User.email == ADMIN_EMAIL,
                    User.id != admin.id,
                )
            )
            if duplicate is not None:
                raise SystemExit(
                    "A separate account already uses the admin email. "
                    "Resolve the duplicate account before promoting the old manager."
                )
            admin.full_name = "Haitem"
            admin.email = ADMIN_EMAIL
            admin.password_hash = hash_password(password)
            admin.role = UserRole.ADMIN

        db.commit()
        print("Administrator account ready.")
        print(f"Name: {admin.full_name}")
        print(f"Email: {admin.email}")
        print(f"Role: {admin.role.value}")
        print("Your password was hashed and was not saved in this script.")


if __name__ == "__main__":
    main()
