-- Migration: add evaluation column to chats table
-- Run this once against your PostgreSQL database if the table already exists.
-- (New installs get this automatically via init_db / SQLAlchemy create_all)

ALTER TABLE chats
    ADD COLUMN IF NOT EXISTS evaluation JSONB;

-- Optional: index for fast filtering of evaluated vs unevaluated chats
CREATE INDEX IF NOT EXISTS idx_chats_evaluation
    ON chats USING GIN (evaluation)
    WHERE evaluation IS NOT NULL;
