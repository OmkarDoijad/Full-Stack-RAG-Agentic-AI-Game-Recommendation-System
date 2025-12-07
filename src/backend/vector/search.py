from sqlalchemy import create_engine, text
from sentence_transformers import SentenceTransformer
import os
from typing import List, Dict, Any

# --- Database (Docker pgvector) ---
DATABASE_URL = os.getenv(
    "GAME_DB_URL",
    "postgresql://postgres:postgres@localhost:5433/game_db",
)

engine = create_engine(DATABASE_URL)

MODEL_NAME = os.getenv("GAME_EMBED_MODEL", "all-MiniLM-L6-v2")
model = SentenceTransformer(MODEL_NAME)


def _to_vector_literal(vec: List[float]) -> str:
    return "[" + ",".join(str(x) for x in vec) + "]"


def semantic_search(query: str, top_k: int = 5) -> List[Dict[str, Any]]:
    embedding = model.encode(query).tolist()
    embedding_literal = _to_vector_literal(embedding)

    sql = text(
        """
        SELECT
            appid,
            title,
            detailed_description,
            genres,
            platforms,
            metacritic,
            developers,
            publishers,
            release_date,
            embedding <-> CAST(:query_embedding AS vector) AS distance
        FROM games
        ORDER BY embedding <-> CAST(:query_embedding AS vector)
        LIMIT :top_k;
        """
    )

    with engine.connect() as conn:
        rows = conn.execute(
            sql,
            {
                "query_embedding": embedding_literal,
                "top_k": top_k,
            },
        ).mappings().all()

    return [dict(row) for row in rows]
