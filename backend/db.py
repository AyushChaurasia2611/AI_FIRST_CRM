import os

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker


# Default to local SQLite so the project works out-of-the-box.
# You can override with env var, e.g.:
# DATABASE_URL="mysql+pymysql://root:password@localhost/ai_crm"
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./ai_crm.db")

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)
Base = declarative_base()