from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

from .config import DATABASE_URL, KYC_DIR, RESTORE_PENDING_DIR

# Une restauration préparée depuis l'application est appliquée ici, avant l'ouverture de la base.
if DATABASE_URL.startswith("sqlite:///"):
    from datetime import datetime as _dt
    from .restore_rules import apply_pending_restore
    apply_pending_restore(RESTORE_PENDING_DIR, DATABASE_URL[len("sqlite:///"):], KYC_DIR,
                          _dt.utcnow().strftime("%Y%m%d_%H%M%S"))

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
