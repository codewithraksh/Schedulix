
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
        admin = db.scalar(
            select(User).where(User.email == ADMIN_EMAIL)
        )
        demo_faculty = db.scalar(
            select(User).where(User.email == FACULTY_LOGIN_EMAIL)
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
        ):
            raise RuntimeError(
                "Faculty profile verification failed."
            )

        if admin is not None:
            if admin.role != "admin" or admin.faculty_id is not None:
                raise RuntimeError(
                    "Existing admin account validation failed."
                )
            if not admin.is_active:
                raise RuntimeError("Admin demo account is inactive.")

        if demo_faculty is not None:
            if (
                demo_faculty.role != "faculty"
                or demo_faculty.faculty_id != faculty.id
            ):
                raise RuntimeError(
                    "Existing faculty demo account validation failed."
                )
            if not demo_faculty.is_active:
                raise RuntimeError("Faculty demo account is inactive.")

        if demo_faculty is None and faculty.user_account is not None:
            raise RuntimeError(
                "Faculty profile is already linked to another account."
            )

        if admin is None:
            admin = User(
                email=ADMIN_EMAIL,
                full_name="Demo Administrator",
                role="admin",
                faculty_id=None,
                is_active=True,
            )
            db.add(admin)

        if demo_faculty is None:
            demo_faculty = User(
                email=FACULTY_LOGIN_EMAIL,
                full_name="Demo Faculty",
                role="faculty",
                faculty_id=faculty.id,
                is_active=True,
            )
            db.add(demo_faculty)

        # Apply the configured demo passwords on every startup.
        admin.password_hash = hash_password(admin_password)
        demo_faculty.password_hash = hash_password(faculty_password)

        db.commit()

        print("Both public demo accounts are ready.")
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
