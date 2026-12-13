-- Run as a PostgreSQL admin (e.g. postgres) against the notes_db database:
--   CREATE ROLE notes_app WITH LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE PASSWORD '<choose-a-strong-password>';
--   CREATE DATABASE notes_db;
--   \c notes_db
--   \i backend/schema.sql

CREATE TABLE IF NOT EXISTS notes (
    id SERIAL PRIMARY KEY,
    content TEXT NOT NULL CHECK (char_length(btrim(content)) BETWEEN 1 AND 500),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Least-privilege permissions: the app role can read, insert, and delete rows,
-- but cannot alter or drop tables.
GRANT SELECT, INSERT, DELETE ON TABLE notes TO notes_app;
GRANT USAGE, SELECT ON SEQUENCE notes_id_seq TO notes_app;
