"""Database schema and connection management using SQLite."""

from __future__ import annotations

from pathlib import Path
import sqlite3
from typing import Optional


class DatabaseManager:
    """Manages SQLite database connections and schema migrations."""

    SCHEMA_SQL = """
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        salt TEXT NOT NULL,
        full_name TEXT DEFAULT '',
        avatar_id TEXT DEFAULT 'bull_trader',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS stocks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
        symbol TEXT NOT NULL,
        company_name TEXT DEFAULT '',
        user_display_name TEXT DEFAULT '',
        nse_symbol TEXT,
        bse_code TEXT,
        preferred_exchange TEXT DEFAULT 'NSE',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS cycles (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
        stock_id INTEGER NOT NULL REFERENCES stocks(id) ON DELETE CASCADE,
        cycle_number INTEGER NOT NULL,
        reference_date DATE NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS market_data_cache (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        stock_symbol TEXT NOT NULL,
        trading_date DATE NOT NULL,
        open REAL,
        high REAL,
        low REAL,
        close REAL,
        volume INTEGER DEFAULT 0,
        source TEXT DEFAULT 'NSE',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(stock_symbol, trading_date)
    );

    CREATE TABLE IF NOT EXISTS alerts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
        stock_symbol TEXT NOT NULL,
        cycle_number INTEGER DEFAULT 1,
        condition_type TEXT NOT NULL,
        threshold_value REAL DEFAULT 0.0,
        target_bucket TEXT,
        is_enabled BOOLEAN DEFAULT 1,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        last_triggered_at TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS calculation_snapshots (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        cycle_id INTEGER REFERENCES cycles(id) ON DELETE CASCADE,
        stock_symbol TEXT NOT NULL,
        cycle_number INTEGER NOT NULL,
        calculation_date DATE NOT NULL,
        actual_reference_date DATE,
        reference_high REAL,
        current_price REAL,
        price_type TEXT,
        percentage_change REAL,
        bucket TEXT,
        data_source TEXT,
        calculated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS sessions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        token_hash TEXT UNIQUE NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        expires_at TIMESTAMP NOT NULL
    );

    CREATE INDEX IF NOT EXISTS idx_cycles_stock_id ON cycles(stock_id);
    CREATE INDEX IF NOT EXISTS idx_market_data ON market_data_cache(stock_symbol, trading_date);
    CREATE INDEX IF NOT EXISTS idx_users_username ON users(username);
    CREATE INDEX IF NOT EXISTS idx_sessions_token ON sessions(token_hash);
    """

    def __init__(self, db_path: Optional[str | Path] = None) -> None:
        self._memory_conn: Optional[sqlite3.Connection] = None
        if db_path is None:
            self.db_path = Path("stock_cycle_tracker.db")
        elif isinstance(db_path, str) and db_path == ":memory:":
            self.db_path = ":memory:"
        elif isinstance(db_path, str):
            self.db_path = Path(db_path)
        else:
            self.db_path = db_path

        if str(self.db_path) != ":memory:":
            if isinstance(self.db_path, Path):
                self.db_path.parent.mkdir(parents=True, exist_ok=True)
        else:
            self._memory_conn = sqlite3.connect(":memory:", check_same_thread=False)
            self._memory_conn.row_factory = sqlite3.Row
            self._memory_conn.execute("PRAGMA foreign_keys = ON")

        self._init_schema()

    def get_connection(self) -> sqlite3.Connection:
        if self._memory_conn is not None:
            return self._memory_conn
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def _init_schema(self) -> None:
        with self.get_connection() as conn:
            conn.executescript(self.SCHEMA_SQL)
            # Safe schema migrations for existing databases
            try:
                conn.execute("ALTER TABLE stocks ADD COLUMN user_id INTEGER REFERENCES users(id) ON DELETE CASCADE")
            except sqlite3.OperationalError:
                pass
            try:
                conn.execute("ALTER TABLE cycles ADD COLUMN user_id INTEGER REFERENCES users(id) ON DELETE CASCADE")
            except sqlite3.OperationalError:
                pass
            try:
                conn.execute("ALTER TABLE alerts ADD COLUMN user_id INTEGER REFERENCES users(id) ON DELETE CASCADE")
            except sqlite3.OperationalError:
                pass
            # `add_alert` never wrote `user_id`, so every alert created before
            # the column was honoured is an orphan. Alerts are personal rules,
            # not shared ones, so an orphan is invisible to everyone rather than
            # visible to everyone. Backfill them to the earliest account, which
            # is the owner of this database, so no existing rule is lost.
            try:
                conn.execute(
                    """
                    UPDATE alerts
                    SET user_id = (SELECT id FROM users ORDER BY id ASC LIMIT 1)
                    WHERE user_id IS NULL
                      AND EXISTS (SELECT 1 FROM users)
                    """
                )
            except sqlite3.OperationalError:
                pass
            conn.commit()
