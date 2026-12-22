"""Create an admin user. Usage: python -m scripts.create_admin USERNAME EMAIL PASSWORD"""
import sys

from backend.services.users import ensure_admin
from database.database import SessionLocal
from database.init_db import init_db

if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit("Usage: python -m scripts.create_admin USERNAME EMAIL PASSWORD")
    init_db()
    with SessionLocal() as db:
        print("Admin created." if ensure_admin(db, *sys.argv[1:]) else "Admin already exists or invalid input.")
