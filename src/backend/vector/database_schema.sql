-- PostgreSQL schema for the recommendation system

-- For the embedding column in the games table, you will need to install the pgvector extension.
-- CREATE EXTENSION vector;

/*
CREATE TABLE games (
    appid INTEGER PRIMARY KEY,
    title VARCHAR(255) NOT NULL,
    genres TEXT[],
    game_description TEXT,
    tags TEXT[],
    publishers TEXT[],
    rating FLOAT,
    release_date DATE,
    price FLOAT,
    embedding VECTOR(384)  -- Sentence transformer embedding
);
*/

CREATE TABLE games (
    appid INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    detailed_description TEXT,
    genres TEXT[],
    platforms TEXT[],
    metacritic INTEGER,
    developers TEXT[],
    publishers TEXT[],
    release_date DATE,
    embedding VECTOR(384)  -- Sentence transformer embedding
);

/*
CREATE TABLE users (
    user_id SERIAL PRIMARY KEY,
    steam_id VARCHAR(50) UNIQUE,
    preferences JSONB,  -- {genres: [], tags: [], playtime_pref: ''}
    created_at TIMESTAMP DEFAULT NOW()
);
*/

CREATE TABLE users (
    user_id SERIAL PRIMARY KEY,
    steam_id VARCHAR(50) UNIQUE,
    preferences JSONB,  -- {genres: [], tags: [], playtime_pref: ''}
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE interactions (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(user_id) ON DELETE CASCADE,
    appid INTEGER REFERENCES games(appid) ON DELETE CASCADE,
    rating INTEGER CHECK (rating >=1 AND rating <= 5),  -- 1-5 scale
    feedback TEXT,
    timestamp TIMESTAMP DEFAULT NOW(),
	UNIQUE (user_id, appid)
);

CREATE TABLE recommendations (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(user_id) ON DELETE CASCADE,
    appid INTEGER REFERENCES games(appid) ON DELETE CASCADE,
    score FLOAT,
    explanation TEXT,
    timestamp TIMESTAMP DEFAULT NOW()
);
