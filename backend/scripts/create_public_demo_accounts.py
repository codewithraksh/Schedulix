
from getpass import getpass

from sqlalchemy import select

from app.core.security import hash_password
from app.database.session import SessionLocal
from app.models.academic import Faculty
from app.models.auth import User


ADMIN_EMAIL = "demo.admin@schedulix.edu"
FACULTY_LOGIN_EMAIL = "demo.faculty@schedulix.edu"
FACULTY_PROFILE_EMAIL = "anita.sharma@schedulix.edu"
FACULTY_PROFILE_NAME = "Dr. Anita Sharma"


def read_password(label: str) -> str:
    while True:
        password = getpass(
            f"Enter {label} password (minimum 12 characters): "
        )
        confirmation = getpass(f"Confirm {label} password: ")

        if password != confirmation:
            print("Passwords do not match. Try again.")
            continue

        if len(password) < 12:
            print("Password must contain at least 12 characters.")
            continue

        return password


def main() -> None:
    admin_password = read_password("DEMO ADMIN")
    faculty_password = read_password("DEMO FACULTY")

    db = SessionLocal()

    try:
        existing_emails = db.scalars(
            select(User.email).where(
                User.email.in_([ADMIN_EMAIL, FACULTY_LOGIN_EMAIL])
            )
        ).all()

        if existing_emails:
            raise RuntimeError(
                f"Demo accounts already exist: {existing_emails}"
            )

        faculty = db.scalar(
            select(Faculty).where(
                Faculty.email == FACULTY_PROFILE_EMAIL
            )
        )

        if faculty is None:
            raise RuntimeError(
                "Dr. Anita Sharma was not found. "
                "Seed the sample faculty data first."
            )

        if (
            faculty.name != FACULTY_PROFILE_NAME
            or faculty.status != "active"
            or faculty.user_account is not None
        ):
            raise RuntimeError(
                "Faculty profile validation failed. "
                "No demo accounts were created."
            )

        db.add_all(
            [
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
            ]
        )

        db.commit()

        print("\nPublic demo accounts created successfully.")
        print(f"Admin login: {ADMIN_EMAIL}")
        print(f"Faculty login: {FACULTY_LOGIN_EMAIL}")
        print(f"Faculty profile: {FACULTY_PROFILE_NAME}")
        print("Passwords were not displayed or saved.")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    main()
