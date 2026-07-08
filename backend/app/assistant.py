import re
import sqlite3

from fastapi import HTTPException, status

from .repository import action_to_out, add_watchlist_symbol, execute_trade, portfolio_out
from .seed import SYMBOL_NAMES


SYMBOL_PATTERN = re.compile(r"\b[A-Z]{1,5}(?:\.[A-Z])?\b", re.I)
QUANTITY_PATTERN = re.compile(r"\b(\d+(?:\.\d+)?)\s*(?:shares?|units?)?\b", re.I)
SYMBOL_STOPWORDS = {
    "ADD",
    "BUY",
    "CAN",
    "DO",
    "FOR",
    "ME",
    "MY",
    "OF",
    "PLEASE",
    "SELL",
    "SHARE",
    "THE",
    "TO",
    "TRACK",
    "WATCH",
}


def candidate_symbol(message: str) -> str | None:
    matches = [match.group(0).upper() for match in SYMBOL_PATTERN.finditer(message)]
    candidates = [symbol for symbol in matches if symbol not in SYMBOL_STOPWORDS]
    if not candidates:
        return None
    known = [symbol for symbol in candidates if symbol in SYMBOL_NAMES]
    return (known or candidates)[-1]


def parse_trade_request(message: str) -> dict | None:
    lowered = message.lower()
    side = None
    if any(word in lowered for word in ["buy", "purchase", "add"]):
        side = "buy"
    if any(word in lowered for word in ["sell", "trim", "reduce"]):
        side = "sell"
    symbol = candidate_symbol(message)
    if not side or not symbol:
        return None
    quantity_match = QUANTITY_PATTERN.search(message)
    quantity = float(quantity_match.group(1)) if quantity_match else 1.0
    return {"side": side, "symbol": symbol, "quantity": quantity}


def parse_watchlist_request(message: str) -> dict | None:
    lowered = message.lower()
    if not any(phrase in lowered for phrase in ["watchlist", "watch list", "track", "ticker"]):
        return None
    if not any(word in lowered for word in ["add", "track", "include"]):
        return None
    symbol = candidate_symbol(message)
    if not symbol:
        return None
    return {"symbol": symbol, "name": SYMBOL_NAMES.get(symbol, symbol)}


def portfolio_summary(conn: sqlite3.Connection, user_id: int) -> str:
    portfolio = portfolio_out(conn, user_id)
    if not portfolio["holdings"]:
        return (
            f"Your portfolio is all cash at ${portfolio['cash']:,.2f}. "
            "You can ask me to propose a buy, such as 'buy 2 shares of NVDA'."
        )
    top = sorted(portfolio["holdings"], key=lambda item: item["market_value"], reverse=True)[:3]
    top_text = ", ".join(f"{item['symbol']} {item['weight']:.1f}%" for item in top)
    return (
        f"Portfolio value is ${portfolio['total_value']:,.2f}, cash is ${portfolio['cash']:,.2f}, "
        f"and total P&L is ${portfolio['total_pl']:,.2f} ({portfolio['total_pl_percent']:.2f}%). "
        f"Largest weights: {top_text}."
    )


def create_action(
    conn: sqlite3.Connection,
    user_id: int,
    action: dict,
    rationale: str,
    action_type: str = "trade",
) -> dict:
    cursor = conn.execute(
        """
        INSERT INTO assistant_actions (user_id, action_type, symbol, side, quantity, rationale)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (user_id, action_type, action["symbol"], action.get("side"), action.get("quantity"), rationale),
    )
    row = conn.execute("SELECT * FROM assistant_actions WHERE id = ?", (cursor.lastrowid,)).fetchone()
    return action_to_out(row)


def mark_action(conn: sqlite3.Connection, user_id: int, action_id: int, status_value: str) -> sqlite3.Row:
    row = conn.execute(
        "SELECT * FROM assistant_actions WHERE id = ? AND user_id = ?", (action_id, user_id)
    ).fetchone()
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assistant action not found")
    if row["status"] != "pending":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Action is not pending")
    conn.execute(
        """
        UPDATE assistant_actions
        SET status = ?, updated_at = CURRENT_TIMESTAMP
        WHERE id = ? AND user_id = ?
        """,
        (status_value, action_id, user_id),
    )
    return row


def confirm_action(conn: sqlite3.Connection, user_id: int, action_id: int) -> dict:
    row = mark_action(conn, user_id, action_id, "applied")
    if row["action_type"] == "trade":
        execute_trade(conn, user_id, row["symbol"], row["side"], float(row["quantity"]))
    if row["action_type"] == "watchlist_add":
        add_watchlist_symbol(conn, row["symbol"])
    updated = conn.execute("SELECT * FROM assistant_actions WHERE id = ?", (action_id,)).fetchone()
    return action_to_out(updated)


def reject_action(conn: sqlite3.Connection, user_id: int, action_id: int) -> dict:
    mark_action(conn, user_id, action_id, "rejected")
    updated = conn.execute("SELECT * FROM assistant_actions WHERE id = ?", (action_id,)).fetchone()
    return action_to_out(updated)


def assistant_reply(conn: sqlite3.Connection, user_id: int, message: str, auto_trade: bool) -> tuple[str, list[dict], bool]:
    watchlist_action = parse_watchlist_request(message)
    if watchlist_action:
        rationale = f"User asked to add {watchlist_action['symbol']} to the watchlist."
        action = create_action(conn, user_id, watchlist_action, rationale, "watchlist_add")
        if auto_trade:
            confirm_action(conn, user_id, int(action["id"]))
            return f"Auto-execution is enabled. I added {watchlist_action['symbol']} to the watchlist.", [], True
        return f"I prepared a watchlist update for {watchlist_action['symbol']}. Confirm it before I apply it.", [action], False

    trade = parse_trade_request(message)
    if trade:
        rationale = (
            f"User asked to {trade['side']} {trade['quantity']:g} share(s) of {trade['symbol']}. "
            "This is simulated and should be reviewed before execution."
        )
        action = create_action(conn, user_id, trade, rationale)
        if auto_trade:
            confirm_action(conn, user_id, int(action["id"]))
            return (
                f"Auto-trade is enabled. I executed the simulated {trade['side']} for "
                f"{trade['quantity']:g} {trade['symbol']} share(s).",
                [],
                True,
            )
        return (
            f"I prepared a simulated {trade['side']} order for {trade['quantity']:g} "
            f"{trade['symbol']} share(s). Confirm it before I execute.",
            [action],
            False,
        )
    if any(word in message.lower() for word in ["summary", "summarize", "portfolio", "allocation"]):
        return portfolio_summary(conn, user_id), [], False
    return (
        "I can summarize your portfolio, prepare simulated buy/sell orders, or add tickers to the watchlist. "
        "Example: 'buy 2 shares of NVDA', 'add SPY to the watchlist', or 'summarize my allocation'.",
        [],
        False,
    )
