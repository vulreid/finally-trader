import sqlite3

from .security import hash_password


WATCHLIST = [
    ("AAPL", "Apple", 1),
    ("MSFT", "Microsoft", 2),
    ("NVDA", "NVIDIA", 3),
    ("AMZN", "Amazon", 4),
    ("GOOGL", "Alphabet", 5),
    ("META", "Meta Platforms", 6),
    ("BRK.B", "Berkshire Hathaway", 7),
    ("LLY", "Eli Lilly", 8),
    ("JPM", "JPMorgan Chase", 9),
    ("AVGO", "Broadcom", 10),
]

SYMBOL_NAMES = {
    symbol: name for symbol, name, _order in WATCHLIST
} | {
    "SPY": "SPDR S&P 500 ETF",
    "V": "Visa",
    "NFLX": "Netflix",
    "TSLA": "Tesla",
    "AMD": "Advanced Micro Devices",
    "COST": "Costco",
    "UNH": "UnitedHealth",
    "XOM": "Exxon Mobil",
    "MA": "Mastercard",
    "WMT": "Walmart",
}


def seed_database(conn: sqlite3.Connection) -> None:
    conn.executemany(
        """
        INSERT OR IGNORE INTO watchlist_symbols (symbol, name, sort_order)
        VALUES (?, ?, ?)
        """,
        WATCHLIST,
    )
    conn.execute(
        """
        INSERT OR IGNORE INTO users (email, name, password_hash)
        VALUES (?, ?, ?)
        """,
        ("demo@example.com", "Demo Trader", hash_password("password")),
    )
    user = conn.execute("SELECT id FROM users WHERE email = ?", ("demo@example.com",)).fetchone()
    if user:
        ensure_user_defaults(conn, int(user["id"]))
    migrate_starting_cash(conn)


def ensure_user_defaults(conn: sqlite3.Connection, user_id: int) -> None:
    conn.execute(
        """
        INSERT OR IGNORE INTO settings (user_id, assistant_auto_trade, data_provider, starting_cash)
        VALUES (?, 0, 'auto', 10000)
        """,
        (user_id,),
    )
    conn.execute(
        """
        INSERT OR IGNORE INTO portfolio_accounts (user_id, cash, initial_cash)
        VALUES (?, 10000, 10000)
        """,
        (user_id,),
    )


def migrate_starting_cash(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        UPDATE settings
        SET starting_cash = 10000
        WHERE starting_cash = 100000
        """
    )
    conn.execute(
        """
        UPDATE portfolio_accounts
        SET
            cash = CASE WHEN cash >= 90000 THEN cash - 90000 ELSE cash END,
            initial_cash = 10000,
            updated_at = CURRENT_TIMESTAMP
        WHERE initial_cash = 100000
        """
    )
