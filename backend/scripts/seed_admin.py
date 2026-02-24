import os

from app.core.security import get_password_hash
from app.db.models.user import User, UserRole
from app.db.session import SessionLocal


def main() -> None:
    db = SessionLocal()
    try:
        admin = db.query(User).filter(User.employee_id == "admin").first()
        if admin:
            print("Admin already exists")
            return
        password = os.getenv("ADMIN_PASSWORD", "admin123")
        admin = User(
            name="Administrator",
            employee_id="admin",
            role=UserRole.ADMIN,
            status="ACTIVE",
            hashed_password=get_password_hash(password),
        )
        db.add(admin)
        db.commit()
        print("Admin created")
    finally:
        db.close()


if __name__ == "__main__":
    main()
