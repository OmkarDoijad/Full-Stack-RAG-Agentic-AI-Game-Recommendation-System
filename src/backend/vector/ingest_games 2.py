import json
import psycopg2
from datetime import datetime
import os
from sentence_transformers import SentenceTransformer

EMBEDDER = SentenceTransformer('all-MiniLM-L6-v2')

DB_CONFIG = {
    "dbname": "game_db",
    "user": "postgres",
    "password": "rmane",
    "host": "localhost",
    "port": "5432"
}

HOME = os.path.expanduser("~")
JSON_FILE_PATH = os.path.join(HOME, 'Desktop/RecAI_proj_data/trending_12325.json')
#JSON_FILE_PATH = 'Search From APPID.json'

def get_db_connection():
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        return conn
    except Exception as e:
        print(f"Error connecting to database: {e}")
        return None

def build_embedding(game_data):
    text_parts = [
        game_data.get("title", ""),
        " ".join(game_data.get("genres", [])),
        game_data.get("detailed_description", "")
    ]
    return EMBEDDER.encode(" ".join(filter(None, text_parts))).tolist()


def parse_release_date(date_str):
    """
    Parses dates like 'Jun 16, 2009' into a Python date object.
    Returns None if parsing fails.
    """
    if not date_str:
        return None

    date_str = date_str.strip()
    # 1. Handle Portuguese months (found in trending_12325.json)
    replacements = {
        'dez.': 'Dec', 'jan.': 'Jan', 'fev.': 'Feb', 'mar.': 'Mar', 
        'abr.': 'Apr', 'mai.': 'May', 'jun.': 'Jun', 'jul.': 'Jul', 
        'ago.': 'Aug', 'set.': 'Sep', 'out.': 'Oct', 'nov.': 'Nov'
    }

    for pt, en in replacements.items():
        if pt in date_str.lower():
            date_str = date_str.lower().replace(pt, en).title()

    # 2. Try parsing multiple formats
    formats = [
        "%b %d, %Y",       # "Dec 3, 2025"
        "%d %b, %Y",       # "2 Dec, 2025"
        "%d/%b/%Y",        # "2/Dec/2025" (after replacement)
        "%Y-%m-%d"         # ISO format
    ]

    for fmt in formats:
        try:
            return datetime.strptime(date_str, fmt).date()
        except ValueError:
            continue
            
    print(f"Warning: Could not parse date: {date_str}")
    return None

def process_game_data(raw_data):
    """
    Transforms the raw JSON API response into a dictionary matching the DB schema.
    """
    # Extract genres. Convert list of dicts to list of strings
    genres = [g['description'] for g in raw_data.get('genres', [])]

    """
    # handle price. Convert cents to dollars
    if raw_data.get('is_free'):
        price = 0.0
    elif 'price_overview' in raw_data:
        price = raw_data['price_overview']['final']/100.00
    else:
        price = None
    """

    # Extract platforms
    platforms_raw = raw_data.get('platforms', {})
    platforms = [key for key, val in platforms_raw.items() if val]

    # Extract release date
    release_date_str = raw_data.get('release_date', {}).get('date')
    release_date = parse_release_date(release_date_str)

    # Extract metacritic
    metacritic = raw_data.get("metacritic", {}).get("score")
    
    """
    # Handle publishers
    publishers = raw_data.get('publishers', [])
    """

    game = {
        "appid": raw_data.get("appid"),
        "title": raw_data.get("name"),
        "detailed_description": raw_data.get("detailed_description", ""),
        "genres": genres,
        "platforms": platforms,
        "metacritic": metacritic,
        "developers": raw_data.get("developers", []),
        "publishers": raw_data.get("publishers", []),
        "release_date": release_date,
    }
    text_for_embedding = " ".join([
        game["title"] or "",
        " ".join(game["genres"]),
        game["detailed_description"] or "",
    ])
    game["embedding"] = EMBEDDER.encode(text_for_embedding).tolist()
    return game


def insert_game_into_db(conn, game_data):
    """
    Inserts a cleaned game dictionary into the PostgreSQL database.
    """

    query = """
    INSERT INTO games (
        appid, title, detailed_description, genres, platforms, metacritic, developers, publishers, release_date, embedding)
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    ON CONFLICT (appid) DO UPDATE SET
        title = EXCLUDED.title,
        detailed_description = EXCLUDED.detailed_description,
        genres = EXCLUDED.genres,
        metacritic = EXCLUDED.metacritic,
        release_date = EXCLUDED.release_date,
        embedding = EXCLUDED.embedding;
    """

    cur = conn.cursor()
    try:
        cur.execute(query, (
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
        ))
        conn.commit()
        print(f"Successfully inserted/updated: {game_data['title']} (AppID: {game_data['appid']})")
    except Exception as e:
        conn.rollback()
        print(f"Error inserting {game_data.get('title')}: {e}")
    finally:
        cur.close()

def main():
    # 1. Load JSON Data
    try:
        with open(JSON_FILE_PATH, 'r') as f:
            data = json.load(f)
    except FileNotFoundError:
        print(f"File not found: {JSON_FILE_PATH}")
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