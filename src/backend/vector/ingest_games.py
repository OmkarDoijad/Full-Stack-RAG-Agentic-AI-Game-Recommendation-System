import json
import os
from datetime import datetime
from pathlib import Path

import psycopg2
from sentence_transformers import SentenceTransformer

# ----- EMBEDDING MODEL -----
# Same model as before, just defined once
EMBEDDER = SentenceTransformer("all-MiniLM-L6-v2")

# ----- DATABASE CONFIG (Docker pgvector) -----
# Default points to your Docker Postgres on port 5433
DB_CONFIG = {
    "dbname": os.getenv("GAME_DB_NAME", "game_db"),
    "user": os.getenv("GAME_DB_USER", "postgres"),
    "password": os.getenv("GAME_DB_PASSWORD", "postgres"),
    "host": os.getenv("GAME_DB_HOST", "localhost"),
    "port": os.getenv("GAME_DB_PORT", "5433"),
}

# ----- JSON FILE PATH -----
# Use trending_12325.json placed next to this script
BASE_DIR = Path(__file__).resolve().parent
JSON_FILE_PATH = BASE_DIR / "trending_12325.json"
# If you ever want to switch to another file, e.g. "Search From APPID.json",
# just change the filename above.


def get_db_connection():
    """Create and return a psycopg2 connection using DB_CONFIG."""
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        return conn
    except Exception as e:
        print(f"Error connecting to database: {e}")
        return None


def parse_release_date(date_str: str):
    """
    Parses dates like 'Jun 16, 2009' into a Python date object.
    Handles some localized month abbreviations from trending_12325.json.
    Returns None if parsing fails.
    """
    if not date_str:
        return None

    date_str = date_str.strip()

    # Handle Portuguese months (found in trending_12325.json)
    replacements = {
        "dez.": "Dec",
        "jan.": "Jan",
        "fev.": "Feb",
        "mar.": "Mar",
        "abr.": "Apr",
        "mai.": "May",
        "jun.": "Jun",
        "jul.": "Jul",
        "ago.": "Aug",
        "set.": "Sep",
        "out.": "Oct",
        "nov.": "Nov",
    }

    lower = date_str.lower()
    for pt, en in replacements.items():
        if pt in lower:
            lower = lower.replace(pt, en)
    # Re-titlecase after replacement
    date_str = lower.title()

    # Try multiple formats
    formats = [
        "%b %d, %Y",  # "Dec 3, 2025"
        "%d %b, %Y",  # "2 Dec, 2025"
        "%d/%b/%Y",   # "2/Dec/2025"
        "%Y-%m-%d",   # ISO
    ]

    for fmt in formats:
        try:
            return datetime.strptime(date_str, fmt).date()
        except ValueError:
            continue

    print(f"Warning: Could not parse date: {date_str}")
    return None


def process_game_data(raw_data: dict) -> dict:
    """
    Transforms the raw JSON API response into a dictionary matching the DB schema.
    Builds an embedding from title + genres + detailed description.
    """
    # Extract genres as list of strings
    genres = [g["description"] for g in raw_data.get("genres", [])]

    # Extract platforms
    platforms_raw = raw_data.get("platforms", {})
    platforms = [key for key, val in platforms_raw.items() if val]

    # Extract release date
    release_date_str = raw_data.get("release_date", {}).get("date")
    release_date = parse_release_date(release_date_str)

    # Extract metacritic score
    metacritic = raw_data.get("metacritic", {}).get("score")

    game = {
        "appid": raw_data.get("steam_appid") or raw_data.get("appid"),
        "title": raw_data.get("name"),
        "detailed_description": raw_data.get("detailed_description", ""),
        "genres": genres,
        "platforms": platforms,
        "metacritic": metacritic,
        "developers": raw_data.get("developers", []),
        "publishers": raw_data.get("publishers", []),
        "release_date": release_date,
    }

    # Build text for embedding
    text_for_embedding = " ".join(
        [
            game["title"] or "",
            " ".join(game["genres"]),
            game["detailed_description"] or "",
        ]
    ).strip()

    game["embedding"] = EMBEDDER.encode(text_for_embedding).tolist()
    return game


def insert_game_into_db(conn, game_data: dict):
    """
    Inserts a cleaned game dictionary into the PostgreSQL database.
    Uses ON CONFLICT to upsert on appid.
    """

    query = """
    INSERT INTO games (
        appid,
        title,
        detailed_description,
        genres,
        platforms,
        metacritic,
        developers,
        publishers,
        release_date,
        embedding
    )
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    ON CONFLICT (appid) DO UPDATE SET
        title = EXCLUDED.title,
        detailed_description = EXCLUDED.detailed_description,
        genres = EXCLUDED.genres,
        platforms = EXCLUDED.platforms,
        metacritic = EXCLUDED.metacritic,
        developers = EXCLUDED.developers,
        publishers = EXCLUDED.publishers,
        release_date = EXCLUDED.release_date,
        embedding = EXCLUDED.embedding;
    """

    cur = conn.cursor()
    try:
        cur.execute(
            query,
            (
                game_data["appid"],
                game_data["title"],
                game_data["detailed_description"],
                game_data["genres"],
                game_data["platforms"],
                game_data["metacritic"],
                game_data["developers"],
                game_data["publishers"],
                game_data["release_date"],
                game_data["embedding"],
            ),
        )
        conn.commit()
        print(
            f"Successfully inserted/updated: {game_data['title']} "
            f"(AppID: {game_data['appid']})"
        )
    except Exception as e:
        conn.rollback()
        print(f"Error inserting {game_data.get('title')}: {e}")
    finally:
        cur.close()


def main():
    # 1. Load JSON Data
    if not JSON_FILE_PATH.exists():
        print(f"File not found: {JSON_FILE_PATH}")
        return

    try:
        with open(JSON_FILE_PATH, "r") as f:
            data = json.load(f)
    except Exception as e:
        print(f"Error reading JSON file {JSON_FILE_PATH}: {e}")
        return

    # 2. Connect to DB
    conn = get_db_connection()
    if not conn:
        return

    # 3. Iterate through games in JSON
    if isinstance(data, list):
        for raw_game_data in data:
            cleaned_data = process_game_data(raw_game_data)
            insert_game_into_db(conn, cleaned_data)
    else:
        print("Error: JSON file root is not a list. Check file format.")

    conn.close()


if __name__ == "__main__":
    main()
