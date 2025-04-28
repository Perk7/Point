CREATE TYPE pair AS (
    email VARCHAR(100),
    nick VARCHAR(20)
);

CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    email VARCHAR(100) NOT NULL UNIQUE,
    username VARCHAR(20) NOT NULL UNIQUE,
    avatar VARCHAR(255),
    tokens TEXT[] NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    friends pair[] DEFAULT ARRAY[]::pair[],
    UNIQUE (email, username)
);