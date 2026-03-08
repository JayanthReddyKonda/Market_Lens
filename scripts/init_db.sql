-- MarketLens Database Schema
-- ===========================
-- PostgreSQL schema for market_events table

-- Create database (run as superuser)
-- CREATE DATABASE marketlens;

-- Connect to database
-- \c marketlens

-- Create market_events table
CREATE TABLE IF NOT EXISTS market_events (
    id SERIAL PRIMARY KEY,
    ticker VARCHAR(20) NOT NULL,
    timestamp TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    price FLOAT NOT NULL,
    z_score FLOAT NOT NULL,
    summary TEXT,
    spacy_entities JSONB DEFAULT '{}',
    direction VARCHAR(10) NOT NULL DEFAULT 'UP',
    delta_percent FLOAT NOT NULL DEFAULT 0.0,
    rolling_mean FLOAT,
    rolling_std FLOAT,
    source_filing TEXT,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes for common queries
CREATE INDEX IF NOT EXISTS idx_market_events_ticker 
    ON market_events(ticker);

CREATE INDEX IF NOT EXISTS idx_market_events_timestamp 
    ON market_events(timestamp DESC);

CREATE INDEX IF NOT EXISTS idx_market_events_ticker_timestamp 
    ON market_events(ticker, timestamp DESC);

CREATE INDEX IF NOT EXISTS idx_market_events_active 
    ON market_events(is_active, timestamp DESC);

CREATE INDEX IF NOT EXISTS idx_market_events_zscore 
    ON market_events(z_score DESC);

-- Create function for auto-updating updated_at
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Create trigger for auto-updating updated_at
DROP TRIGGER IF EXISTS update_market_events_updated_at ON market_events;
CREATE TRIGGER update_market_events_updated_at
    BEFORE UPDATE ON market_events
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Grant permissions (adjust username as needed)
-- GRANT ALL PRIVILEGES ON TABLE market_events TO your_app_user;
-- GRANT USAGE, SELECT ON SEQUENCE market_events_id_seq TO your_app_user;
