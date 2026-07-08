from pydantic import BaseModel, EmailStr, Field


class AuthRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6)
    name: str | None = None


class AuthResponse(BaseModel):
    token: str
    email: str
    name: str


class SettingsOut(BaseModel):
    assistant_auto_trade: bool
    data_provider: str
    starting_cash: float


class SettingsUpdate(BaseModel):
    assistant_auto_trade: bool | None = None
    data_provider: str | None = None


class QuoteOut(BaseModel):
    symbol: str
    name: str
    price: float
    previous_close: float
    change: float
    change_percent: float
    source: str
    updated_at: str
    history: list[float]


class HoldingOut(BaseModel):
    symbol: str
    name: str
    quantity: float
    average_cost: float
    price: float
    market_value: float
    cost_basis: float
    unrealized_pl: float
    unrealized_pl_percent: float
    weight: float


class PortfolioOut(BaseModel):
    cash: float
    initial_cash: float
    holdings_value: float
    total_value: float
    total_pl: float
    total_pl_percent: float
    holdings: list[HoldingOut]


class TradeRequest(BaseModel):
    symbol: str
    side: str
    quantity: float = Field(gt=0)


class WatchlistRequest(BaseModel):
    symbol: str = Field(min_length=1, max_length=8)
    name: str | None = None


class TradeOut(BaseModel):
    id: int
    symbol: str
    side: str
    quantity: float
    price: float
    notional: float
    created_at: str


class WorkstationOut(BaseModel):
    settings: SettingsOut
    quotes: list[QuoteOut]
    portfolio: PortfolioOut
    trades: list[TradeOut]
    pending_actions: list["AssistantActionOut"]


class AssistantRequest(BaseModel):
    message: str


class AssistantActionOut(BaseModel):
    id: int
    action_type: str
    symbol: str | None
    side: str | None
    quantity: float | None
    status: str
    rationale: str
    created_at: str


class AssistantResponse(BaseModel):
    reply: str
    actions: list[AssistantActionOut]
    auto_executed: bool
    workstation: WorkstationOut
