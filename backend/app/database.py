from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.orm import declarative_base, sessionmaker
from app.config import get_settings

settings = get_settings()

is_sqlite = settings.DATABASE_URL.startswith("sqlite")
connect_args = {"check_same_thread": False} if is_sqlite else {}

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True,
    future=True,
)

if is_sqlite:
    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)
Base = declarative_base()


def run_safe_schema_migrations() -> None:
    """Safely add new TruthLens columns to existing SQLite tables without destroying SafeNet data."""
    inspector = inspect(engine)
    existing_tables = set(inspector.get_table_names())
    alter_statements = []

    if "detection_records" in existing_tables:
        cols = {c["name"] for c in inspector.get_columns("detection_records")}
        record_additions = {
            "analysis_uid": "VARCHAR(48)",
            "fraud_risk_level": "VARCHAR(24)",
            "manipulation_risk_level": "VARCHAR(32)",
            "manipulation_model_confidence": "FLOAT",
            "model_version": "VARCHAR(64)",
            "model_availability": "VARCHAR(64)",
            "processing_time_ms": "FLOAT",
            "limitations": "TEXT",
            "provenance_status": "VARCHAR(48)",
            "provenance_json": "JSON",
            "audio_analysis_json": "JSON",
            "highlighted_phrases_json": "JSON",
        }
        for col, col_type in record_additions.items():
            if col not in cols:
                alter_statements.append(f"ALTER TABLE detection_records ADD COLUMN {col} {col_type}")

    if "detection_indicators" in existing_tables:
        cols = {c["name"] for c in inspector.get_columns("detection_indicators")}
        ind_additions = {
            "source_modality": "VARCHAR(32) DEFAULT 'text'",
            "model_or_rule": "VARCHAR(120)",
            "confidence": "FLOAT",
            "bounding_box": "JSON",
            "timestamp_end_seconds": "FLOAT",
        }
        for col, col_type in ind_additions.items():
            if col not in cols:
                alter_statements.append(f"ALTER TABLE detection_indicators ADD COLUMN {col} {col_type}")

    if alter_statements:
        with engine.begin() as conn:
            for stmt in alter_statements:
                conn.execute(text(stmt))


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
