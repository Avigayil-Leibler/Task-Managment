"""One-time script: creates the first admin from the command line.

Run it once, from the project root:   python create_admin.py
It refuses to run if an admin already exists; further users are created through the API.
"""
import getpass
import sys

from pydantic import ValidationError

from app.database import SessionLocal, engine
from app.enums import UserRole
from app.models import Base
from app.repository import user_repository
from app.schemas import UserCreate
from app.service import user_service
from app.service.exceptions import ServiceError


def main() -> int:
    Base.metadata.create_all(engine)  # harmless if the tables already exist
    db = SessionLocal()
    try:
        if user_repository.exists_by_role(db, UserRole.ADMIN):
            print("An admin already exists. Create further users through the API.")
            return 1

        username = input("Username: ").strip()
        full_name = input("Full name: ").strip()
        email = input("Email: ").strip()
        password = getpass.getpass("Password: ")
        if password != getpass.getpass("Repeat password: "):
            print("The passwords do not match.")
            return 1

        try:
            data = UserCreate(
                username=username,
                full_name=full_name,
                email=email,
                role=UserRole.ADMIN,
                password=password,
            )
            user = user_service.create_user(db, data)
        except ValidationError as error:
            for item in error.errors():
                print(f"{item['loc'][0]}: {item['msg']}")
            return 1
        except ServiceError as error:
            print(error.message)
            return 1

        print(f"Admin '{user.username}' created.")
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    sys.exit(main())
