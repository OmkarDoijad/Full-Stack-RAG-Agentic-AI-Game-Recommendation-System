import os
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy import create_engine
import requests
from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from .agentic.basic_agent import AdvancedGameRecAgent
from .vector.search import semantic_search

# Where your Steam microservice is running
STEAM_SERVICE_BASE_URL = os.getenv("STEAM_SERVICE_BASE_URL", "http://localhost:8001")

# Single shared agent instance
agent = AdvancedGameRecAgent()

app = FastAPI(title="Game Rec Orchestration API")

# In-memory history: { user_id: [ {message, reply, games}, ... ] }
user_history: Dict[str, List[Dict[str, Any]]] = {}

# --- Database session (same DB as semantic_search) ---
DATABASE_URL = os.getenv(
    "GAME_DB_URL",
    "postgresql://postgres:postgres@localhost:5433/game_db",
)

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)




# ---- CORS ----
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==== MODELS ====

class Game(BaseModel):
    appid: Optional[int] = None
    title: str
    reason: Optional[str] = None
    tags: Optional[List[str]] = None
    image: Optional[str] = None
    # Optional: Steam metadata attached by orchestrator
    steam_meta: Optional[Dict[str, Any]] = None

class ChatRequest(BaseModel):
    message: str
    user_id: Optional[str] = None

class ChatResponse(BaseModel):
    reply: str
    games: List[Game] = []

class Feedback(BaseModel):
    user_id: str
    appid: int
    rating: int
    comment: Optional[str] = None


# ==== STEAM HELPERS ====


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.post("/api/sync/trending")
def sync_trending(db: Session = Depends(get_db)):
    games = steam_get_trending_games()

    count = 0
    for game in games:
        try:
            appid = game.get("appid") or game.get("id")
            if not appid:
                continue

            title = game.get("name", "")
            desc  = game.get("short_description", "")
            genres_raw = game.get("genres", [])
            genres = [g["description"] for g in genres_raw] if isinstance(genres_raw, list) else []

            text = f"{title} {desc} {' '.join(genres)}"
            embedding = embed_text(text)

            insert_or_update_game(
                db=db,
                appid=appid,
                title=title,
                detailed_description=desc,
                genres=genres,
                embedding=embedding,
                raw=game,
            )

            count += 1
        except Exception as e:
            print("Error syncing:", e)

    return {"status": "ok", "games_synced": count}


def sync_games_from_steam():
    trending = steam_get_trending_games()  # calls live Steam API
    for game in trending:
        cleaned = clean_game_data(game)
        embedding = embed(cleaned["text"])
        insert_or_update_in_db(cleaned, embedding)

def sync_games_from_steam(db: Session):
    trending = steam_get_trending_games()  # ⬅️ this calls the Steam microservice

    for game in trending:
        # Clean + normalize game fields
        title = game.get("name", "")
        description = game.get("detailed_description", "")
        genres = [g.get("description") for g in game.get("genres", [])]

        # Create text for embedding
        text = f"{title} {description} {' '.join(genres)}"

        # Generate embedding
        embedding = embed_text(text)

        # Insert or update into DB
        insert_or_update_game(
            db=db,
            appid=game["appid"],
            title=title,
            detailed_description=description,
            genres=genres,
            platforms=game.get("platforms", {}),
            metacritic=game.get("metacritic", {}),
            developers=game.get("developers", []),
            publishers=game.get("publishers", []),
            release_date=game.get("release_date", {}),
            embedding=embedding
        )


def steam_get_game_details(appid: int) -> Dict[str, Any]:
    """Call your Steam microservice to get game metadata."""
    url = f"{STEAM_SERVICE_BASE_URL}/api/games/{appid}"
    resp = requests.get(url, timeout=10)
    resp.raise_for_status()
    return resp.json()


def steam_search_games(query: str) -> Dict[str, Any]:
    """Search games by query via your Steam service."""
    url = f"{STEAM_SERVICE_BASE_URL}/api/games/search"
    resp = requests.get(url, params={"query": query}, timeout=10)
    resp.raise_for_status()
    return resp.json()


def steam_get_reviews(appid: int) -> Dict[str, Any]:
    """Get reviews via your Steam service."""
    url = f"{STEAM_SERVICE_BASE_URL}/api/reviews/{appid}"
    resp = requests.get(url, timeout=10)
    resp.raise_for_status()
    return resp.json()


# ==== CORE ORCHESTRATION ====

def orchestrate_user_query(user_id: Optional[str], message: str) -> Dict[str, Any]:
    """
    1) Ask agent (Member 1) for a natural-language reply + candidate games.
    2) Optionally enrich each game with Steam metadata (Member 3).
    3) Return reply + enriched games to /api/chat.
    """

    # 1) Let the agent do perception + reasoning + planning + game selection.
    #    It already uses the semantic search / vector DB under the hood.
    agent_result = agent.handle_query(
        user_message=message,
        user_id=user_id,
        max_games=5,   # adjust if you want more or fewer games
    )

    reply_text = agent_result.get("reply", "")
    agent_games: List[Dict[str, Any]] = agent_result.get("games", [])

    enriched_games: List[Dict[str, Any]] = []

    for g in agent_games:
        appid = g.get("appid")
        steam_meta = None

        if appid is not None:
            try:
                # Optional enrichment with live Steam details
                steam_meta = steam_get_game_details(appid)
            except Exception as e:
                steam_meta = {"error": str(e)}

        enriched_games.append(
            {
                "appid": appid,
                "title": g.get("title") or g.get("name", "Unknown game"),
                # ✅ use the agent's explanation, not a hardcoded phrase
                "reason": g.get("reason", ""),
                # ✅ tags come from the agent (which normalized genres)
                "tags": g.get("tags", []),
                "image": None,   # later you can pull header_image from steam_meta if you want
                "steam_meta": steam_meta,
            }
        )

    return {
        "reply": reply_text,
        "games": enriched_games,
    }

    


# ==== ENDPOINTS ====

@app.get("/")
def root():
    return {"message": "Orchestration API running ✅"}


@app.post("/api/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    result = orchestrate_user_query(req.user_id, req.message)

    games_models: List[Game] = [
        Game(
            appid=g.get("appid"),
            title=g.get("title", "Unknown game"),
            reason=g.get("reason"),
            tags=g.get("tags") or [],
            image=g.get("image"),
        )
        for g in result.get("games", [])
    ]

    reply_text = result.get(
        "reply",
        f"I processed your message: '{req.message}', but no explanation was provided.",
    )

    if req.user_id:
        user_history.setdefault(req.user_id, []).append(
            {
                "message": req.message,
                "reply": reply_text,
                "games": [g.model_dump() for g in games_models],
            }
        )

    return ChatResponse(
        reply=reply_text,
        games=games_models,
    )

@app.post("/api/sync/trending")
def sync_trending(db: Session = Depends(get_db)):
    count = sync_games_from_steam(db)
    return {"status": "ok", "games_synced": count}



@app.get("/api/recommendations/{user_id}")
def get_recommendations(user_id: str):
    # TODO: later integrate with real rec store / vector DB
    return {
        "user_id": user_id,
        "recommendations": [
            {"appid": 123, "title": "Slay the Spire", "score": 0.92},
            {"appid": 456, "title": "Hades", "score": 0.90},
        ],
    }


@app.post("/api/feedback")
def submit_feedback(feedback: Feedback):
    # TODO: persist feedback, feed back into agent / models
    return {"status": "ok"}


@app.get("/api/history/{user_id}")
def get_history(user_id: str, limit: int = 10) -> Dict[str, Any]:
    """
    Return recent interactions for a given user_id from the in-memory
    conversation history stored by the agent.
    """

    # agent.conversation_history was already appended to in handle_query()
    full_history = getattr(agent, "conversation_history", [])

    # filter by user_id
    user_items = [h for h in full_history if h.get("user_id") == user_id]

    if not user_items:
        # optional: you can just return empty list instead of error
        return {"user_id": user_id, "history": []}

    # newest first, limit to N
    user_items = sorted(
        user_items,
        key=lambda x: x.get("timestamp", ""),
        reverse=True,
    )[:limit]

    return {
        "user_id": user_id,
        "history": user_items,
    }


@app.post("/api/auth/login")
def login():
    # TODO: Steam OpenID integration here later
    return {"status": "stub", "token": "fake-token"}
