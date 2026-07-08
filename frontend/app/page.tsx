"use client";

import {
  Activity,
  Bot,
  Check,
  Loader2,
  LogOut,
  Plus,
  RefreshCw,
  Settings as SettingsIcon,
  ShieldCheck,
  TrendingDown,
  TrendingUp,
  X
} from "lucide-react";
import { FormEvent, useEffect, useMemo, useRef, useState } from "react";
import {
  createWatchlistSymbol,
  confirmAction,
  createTrade,
  fetchWorkstation,
  login,
  rejectAction,
  sendAssistant,
  signup,
  updateSettings,
  workstationStreamUrl
} from "./api";
import type { AssistantAction, AuthResponse, Quote, Workstation } from "./types";

const TOKEN_KEY = "finally-token";
const USER_KEY = "finally-user";

function money(value: number) {
  return new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" }).format(value);
}

function number(value: number) {
  return new Intl.NumberFormat("en-US", { maximumFractionDigits: 4 }).format(value);
}

export default function App() {
  const [token, setToken] = useState<string | null>(null);
  const [user, setUser] = useState<{ email: string; name: string } | null>(null);
  const [authMode, setAuthMode] = useState<"login" | "signup">("login");
  const [workstation, setWorkstation] = useState<Workstation | null>(null);
  const [selectedSymbol, setSelectedSymbol] = useState("AAPL");
  const [notice, setNotice] = useState("");
  const [authError, setAuthError] = useState("");
  const [loading, setLoading] = useState(false);
  const [priceFlashes, setPriceFlashes] = useState<Record<string, "up" | "down">>({});
  const lastPrices = useRef<Record<string, number>>({});

  useEffect(() => {
    const storedToken = window.localStorage.getItem(TOKEN_KEY);
    const storedUser = window.localStorage.getItem(USER_KEY);
    if (storedToken && storedUser) {
      setToken(storedToken);
      setUser(JSON.parse(storedUser));
    }
  }, []);

  useEffect(() => {
    if (!token) return;
    void refresh(token);
  }, [token]);

  useEffect(() => {
    if (!token) return;
    const stream = new EventSource(workstationStreamUrl(token));
    stream.addEventListener("workstation", (event) => {
      const next = JSON.parse((event as MessageEvent).data) as Workstation;
      const flashes: Record<string, "up" | "down"> = {};
      for (const quote of next.quotes) {
        const previous = lastPrices.current[quote.symbol];
        if (previous !== undefined && quote.price !== previous) {
          flashes[quote.symbol] = quote.price > previous ? "up" : "down";
        }
        lastPrices.current[quote.symbol] = quote.price;
      }
      setPriceFlashes(flashes);
      setWorkstation(next);
      setSelectedSymbol((current) => next.quotes.find((quote) => quote.symbol === current)?.symbol ?? next.quotes[0]?.symbol ?? "AAPL");
    });
    stream.onerror = () => {
      setNotice("Live stream disconnected; manual refresh is still available.");
    };
    return () => stream.close();
  }, [token]);

  async function refresh(authToken = token) {
    if (!authToken) return;
    setLoading(true);
    try {
      const next = await fetchWorkstation(authToken);
      setWorkstation(next);
      lastPrices.current = Object.fromEntries(next.quotes.map((quote) => [quote.symbol, quote.price]));
      setSelectedSymbol((current) => next.quotes.find((quote) => quote.symbol === current)?.symbol ?? next.quotes[0]?.symbol ?? "AAPL");
    } catch (error) {
      setNotice(error instanceof Error ? error.message : "Could not load workstation.");
    } finally {
      setLoading(false);
    }
  }

  function persistAuth(payload: AuthResponse) {
    const nextUser = { email: payload.email, name: payload.name };
    window.localStorage.setItem(TOKEN_KEY, payload.token);
    window.localStorage.setItem(USER_KEY, JSON.stringify(nextUser));
    setToken(payload.token);
    setUser(nextUser);
  }

  async function handleAuth(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setAuthError("");
    setLoading(true);
    const form = new FormData(event.currentTarget);
    const email = String(form.get("email") ?? "");
    const password = String(form.get("password") ?? "");
    const name = String(form.get("name") ?? "");
    try {
      const payload =
        authMode === "login" ? await login(email, password) : await signup(name, email, password);
      persistAuth(payload);
    } catch (error) {
      setAuthError(error instanceof Error ? error.message : "Authentication failed.");
    } finally {
      setLoading(false);
    }
  }

  function signOut() {
    window.localStorage.removeItem(TOKEN_KEY);
    window.localStorage.removeItem(USER_KEY);
    setToken(null);
    setUser(null);
    setWorkstation(null);
  }

  async function handleTrade(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!token) return;
    const form = new FormData(event.currentTarget);
    const side = String(form.get("side") ?? "buy");
    const symbol = String(form.get("symbol") ?? selectedSymbol);
    const quantity = Number(form.get("quantity") ?? 0);
    setLoading(true);
    try {
      await createTrade(token, symbol, side, quantity);
      await refresh();
      setNotice(`${side === "buy" ? "Bought" : "Sold"} ${number(quantity)} ${symbol}.`);
    } catch (error) {
      setNotice(error instanceof Error ? error.message : "Trade failed.");
    } finally {
      setLoading(false);
    }
  }

  async function handleAddWatchlist(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!token) return;
    const formElement = event.currentTarget;
    const form = new FormData(formElement);
    const symbol = String(form.get("symbol") ?? "").trim().toUpperCase();
    if (!symbol) return;
    setLoading(true);
    try {
      await createWatchlistSymbol(token, symbol);
      await refresh();
      setSelectedSymbol(symbol);
      setNotice(`${symbol} added to the watchlist.`);
      formElement.reset();
    } catch (error) {
      setNotice(error instanceof Error ? error.message : "Could not add ticker.");
    } finally {
      setLoading(false);
    }
  }

  async function handleSettings(autoTrade: boolean, provider?: string) {
    if (!token || !workstation) return;
    try {
      const settings = await updateSettings(token, {
        assistant_auto_trade: autoTrade,
        data_provider: provider ?? workstation.settings.data_provider
      });
      setWorkstation({ ...workstation, settings });
      setNotice("Settings saved.");
    } catch (error) {
      setNotice(error instanceof Error ? error.message : "Could not save settings.");
    }
  }

  async function handleAssistant(message: string) {
    if (!token) return;
    setLoading(true);
    try {
      const response = await sendAssistant(token, message);
      setWorkstation(response.workstation);
      setNotice(response.reply);
    } catch (error) {
      setNotice(error instanceof Error ? error.message : "Assistant failed.");
    } finally {
      setLoading(false);
    }
  }

  async function handleAction(action: AssistantAction, accept: boolean) {
    if (!token) return;
    setLoading(true);
    try {
      if (accept) await confirmAction(token, action.id);
      else await rejectAction(token, action.id);
      await refresh();
      setNotice(accept ? "Assistant action executed." : "Assistant action rejected.");
    } catch (error) {
      setNotice(error instanceof Error ? error.message : "Could not update action.");
    } finally {
      setLoading(false);
    }
  }

  if (!token || !user) {
    return (
      <main className="auth-shell">
        <section className="auth-panel">
          <div className="brand">
            <div className="brand-mark">
              <Activity size={24} />
            </div>
            <div>
              <h1>FiNALLY</h1>
              <p>AI-assisted simulated trading workstation.</p>
            </div>
          </div>
          <form onSubmit={handleAuth} className="auth-form">
            {authMode === "signup" && (
              <label>
                Name
                <input name="name" placeholder="Alex Trader" />
              </label>
            )}
            <label>
              Email
              <input name="email" type="email" defaultValue="demo@example.com" required />
            </label>
            <label>
              Password
              <input name="password" type="password" defaultValue="password" minLength={6} required />
            </label>
            {authError && <p className="error">{authError}</p>}
            <button type="submit" className="primary-button" disabled={loading}>
              {loading && <Loader2 className="spin" size={16} />}
              {authMode === "login" ? "Sign In" : "Create Account"}
            </button>
          </form>
          <button className="text-button" onClick={() => setAuthMode(authMode === "login" ? "signup" : "login")}>
            {authMode === "login" ? "Need an account?" : "Already have an account?"}
          </button>
        </section>
      </main>
    );
  }

  const selectedQuote = workstation?.quotes.find((quote) => quote.symbol === selectedSymbol) ?? workstation?.quotes[0];

  return (
    <main className="terminal-shell">
      <header className="topbar">
        <div className="brand compact">
          <div className="brand-mark">
            <Activity size={20} />
          </div>
          <div>
            <h1>FiNALLY</h1>
            <p>{user.name}</p>
          </div>
        </div>
        <div className="topbar-actions">
          <span className="risk-note"><ShieldCheck size={14} /> Simulated trading only</span>
          <span className="stream-note"><Activity size={14} /> Live SSE</span>
          {loading && <Loader2 className="spin" size={18} />}
          <button className="icon-button" onClick={() => void refresh()} title="Refresh quotes">
            <RefreshCw size={18} />
          </button>
          <button className="icon-button" onClick={signOut} title="Sign out">
            <LogOut size={18} />
          </button>
        </div>
      </header>

      {notice && <div className="notice">{notice}</div>}

      {workstation ? (
        <div className="dashboard-grid">
          <div className="main-workspace">
            <PortfolioPanel workstation={workstation} />
            <div className="market-row">
              <ChartPanel quote={selectedQuote} />
              <TradePanel quotes={workstation.quotes} selected={selectedSymbol} onTrade={handleTrade} />
            </div>
            <div className="analytics-row">
              <HeatmapPanel workstation={workstation} />
              <PnlChart workstation={workstation} />
            </div>
          </div>
          <aside className="side-rail" aria-label="Trading assistant and market lists">
            <AssistantPanel
              workstation={workstation}
              onSend={handleAssistant}
              onAction={handleAction}
              onSettings={handleSettings}
            />
            <WatchlistPanel
              quotes={workstation.quotes}
              selected={selectedSymbol}
              flashes={priceFlashes}
              onSelect={setSelectedSymbol}
              onAdd={handleAddWatchlist}
            />
            <TradesPanel workstation={workstation} />
          </aside>
        </div>
      ) : (
        <section className="empty-panel">
          <Loader2 className="spin" />
          Loading workstation
        </section>
      )}
    </main>
  );
}

function PortfolioPanel({ workstation }: { workstation: Workstation }) {
  const portfolio = workstation.portfolio;
  return (
    <section className="panel portfolio-panel">
      <div className="panel-title">
        <span>Portfolio</span>
        <span className={portfolio.total_pl >= 0 ? "positive" : "negative"}>
          {portfolio.total_pl >= 0 ? <TrendingUp size={16} /> : <TrendingDown size={16} />}
          {portfolio.total_pl_percent.toFixed(2)}%
        </span>
      </div>
      <div className="metric-grid">
        <Metric label="Total Value" value={money(portfolio.total_value)} />
        <Metric label="Cash" value={money(portfolio.cash)} />
        <Metric label="Holdings" value={money(portfolio.holdings_value)} />
        <Metric label="P&L" value={money(portfolio.total_pl)} tone={portfolio.total_pl >= 0 ? "positive" : "negative"} />
      </div>
    </section>
  );
}

function Metric({ label, value, tone }: { label: string; value: string; tone?: string }) {
  return (
    <div className="metric">
      <span>{label}</span>
      <strong className={tone}>{value}</strong>
    </div>
  );
}

function WatchlistPanel({
  quotes,
  selected,
  flashes,
  onSelect,
  onAdd
}: {
  quotes: Quote[];
  selected: string;
  flashes: Record<string, "up" | "down">;
  onSelect: (symbol: string) => void;
  onAdd: (event: FormEvent<HTMLFormElement>) => void;
}) {
  return (
    <section className="panel watchlist-panel">
      <div className="panel-title">Watchlist</div>
      <form className="watchlist-form" onSubmit={onAdd}>
        <input name="symbol" placeholder="Add ticker" maxLength={8} />
        <button className="icon-button" type="submit" title="Add ticker"><Plus size={16} /></button>
      </form>
      <div className="quote-list">
        {quotes.map((quote) => (
          <button
            key={quote.symbol}
            className={`quote-row ${selected === quote.symbol ? "active" : ""} ${flashes[quote.symbol] ? `flash-${flashes[quote.symbol]}` : ""}`}
            onClick={() => onSelect(quote.symbol)}
          >
            <span>
              <strong>{quote.symbol}</strong>
              <small>{quote.name}</small>
            </span>
            <span className="quote-price">
              {money(quote.price)}
              <em className={quote.change >= 0 ? "positive" : "negative"}>{quote.change_percent.toFixed(2)}%</em>
            </span>
          </button>
        ))}
      </div>
    </section>
  );
}

function ChartPanel({ quote }: { quote?: Quote }) {
  if (!quote) return null;
  const min = Math.min(...quote.history);
  const max = Math.max(...quote.history);
  const points = quote.history
    .map((value, index) => {
      const x = (index / Math.max(quote.history.length - 1, 1)) * 100;
      const y = 42 - ((value - min) / Math.max(max - min, 1)) * 34;
      return `${x},${y}`;
    })
    .join(" ");
  return (
    <section className="panel chart-panel">
      <div className="panel-title">
        <span>{quote.symbol} Price</span>
        <span className="source-pill">{quote.source}</span>
      </div>
      <div className="price-line">
        <strong>{money(quote.price)}</strong>
        <span className={quote.change >= 0 ? "positive" : "negative"}>{money(quote.change)} / {quote.change_percent.toFixed(2)}%</span>
      </div>
      <svg viewBox="0 0 100 48" preserveAspectRatio="none" className="sparkline">
        <polyline points={points} />
      </svg>
    </section>
  );
}

function PnlChart({ workstation }: { workstation: Workstation }) {
  const values = useMemo(() => {
    const quotes = new Map(workstation.quotes.map((quote) => [quote.symbol, quote]));
    const length = Math.max(...workstation.quotes.map((quote) => quote.history.length), 1);
    return Array.from({ length }, (_item, index) => {
      const holdingsValue = workstation.portfolio.holdings.reduce((sum, holding) => {
        const quote = quotes.get(holding.symbol);
        const price = quote?.history[index] ?? holding.price;
        return sum + holding.quantity * price;
      }, 0);
      return workstation.portfolio.cash + holdingsValue - workstation.portfolio.initial_cash;
    });
  }, [workstation]);
  const min = Math.min(...values, 0);
  const max = Math.max(...values, 1);
  const points = values
    .map((value, index) => {
      const x = (index / Math.max(values.length - 1, 1)) * 100;
      const y = 42 - ((value - min) / Math.max(max - min, 1)) * 34;
      return `${x},${y}`;
    })
    .join(" ");
  return (
    <section className="panel pnl-panel">
      <div className="panel-title">
        <span>Portfolio P&L</span>
        <span className={workstation.portfolio.total_pl >= 0 ? "positive" : "negative"}>
          {money(workstation.portfolio.total_pl)}
        </span>
      </div>
      <svg viewBox="0 0 100 48" preserveAspectRatio="none" className="sparkline pnl-line">
        <polyline points={points} />
      </svg>
    </section>
  );
}

function TradePanel({ quotes, selected, onTrade }: { quotes: Quote[]; selected: string; onTrade: (event: FormEvent<HTMLFormElement>) => void }) {
  return (
    <section className="panel trade-panel">
      <div className="panel-title">Trade Ticket</div>
      <form onSubmit={onTrade} className="trade-form">
        <select name="symbol" defaultValue={selected}>
          {quotes.map((quote) => (
            <option key={quote.symbol} value={quote.symbol}>{quote.symbol}</option>
          ))}
        </select>
        <div className="side-toggle">
          <label><input type="radio" name="side" value="buy" defaultChecked /> Buy</label>
          <label><input type="radio" name="side" value="sell" /> Sell</label>
        </div>
        <input name="quantity" type="number" min="0.01" step="0.01" defaultValue="1" />
        <button className="primary-button" type="submit">Preview & Execute</button>
      </form>
    </section>
  );
}

function HeatmapPanel({ workstation }: { workstation: Workstation }) {
  const holdings = workstation.portfolio.holdings;
  return (
    <section className="panel heatmap-panel">
      <div className="panel-title">Portfolio Heat Map</div>
      <div className="heatmap">
        {holdings.length === 0 && <div className="empty-copy">No holdings yet.</div>}
        {holdings.map((holding) => (
          <div
            key={holding.symbol}
            className={`heat-tile ${holding.unrealized_pl >= 0 ? "gain" : "loss"}`}
            style={{ flexGrow: Math.max(holding.market_value, 1) }}
          >
            <strong>{holding.symbol}</strong>
            <span>{holding.weight.toFixed(1)}%</span>
            <small>{money(holding.unrealized_pl)}</small>
          </div>
        ))}
      </div>
    </section>
  );
}

function AssistantPanel({
  workstation,
  onSend,
  onAction,
  onSettings
}: {
  workstation: Workstation;
  onSend: (message: string) => Promise<void>;
  onAction: (action: AssistantAction, accept: boolean) => Promise<void>;
  onSettings: (autoTrade: boolean, provider?: string) => Promise<void>;
}) {
  const [message, setMessage] = useState("");
  const pending = workstation.pending_actions;
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const next = message.trim();
    if (!next) return;
    setMessage("");
    await onSend(next);
  }
  return (
    <section className="panel assistant-panel">
      <div className="panel-title">
        <span><Bot size={16} /> Assistant</span>
        <span><SettingsIcon size={15} /> Settings</span>
      </div>
      <div className="settings-row">
        <label>
          <input
            type="checkbox"
            checked={workstation.settings.assistant_auto_trade}
            onChange={(event) => void onSettings(event.target.checked)}
          />
          Auto-execute assistant trades
        </label>
        <select
          value={workstation.settings.data_provider}
          onChange={(event) => void onSettings(workstation.settings.assistant_auto_trade, event.target.value)}
        >
          <option value="auto">auto</option>
          <option value="polygon">polygon</option>
          <option value="massive">massive</option>
          <option value="stooq">stooq</option>
          <option value="simulated">simulated</option>
        </select>
      </div>
      <form onSubmit={submit} className="assistant-form">
        <input value={message} onChange={(event) => setMessage(event.target.value)} placeholder="Summarize, rebalance, buy 1 NVDA, add SPY..." />
        <button className="icon-button" type="submit" title="Send"><Check size={16} /></button>
      </form>
      <div className="pending-list">
        {pending.length === 0 && <p className="muted">No pending assistant actions.</p>}
        {pending.map((action) => (
          <div className="pending-action" key={action.id}>
            <span>
              {action.action_type === "watchlist_add"
                ? `ADD ${action.symbol}`
                : `${action.side} ${action.quantity} ${action.symbol}`}
            </span>
            <small>{action.rationale}</small>
            <div>
              <button className="icon-button confirm" onClick={() => void onAction(action, true)} title="Confirm"><Check size={15} /></button>
              <button className="icon-button danger" onClick={() => void onAction(action, false)} title="Reject"><X size={15} /></button>
            </div>
          </div>
        ))}
      </div>
    </section>
  );
}

function TradesPanel({ workstation }: { workstation: Workstation }) {
  return (
    <section className="panel trades-panel">
      <div className="panel-title">Recent Trades</div>
      <div className="trade-list">
        {workstation.trades.length === 0 && <p className="muted">No trades yet.</p>}
        {workstation.trades.map((trade) => (
          <div className="trade-row" key={trade.id}>
            <span className={trade.side === "buy" ? "positive" : "negative"}>{trade.side.toUpperCase()}</span>
            <strong>{trade.symbol}</strong>
            <span>{number(trade.quantity)} @ {money(trade.price)}</span>
            <em>{money(trade.notional)}</em>
          </div>
        ))}
      </div>
    </section>
  );
}
