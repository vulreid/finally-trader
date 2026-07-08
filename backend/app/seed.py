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


def ensure_user_defaults(conn: sqlite3.Connection, user_id: int) -> None:
    conn.execute(
        """
        INSERT OR IGNORE INTO settings (user_id, assistant_auto_trade, data_provider, starting_cash)
        VALUES (?, 0, 'auto', 100000)
        """,
        (user_id,),
    )
    conn.execute(
        """
        INSERT OR IGNORE INTO portfolio_accounts (user_id, cash, initial_cash)
        VALUES (?, 100000, 100000)
        """,
        (user_id,),
    )
