"""Create all tables. Run: python -m database.init_db"""
from database import models  # noqa: F401  (registers tables on Base)
from database.database import Base, engine


def init_db(bind=None) -> None:
    Base.metadata.create_all(bind=bind or engine)


if __name__ == "__main__":
    init_db()
    print("Database tables created.")
