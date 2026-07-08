import sqlite3
from threading import RLock

from fastapi import HTTPException, status

from .market_data import quote_for
from .seed import SYMBOL_NAMES, ensure_user_defaults


WRITE_LOCK = RLock()


def user_by_email(conn: sqlite3.Connection, email: str) -> sqlite3.Row | None:
    return conn.execute("SELECT * FROM users WHERE lower(email) = lower(?)", (email,)).fetchone()


def user_by_id(conn: sqlite3.Connection, user_id: int) -> sqlite3.Row | None:
    return conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()


def settings_out(row: sqlite3.Row) -> dict:
    return {
        "assistant_auto_trade": bool(row["assistant_auto_trade"]),
        "data_provider": row["data_provider"],
        "starting_cash": row["starting_cash"],
    }


def get_settings_row(conn: sqlite3.Connection, user_id: int) -> sqlite3.Row:
    row = conn.execute("SELECT * FROM settings WHERE user_id = ?", (user_id,)).fetchone()
    assert row is not None
    return row


def update_settings(
    conn: sqlite3.Connection,
    user_id: int,
    assistant_auto_trade: bool | None,
    data_provider: str | None,
) -> dict:
    current = get_settings_row(conn, user_id)
    provider = data_provider or current["data_provider"]
    if provider not in {"auto", "polygon", "massive", "stooq", "simulated"}:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid data provider")
    auto_trade = (
        int(assistant_auto_trade) if assistant_auto_trade is not None else current["assistant_auto_trade"]
    )
    with WRITE_LOCK:
        conn.execute(
            """
            UPDATE settings
            SET assistant_auto_trade = ?, data_provider = ?, updated_at = CURRENT_TIMESTAMP
            WHERE user_id = ?
            """,
            (auto_trade, provider, user_id),
        )
    return settings_out(get_settings_row(conn, user_id))


def watchlist(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    return conn.execute("SELECT * FROM watchlist_symbols ORDER BY sort_order").fetchall()


def symbol_name(symbol: str) -> str:
    symbol = symbol.upper()
    return SYMBOL_NAMES.get(symbol, symbol)


def add_watchlist_symbol(conn: sqlite3.Connection, symbol: str, name: str | None = None) -> dict:
    symbol = symbol.upper().strip()
    if not symbol or not symbol.replace(".", "").isalnum() or len(symbol) > 8:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid symbol")
    next_order = conn.execute("SELECT COALESCE(MAX(sort_order), 0) + 1 FROM watchlist_symbols").fetchone()[0]
    with WRITE_LOCK:
        conn.execute(
            """
            INSERT INTO watchlist_symbols (symbol, name, sort_order)
            VALUES (?, ?, ?)
            ON CONFLICT(symbol) DO UPDATE SET name = excluded.name
            """,
            (symbol, name or symbol_name(symbol), next_order),
        )
    return {"symbol": symbol, "name": name or symbol_name(symbol)}


async def refresh_quotes(conn: sqlite3.Connection, provider: str) -> list[dict]:
    quotes = []
    for row in watchlist(conn):
        quote = await quote_for(row["symbol"], row["name"], provider)
        with WRITE_LOCK:
            conn.execute(
                """
                INSERT INTO quotes (symbol, price, previous_close, source, updated_at)
                VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(symbol) DO UPDATE SET
                    price = excluded.price,
                    previous_close = excluded.previous_close,
                    source = excluded.source,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (quote["symbol"], quote["price"], quote["previous_close"], quote["source"]),
            )
        change = quote["price"] - quote["previous_close"]
        quote["change"] = round(change, 2)
        quote["change_percent"] = round(change / quote["previous_close"] * 100, 2)
        quotes.append(quote)
    return quotes


def account_row(conn: sqlite3.Connection, user_id: int) -> sqlite3.Row:
    row = conn.execute("SELECT * FROM portfolio_accounts WHERE user_id = ?", (user_id,)).fetchone()
    assert row is not None
    return row


def latest_quote_map(conn: sqlite3.Connection) -> dict[str, sqlite3.Row]:
    rows = conn.execute("SELECT q.*, w.name FROM quotes q JOIN watchlist_symbols w ON w.symbol = q.symbol").fetchall()
    return {row["symbol"]: row for row in rows}


def portfolio_out(conn: sqlite3.Connection, user_id: int) -> dict:
    account = account_row(conn, user_id)
    quote_map = latest_quote_map(conn)
    rows = conn.execute(
        """
        SELECT h.*, w.name FROM holdings h
        JOIN watchlist_symbols w ON w.symbol = h.symbol
        WHERE h.account_id = ? AND h.quantity > 0
        ORDER BY h.symbol
        """,
        (account["id"],),
    ).fetchall()
    holdings = []
    holdings_value = 0.0
    for row in rows:
        quote = quote_map.get(row["symbol"])
        price = float(quote["price"]) if quote else float(row["average_cost"])
        market_value = float(row["quantity"]) * price
        holdings_value += market_value
        cost_basis = float(row["quantity"]) * float(row["average_cost"])
        unrealized = market_value - cost_basis
        holdings.append(
            {
                "symbol": row["symbol"],
                "name": row["name"],
                "quantity": round(float(row["quantity"]), 4),
                "average_cost": round(float(row["average_cost"]), 2),
                "price": round(price, 2),
                "market_value": round(market_value, 2),
                "cost_basis": round(cost_basis, 2),
                "unrealized_pl": round(unrealized, 2),
                "unrealized_pl_percent": round(unrealized / cost_basis * 100, 2) if cost_basis else 0,
                "weight": 0,
            }
        )
    total_value = float(account["cash"]) + holdings_value
    for holding in holdings:
        holding["weight"] = round(holding["market_value"] / total_value * 100, 2) if total_value else 0
    total_pl = total_value - float(account["initial_cash"])
    return {
        "cash": round(float(account["cash"]), 2),
        "initial_cash": round(float(account["initial_cash"]), 2),
        "holdings_value": round(holdings_value, 2),
        "total_value": round(total_value, 2),
        "total_pl": round(total_pl, 2),
        "total_pl_percent": round(total_pl / float(account["initial_cash"]) * 100, 2)
        if account["initial_cash"]
        else 0,
        "holdings": holdings,
    }


def trade_to_out(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "symbol": row["symbol"],
        "side": row["side"],
        "quantity": row["quantity"],
        "price": row["price"],
        "notional": row["notional"],
        "created_at": row["created_at"],
    }


def list_trades(conn: sqlite3.Connection, user_id: int) -> list[dict]:
    account = account_row(conn, user_id)
    rows = conn.execute(
        "SELECT * FROM trades WHERE account_id = ? ORDER BY id DESC LIMIT 50", (account["id"],)
    ).fetchall()
    return [trade_to_out(row) for row in rows]


def execute_trade(conn: sqlite3.Connection, user_id: int, symbol: str, side: str, quantity: float) -> dict:
    with WRITE_LOCK:
        symbol = symbol.upper()
        side = side.lower()
        if side not in {"buy", "sell"}:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Side must be buy or sell")
        watch = conn.execute("SELECT * FROM watchlist_symbols WHERE symbol = ?", (symbol,)).fetchone()
        if not watch:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Unknown symbol")
        account = account_row(conn, user_id)
        quote = latest_quote_map(conn).get(symbol)
        if not quote:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Quote not loaded")
        price = float(quote["price"])
        notional = round(price * quantity, 2)
        holding = conn.execute(
            "SELECT * FROM holdings WHERE account_id = ? AND symbol = ?", (account["id"], symbol)
        ).fetchone()

        if side == "buy":
            if float(account["cash"]) < notional:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Insufficient cash")
            current_qty = float(holding["quantity"]) if holding else 0.0
            current_cost = float(holding["average_cost"]) if holding else 0.0
            next_qty = current_qty + quantity
            next_cost = ((current_qty * current_cost) + notional) / next_qty
            conn.execute(
                "UPDATE portfolio_accounts SET cash = cash - ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (notional, account["id"]),
            )
            conn.execute(
                """
                INSERT INTO holdings (account_id, symbol, quantity, average_cost)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(account_id, symbol) DO UPDATE SET
                    quantity = excluded.quantity,
                    average_cost = excluded.average_cost
                """,
                (account["id"], symbol, next_qty, next_cost),
            )
        else:
            current_qty = float(holding["quantity"]) if holding else 0.0
            if current_qty < quantity:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Insufficient shares")
            next_qty = current_qty - quantity
            conn.execute(
                "UPDATE portfolio_accounts SET cash = cash + ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (notional, account["id"]),
            )
            conn.execute(
                "UPDATE holdings SET quantity = ? WHERE account_id = ? AND symbol = ?",
                (next_qty, account["id"], symbol),
            )
        cursor = conn.execute(
            """
            INSERT INTO trades (account_id, symbol, side, quantity, price, notional)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (account["id"], symbol, side, quantity, price, notional),
        )
        return trade_to_out(conn.execute("SELECT * FROM trades WHERE id = ?", (cursor.lastrowid,)).fetchone())


def pending_actions(conn: sqlite3.Connection, user_id: int) -> list[dict]:
    rows = conn.execute(
        """
        SELECT * FROM assistant_actions
        WHERE user_id = ? AND status = 'pending'
        ORDER BY id DESC
        """,
        (user_id,),
    ).fetchall()
    return [action_to_out(row) for row in rows]


def action_to_out(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "action_type": row["action_type"],
        "symbol": row["symbol"],
        "side": row["side"],
        "quantity": row["quantity"],
        "status": row["status"],
        "rationale": row["rationale"],
        "created_at": row["created_at"],
    }
