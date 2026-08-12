CREATE TABLE IF NOT EXISTS users (
    id BIGINT PRIMARY KEY,
    username VARCHAR(64),
    first_name VARCHAR(64),
    language_code VARCHAR(5),
    created_at TIMESTAMP DEFAULT NOW() NOT NULL,
    is_banned BOOLEAN DEFAULT false NOT NULL
);

CREATE TABLE IF NOT EXISTS subscriptions (
    id SERIAL PRIMARY KEY,
    user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    plan VARCHAR(10) NOT NULL CHECK (plan IN ('week', 'month', 'year')),
    started_at TIMESTAMP NOT NULL,
    expires_at TIMESTAMP NOT NULL,
    is_active BOOLEAN DEFAULT true NOT NULL,
    payment_id VARCHAR(128),
    created_at TIMESTAMP DEFAULT NOW() NOT NULL
);

CREATE INDEX IF NOT EXISTS ix_subscriptions_user_active
    ON subscriptions (user_id, is_active, expires_at);

CREATE TABLE IF NOT EXISTS signals (
    id SERIAL PRIMARY KEY,
    asset VARCHAR(20) NOT NULL,
    asset_category VARCHAR(20) NOT NULL CHECK (asset_category IN ('forex', 'crypto', 'stocks', 'commodities', 'indices')),
    direction VARCHAR(4) NOT NULL CHECK (direction IN ('CALL', 'PUT')),
    timeframe VARCHAR(5) NOT NULL CHECK (timeframe IN ('15s', '1m', '3m', '5m', '15m', '1h')),
    duration_sec INTEGER NOT NULL,
    open_price DECIMAL(18,8),
    close_price DECIMAL(18,8),
    confidence FLOAT NOT NULL CHECK (confidence >= 0 AND confidence <= 1),
    indicator_score FLOAT NOT NULL CHECK (indicator_score >= -1 AND indicator_score <= 1),
    ml_confidence FLOAT NOT NULL CHECK (ml_confidence >= 0 AND ml_confidence <= 1),
    created_at TIMESTAMP DEFAULT NOW() NOT NULL,
    expires_at TIMESTAMP NOT NULL,
    result VARCHAR(10) DEFAULT 'PENDING' NOT NULL CHECK (result IN ('WIN', 'LOSS', 'PENDING')),
    agent_id VARCHAR(20) NOT NULL
);

CREATE INDEX IF NOT EXISTS ix_signals_active
    ON signals (expires_at, result, timeframe, asset_category);

CREATE INDEX IF NOT EXISTS ix_signals_created_at
    ON signals (created_at DESC);

CREATE TABLE IF NOT EXISTS sessions (
    id SERIAL PRIMARY KEY,
    user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    goal_amount DECIMAL(10,2) NOT NULL CHECK (goal_amount > 0),
    trade_amount DECIMAL(10,2) NOT NULL CHECK (trade_amount > 0),
    timeframe_filter VARCHAR(5) CHECK (timeframe_filter IN ('15s', '1m', '3m', '5m', '15m', '1h')),
    started_at TIMESTAMP DEFAULT NOW() NOT NULL,
    ended_at TIMESTAMP,
    status VARCHAR(10) DEFAULT 'active' NOT NULL CHECK (status IN ('active', 'completed', 'cancelled')),
    total_trades INTEGER DEFAULT 0 NOT NULL CHECK (total_trades >= 0),
    wins INTEGER DEFAULT 0 NOT NULL CHECK (wins >= 0),
    losses INTEGER DEFAULT 0 NOT NULL CHECK (losses >= 0),
    pnl DECIMAL(10,2) DEFAULT 0 NOT NULL,
    goal_reached BOOLEAN DEFAULT false NOT NULL
);

CREATE INDEX IF NOT EXISTS ix_sessions_user_status
    ON sessions (user_id, status, started_at DESC);

CREATE TABLE IF NOT EXISTS session_trades (
    id SERIAL PRIMARY KEY,
    session_id INTEGER NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    signal_id INTEGER NOT NULL REFERENCES signals(id) ON DELETE CASCADE,
    user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    result VARCHAR(4) NOT NULL CHECK (result IN ('WIN', 'LOSS')),
    trade_amount DECIMAL(10,2) NOT NULL CHECK (trade_amount > 0),
    pnl DECIMAL(10,2) NOT NULL,
    marked_at TIMESTAMP DEFAULT NOW() NOT NULL,
    UNIQUE (session_id, signal_id)
);

CREATE INDEX IF NOT EXISTS ix_session_trades_user_marked
    ON session_trades (user_id, marked_at DESC);

CREATE TABLE IF NOT EXISTS payments (
    id SERIAL PRIMARY KEY,
    user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    plan VARCHAR(10) NOT NULL CHECK (plan IN ('week', 'month', 'year')),
    amount DECIMAL(10,2) NOT NULL CHECK (amount > 0),
    currency VARCHAR(5) NOT NULL,
    status VARCHAR(20) DEFAULT 'pending' NOT NULL CHECK (status IN ('pending', 'paid', 'cancelled', 'failed')),
    provider VARCHAR(20) NOT NULL CHECK (provider IN ('stars', 'crypto')),
    provider_payment_id VARCHAR(128),
    created_at TIMESTAMP DEFAULT NOW() NOT NULL
);

CREATE INDEX IF NOT EXISTS ix_payments_user_status
    ON payments (user_id, status, created_at DESC);

CREATE TABLE IF NOT EXISTS channel_join_requests (
    id SERIAL PRIMARY KEY,
    user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    username VARCHAR(64),
    status VARCHAR(20) DEFAULT 'pending' NOT NULL CHECK (status IN ('pending', 'approved', 'rejected')),
    requested_at TIMESTAMP DEFAULT NOW() NOT NULL,
    reviewed_at TIMESTAMP,
    reviewed_by BIGINT,
    note TEXT
);

CREATE INDEX IF NOT EXISTS ix_channel_join_requests_status
    ON channel_join_requests (status, requested_at DESC);

