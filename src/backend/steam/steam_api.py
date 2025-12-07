# src/backend/steam_api.py  (you can choose the exact path/name)

import os
import json
import requests
from dotenv import load_dotenv
from fastapi import FastAPI, Request, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware
from zoneinfo import ZoneInfo
from time import time
from datetime import datetime, timedelta
import redis

# NOTE: we removed these because they were unused:
# from fastapi_cache import FastAPICache
# from fastapi_cache.backends.redis import RedisBackend
# from sqlalchemy.orm import declarative_base
# Base = declarative_base()

load_dotenv()
API_KEY = os.getenv("API_KEY")

RATE_LIMIT = 75000
TIME_WINDOW = 86400
requestArray = {}
EASTERNTIME = ZoneInfo("America/New_York")

app = FastAPI()

redis_client = redis.Redis(
    host='redis-19636.c245.us-east-1-3.ec2.cloud.redislabs.com',
    port=19636,
    decode_responses=True,  # returns strings
    username="default",
    password="zCNTFePo3HYhCpHTF2Pc6HjB8BqpktoV",
)

# FastAPICache.init(...) was unused for your code, so it’s removed

def getTimeUntilUpdate() -> int:
    now = datetime.now(EASTERNTIME)

    today_1pm = now.replace(hour=13, minute=0, second=0, microsecond=0)
    if now < today_1pm:
        target = today_1pm
    else:
        target = today_1pm + timedelta(days=1)
    ttl = int((target - now).total_seconds())
    return max(ttl, 1)

# Middleware class designed to help with rate limiting
class CustomMiddleWare(BaseHTTPMiddleware): 
    async def dispatch(self, request: Request, call_next): 
        client_ip = request.client.host
        current_time = time()

        if client_ip in requestArray:
            request_times = requestArray[client_ip]

            # Take out old requests
            requestArray[client_ip] = [
                timestamp for timestamp in request_times
                if current_time - timestamp < TIME_WINDOW
            ]

            # Checks to see if the API has hit the rate limit
            if len(requestArray[client_ip]) >= RATE_LIMIT:
                raise HTTPException(status_code=429, detail="Too Many Requests")

        requestArray.setdefault(client_ip, []).append(current_time)

        # Go to next response
        response = await call_next(request)
        return response

# Add the middleware to the API itself
app.add_middleware(CustomMiddleWare)

# ---------- Your existing endpoints ----------

# Search for games by query string, currently working
@app.get("/api/games/search")
def search_games(query: str):
    url = "https://store.steampowered.com/search/results"
    params = {"term": query, "json": 1}
    response = requests.get(url, params=params, timeout=10)
    response.raise_for_status()
    return response.json()

# Get game details by appid, currently working
@app.get("/api/games/{appid}")
def get_game_details(appid: int):
    url = "https://store.steampowered.com/api/appdetails"
    params = {"appids": appid}
    response = requests.get(url, params=params, timeout=10)
    response.raise_for_status()
    raw = response.json()

    # Steam wraps each result under the appid string key
    app_block = raw.get(str(appid), {})

    # If Steam says success = False or block is missing, return a minimal stub
    if not app_block or not app_block.get("success"):
        return {
            "name": "",
            "appid": appid,
            "detailed_description": "",
            "genre": [],
            "platforms": {},
            "metacritic": {},
            "developers": [],
            "publishers": [],
            "releaseDate": {},
            "raw": app_block,
        }

    data = app_block.get("data", {})  # may still be {} but won't KeyError

    name = data.get("name", "")
    appid_val = data.get("steam_appid", appid)
    detailed_description = data.get("detailed_description", "")
    genre = data.get("genres", [])
    platforms = data.get("platforms", {})
    metacritic = data.get("metacritic", {})
    developers = data.get("developers", [])
    publishers = data.get("publishers", [])
    releaseDate = data.get("release_date", {})

    return {
        "name": name,
        "appid": appid_val,
        "detailed_description": detailed_description,
        "genre": genre,
        "platforms": platforms,
        "metacritic": metacritic,
        "developers": developers,
        "publishers": publishers,
        "releaseDate": releaseDate,
        "raw": app_block,
    }


# Get user information and library, currently working
@app.get("/api/user/{steamid}")
def get_user_info(steamID: int):
    # Get user profile information
    profileURL = "https://api.steampowered.com/ISteamUser/GetPlayerSummaries/v2/"
    profileParams = {"key": API_KEY, "steamids": steamID, "format": "json"}
    profileRequests = requests.get(profileURL, profileParams, timeout=10)
    profileData = profileRequests.json()
    steamsID = profileData["response"]["players"][0]["steamid"]
    profileState = profileData["response"]["players"][0]["profilestate"]
    personaName = profileData["response"]["players"][0]["personaname"]
    personaState = profileData["response"]["players"][0]["personastate"]
    timeCreated = profileData["response"]["players"][0]["timecreated"]
    totalProfileData = {
        "steamid": steamsID,
        "profileState": profileState,
        "personaName": personaName,
        "personaState": personaState,
        "timeCreated": timeCreated,
    }

    # Get user game library, currently working
    libraryURL = "https://api.steampowered.com/IPlayerService/GetOwnedGames/v1/"
    libraryParams = {
        "key": API_KEY,
        "steamid": steamID,
        "format": "json",
        "include_appinfo": True,
        "include_played_free_games": True,
    }
    libraryRequests = requests.get(libraryURL, libraryParams, timeout=10)
    libraryRequests.raise_for_status()
    libraryData = libraryRequests.json()
    totalGameData = libraryData["response"].get("games", [])
    totalLibraryData = []
    for game in totalGameData:
        appID = game.get("appid")
        totalLibraryData.append(get_game_details(appID))
    return {"profile": totalProfileData, "library": totalLibraryData}


# Get trending games
@app.get("/api/trending")
async def get_trending():
    url = "http://store.steampowered.com/api/featured/"
    response = requests.get(url, timeout=10)
    response.raise_for_status()
    games = response.json()
    featuredGames = games["featured_win"]
    trendingGames = []
    for game in featuredGames:
        appid = game.get("id")
        cached_item = redis_client.get(f"item_{appid}")
    
        if cached_item:
            item_data = json.loads(cached_item)
            # NOTE: you're returning immediately here, and using .decode()
            # which will error because cached_item is already a str.
            # You said you aren't using this endpoint, so I'm leaving
            # logic as-is; just be aware if you ever enable it.
            return {
                "Cached Item": appid,
                "cached": True,
                "data": cached_item,  # removed .decode('utf-8') to avoid error
            }
        else:
            # Simulate data fetching process
            item_data = get_game_details(appid)
        
        # Store the item in Redis for future requests
        redis_client.setex(f"item_{appid}", getTimeUntilUpdate(), json.dumps(item_data))
        trendingGames.append(item_data)
    return trendingGames


# Get reviews for a specific game, currently working
@app.get("/api/reviews/{appid}")
def get_reviews(appid: int):
    url = f"https://store.steampowered.com/appreviews/{appid}"
    params = {"json": 1, "language": "all", "purchase_type": "all"}
    response = requests.get(url, params=params, timeout=10)
    response.raise_for_status()
    return response.json()
