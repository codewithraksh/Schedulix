
import os
import sys
from pathlib import Path

from sqlalchemy import select

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.core.security import hash_password
from app.database.session import SessionLocal
from app.models.academic import Faculty
from app.models.auth import User


ADMIN_EMAIL = "demo.admin@schedulix.edu"
FACULTY_LOGIN_EMAIL = "demo.faculty@schedulix.edu"
FACULTY_PROFILE_EMAIL = "anita.sharma@schedulix.edu"
FACULTY_PROFILE_NAME = "Dr. Anita Sharma"


def main() -> None:
    admin_password = os.environ.get("DEMO_ADMIN_PASSWORD", "")
    faculty_password = os.environ.get("DEMO_FACULTY_PASSWORD", "")

    if len(admin_password) < 12 or len(faculty_password) < 12:
        raise RuntimeError(
            "DEMO_ADMIN_PASSWORD and DEMO_FACULTY_PASSWORD "
            "must both be configured with at least 12 characters."
        )

    db = SessionLocal()

    try:
        existing_users = db.scalars(
            select(User).where(
                User.email.in_([ADMIN_EMAIL, FACULTY_LOGIN_EMAIL])
            )
        ).all()

        if len(existing_users) == 2:
            print("Both public demo accounts already exist. No changes made.")
            return

        if existing_users:
            raise RuntimeError(
                "Only one demo account exists. Manual verification is required."
            )

        faculty = db.scalar(
            select(Faculty).where(
                Faculty.email == FACULTY_PROFILE_EMAIL
            )
        )

        if faculty is None:
            raise RuntimeError(
                "Dr. Anita Sharma was not found. "
                "Complete sample data seeding first."
            )

        if (
            faculty.name != FACULTY_PROFILE_NAME
            or faculty.status != "active"
            or faculty.user_account is not None
        ):
            raise RuntimeError(
                "Faculty profile verification failed. "
                "No demo accounts were created."
            )

        db.add_all([
            User(
                email=ADMIN_EMAIL,
                full_name="Demo Administrator",
                password_hash=hash_password(admin_password),
                role="admin",
                faculty_id=None,
                is_active=True,
            ),
            User(
                email=FACULTY_LOGIN_EMAIL,
                full_name="Demo Faculty",
                password_hash=hash_password(faculty_password),
                role="faculty",
                faculty_id=faculty.id,
                is_active=True,
            ),
        ])

        db.commit()

        print("Both public demo accounts created successfully.")
        print(f"Admin login: {ADMIN_EMAIL}")
        print(f"Faculty login: {FACULTY_LOGIN_EMAIL}")
        print("Passwords were not printed or stored in plaintext.")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    main()
