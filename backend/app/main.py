import asyncio
import json
import sqlite3

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from .assistant import assistant_reply, confirm_action, reject_action
from .config import get_settings
from .database import db_session, init_db
from .repository import (
    account_row,
    add_watchlist_symbol,
    execute_trade,
    get_settings_row,
    list_trades,
    pending_actions,
    portfolio_out,
    refresh_quotes,
    settings_out,
    update_settings,
    user_by_email,
    watchlist,
    WRITE_LOCK,
)
from .schemas import (
    AssistantActionOut,
    AssistantRequest,
    AssistantResponse,
    AuthRequest,
    AuthResponse,
    PortfolioOut,
    QuoteOut,
    SettingsOut,
    SettingsUpdate,
    TradeOut,
    TradeRequest,
    WatchlistRequest,
    WorkstationOut,
)
from .market_data import quote_for
from .security import create_token, decode_token, get_current_user_id, hash_password, verify_password
from .seed import ensure_user_defaults

app = FastAPI(title="FiNALLY Trader API", version="0.1.0")
API_WRITE_LOCK = asyncio.Lock()

settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup() -> None:
    init_db()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/auth/signup", response_model=AuthResponse)
def signup(payload: AuthRequest) -> AuthResponse:
    with db_session() as conn:
        if user_by_email(conn, payload.email):
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")
        name = payload.name or payload.email.split("@")[0]
        try:
            conn.execute(
                "INSERT INTO users (email, name, password_hash) VALUES (?, ?, ?)",
                (payload.email, name, hash_password(payload.password)),
            )
        except sqlite3.IntegrityError as exc:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered") from exc
        user = user_by_email(conn, payload.email)
        assert user is not None
        ensure_user_defaults(conn, int(user["id"]))
        return AuthResponse(token=create_token(user["id"], user["email"]), email=user["email"], name=user["name"])


@app.post("/api/auth/login", response_model=AuthResponse)
def login(payload: AuthRequest) -> AuthResponse:
    with db_session() as conn:
        user = user_by_email(conn, payload.email)
        if not user or not verify_password(payload.password, user["password_hash"]):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
        ensure_user_defaults(conn, int(user["id"]))
        return AuthResponse(token=create_token(user["id"], user["email"]), email=user["email"], name=user["name"])


async def workstation_payload(conn, user_id: int) -> dict:
    user_settings = settings_out(get_settings_row(conn, user_id))
    quotes = await refresh_quotes(conn, user_settings["data_provider"])
    return {
        "settings": user_settings,
        "quotes": quotes,
        "portfolio": portfolio_out(conn, user_id),
        "trades": list_trades(conn, user_id),
        "pending_actions": pending_actions(conn, user_id),
    }


async def stream_payload(user_id: int) -> dict:
    with db_session() as conn:
        user_settings = settings_out(get_settings_row(conn, user_id))
        rows = [
            {"symbol": row["symbol"], "name": row["name"]}
            for row in watchlist(conn)
        ]
    quotes = []
    for row in rows:
        quote = await quote_for(row["symbol"], row["name"], user_settings["data_provider"])
        change = quote["price"] - quote["previous_close"]
        quote["change"] = round(change, 2)
        quote["change_percent"] = round(change / quote["previous_close"] * 100, 2)
        quotes.append(quote)
    with db_session() as conn:
        return {
            "settings": user_settings,
            "quotes": quotes,
            "portfolio": portfolio_out(conn, user_id),
            "trades": list_trades(conn, user_id),
            "pending_actions": pending_actions(conn, user_id),
        }


@app.get("/api/workstation", response_model=WorkstationOut)
async def workstation(user_id: int = Depends(get_current_user_id)) -> dict:
    with db_session() as conn:
        account_row(conn, user_id)
        return await workstation_payload(conn, user_id)


@app.get("/api/workstation/stream")
async def workstation_stream(token: str) -> StreamingResponse:
    user_id = int(decode_token(token)["sub"])

    async def events():
        while True:
            payload = await stream_payload(user_id)
            yield f"event: workstation\ndata: {json.dumps(payload)}\n\n"
            await asyncio.sleep(3)

    return StreamingResponse(events(), media_type="text/event-stream")


@app.get("/api/quotes", response_model=list[QuoteOut])
async def quotes(user_id: int = Depends(get_current_user_id)) -> list[dict]:
    with db_session() as conn:
        user_settings = settings_out(get_settings_row(conn, user_id))
        return await refresh_quotes(conn, user_settings["data_provider"])


@app.get("/api/settings", response_model=SettingsOut)
def read_settings(user_id: int = Depends(get_current_user_id)) -> dict:
    with db_session() as conn:
        return settings_out(get_settings_row(conn, user_id))


@app.patch("/api/settings", response_model=SettingsOut)
def patch_settings(payload: SettingsUpdate, user_id: int = Depends(get_current_user_id)) -> dict:
    with db_session() as conn:
        return update_settings(conn, user_id, payload.assistant_auto_trade, payload.data_provider)


@app.get("/api/portfolio", response_model=PortfolioOut)
def portfolio(user_id: int = Depends(get_current_user_id)) -> dict:
    with db_session() as conn:
        return portfolio_out(conn, user_id)


@app.get("/api/trades", response_model=list[TradeOut])
def trades(user_id: int = Depends(get_current_user_id)) -> list[dict]:
    with db_session() as conn:
        return list_trades(conn, user_id)


@app.post("/api/trades", response_model=TradeOut)
async def create_trade(payload: TradeRequest, user_id: int = Depends(get_current_user_id)) -> dict:
    async with API_WRITE_LOCK:
        with db_session() as conn:
            user_settings = settings_out(get_settings_row(conn, user_id))
            await refresh_quotes(conn, user_settings["data_provider"])
            return execute_trade(conn, user_id, payload.symbol, payload.side, payload.quantity)


@app.post("/api/watchlist")
async def add_watchlist(payload: WatchlistRequest, user_id: int = Depends(get_current_user_id)) -> dict:
    async with API_WRITE_LOCK:
        with db_session() as conn:
            get_settings_row(conn, user_id)
            row = add_watchlist_symbol(conn, payload.symbol, payload.name)
            user_settings = settings_out(get_settings_row(conn, user_id))
            await refresh_quotes(conn, user_settings["data_provider"])
            return row


@app.post("/api/assistant", response_model=AssistantResponse)
async def assistant(payload: AssistantRequest, user_id: int = Depends(get_current_user_id)) -> dict:
    async with API_WRITE_LOCK:
        with db_session() as conn:
            user_settings = settings_out(get_settings_row(conn, user_id))
            await refresh_quotes(conn, user_settings["data_provider"])
            conn.execute(
                "INSERT INTO assistant_messages (user_id, role, content) VALUES (?, 'user', ?)",
                (user_id, payload.message),
            )
            reply, actions, auto_executed = await assistant_reply(
                conn, user_id, payload.message, user_settings["assistant_auto_trade"]
            )
            conn.execute(
                "INSERT INTO assistant_messages (user_id, role, content) VALUES (?, 'assistant', ?)",
                (user_id, reply),
            )
            return {
                "reply": reply,
                "actions": actions,
                "auto_executed": auto_executed,
                "workstation": await workstation_payload(conn, user_id),
            }


@app.post("/api/assistant/actions/{action_id}/confirm", response_model=AssistantActionOut)
async def confirm_assistant_action(action_id: int, user_id: int = Depends(get_current_user_id)) -> dict:
    async with API_WRITE_LOCK:
        with db_session() as conn:
            user_settings = settings_out(get_settings_row(conn, user_id))
            await refresh_quotes(conn, user_settings["data_provider"])
            return confirm_action(conn, user_id, action_id)


@app.delete("/api/assistant/actions/{action_id}", response_model=AssistantActionOut)
def reject_assistant_action(action_id: int, user_id: int = Depends(get_current_user_id)) -> dict:
    with WRITE_LOCK:
        with db_session() as conn:
            return reject_action(conn, user_id, action_id)
