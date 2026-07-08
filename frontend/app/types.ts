export type AuthResponse = {
  token: string;
  email: string;
  name: string;
};

export type Settings = {
  assistant_auto_trade: boolean;
  data_provider: string;
  starting_cash: number;
};

export type Quote = {
  symbol: string;
  name: string;
  price: number;
  previous_close: number;
  change: number;
  change_percent: number;
  source: string;
  updated_at: string;
  history: number[];
};

export type Holding = {
  symbol: string;
  name: string;
  quantity: number;
  average_cost: number;
  price: number;
  market_value: number;
  cost_basis: number;
  unrealized_pl: number;
  unrealized_pl_percent: number;
  weight: number;
};

export type Portfolio = {
  cash: number;
  initial_cash: number;
  holdings_value: number;
  total_value: number;
  total_pl: number;
  total_pl_percent: number;
  holdings: Holding[];
};

export type Trade = {
  id: number;
  symbol: string;
  side: "buy" | "sell";
  quantity: number;
  price: number;
  notional: number;
  created_at: string;
};

export type AssistantAction = {
  id: number;
  action_type: string;
  symbol: string | null;
  side: string | null;
  quantity: number | null;
  status: string;
  rationale: string;
  created_at: string;
};

export type Workstation = {
  settings: Settings;
  quotes: Quote[];
  portfolio: Portfolio;
  trades: Trade[];
  pending_actions: AssistantAction[];
};

export type AssistantResponse = {
  reply: string;
  actions: AssistantAction[];
  auto_executed: boolean;
  workstation: Workstation;
};
