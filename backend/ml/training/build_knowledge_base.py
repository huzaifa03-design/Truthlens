"""Build and verify the TruthLens RAG Knowledge Base index over official India Code, RBI, CERT-In, MeitY, and NCRP docs."""
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BACKEND_DIR))

from app.database import Base, SessionLocal, engine
from app.services.rag_chatbot import invalidate_kb_index, retrieve_kb_chunks
from app.services.seed_data import seed_database


def main():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
        invalidate_kb_index()
        hits = retrieve_kb_chunks(db, "Section 66D impersonation RBI 1930 reporting", top_k=3)
        print(f"[OK] Knowledge base indexed cleanly. Sample retrieval count: {len(hits)}")
        for h in hits:
            print(f"  - {h['title']} ({h['organization']})")
    finally:
        db.close()


if __name__ == "__main__":
    main()
