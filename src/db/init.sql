-- src/db/init.sql

-- Table to store simulation date
CREATE TABLE IF NOT EXISTS app_state (
    id SERIAL PRIMARY KEY,
    current_date DATE NOT NULL
);

INSERT INTO app_state (current_date)
SELECT '2011-01-01'
WHERE NOT EXISTS (SELECT 1 FROM app_state);

-- Table to store users (renamed to users_engine)
CREATE TABLE IF NOT EXISTS users_engine (
    uid SERIAL PRIMARY KEY,
    username VARCHAR(100) UNIQUE NOT NULL,
    money NUMERIC(12,2) DEFAULT 100000,
    portfolio JSONB DEFAULT '{}'::jsonb,
    transactions JSONB DEFAULT '[]'::jsonb
);

-- Table to store user action history
CREATE TABLE IF NOT EXISTS history (
    id SERIAL PRIMARY KEY,
    username VARCHAR(100) NOT NULL,
    action_type VARCHAR(50) NOT NULL,
    company VARCHAR(100),
    details JSONB,
    created_at TIMESTAMP DEFAULT NOW()
);
