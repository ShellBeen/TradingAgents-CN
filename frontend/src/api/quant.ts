import { ApiClient } from './request'

export type StrategyType = 'ma_cross' | 'rsi_reversion' | 'volume_boll_kdj_macd'
export type StrategyStatus = 'draft' | 'active' | 'archived'

export interface StrategyRiskSettings {
  initial_cash: number
  commission_bps: number
  slippage_bps: number
  max_position: number
}

export interface QuantTemplateParameter {
  name: string
  type: 'int' | 'float' | string
  min?: number
  max?: number
  default: number
  description: string
}

export interface QuantTemplate {
  key: StrategyType
  display_name: string
  description: string
  market: string
  frequency: string
  defaults: Record<string, number>
  parameters: QuantTemplateParameter[]
}

export interface QuantStrategy {
  id: string
  user_id?: string
  name: string
  description?: string | null
  strategy_type: StrategyType
  market: string
  rebalance_frequency: string
  params: Record<string, number>
  risk: StrategyRiskSettings
  status: StrategyStatus
  tags: string[]
  created_at: string
  updated_at: string
}

export interface QuantStrategyPayload {
  name: string
  description?: string | null
  strategy_type: StrategyType
  market: string
  rebalance_frequency: string
  params: Record<string, number>
  risk: StrategyRiskSettings
  status: StrategyStatus
  tags: string[]
}

export interface QuantBacktestTrade {
  date: string
  side: 'buy' | 'sell'
  price: number
  position_before: number
  position_after: number
  round_trip_pnl_pct?: number
  holding_days?: number
}

export interface QuantEquityPoint {
  date: string
  close: number
  signal: number
  position: number
  equity: number
  drawdown: number
}

export interface QuantBacktestMetrics {
  initial_cash: number
  final_equity: number
  total_return: number
  annualized_return: number
  annualized_volatility: number
  sharpe_ratio: number
  max_drawdown: number
  buy_hold_return: number
  alpha_vs_buy_hold: number
  trade_count: number
  round_trip_count: number
  win_rate?: number | null
  exposure_ratio: number
  best_day: number
  worst_day: number
  benchmark_volatility: number
}

export interface QuantBacktestResult {
  id?: string
  user_id?: string
  strategy_id?: string | null
  strategy_name?: string | null
  strategy_snapshot: {
    strategy_type: StrategyType
    market: string
    params: Record<string, number>
    risk: StrategyRiskSettings
  }
  symbol: string
  market: string
  start_date: string
  end_date: string
  engine_version: string
  strategy_type: StrategyType
  summary: string
  metrics: QuantBacktestMetrics
  trades: QuantBacktestTrade[]
  equity_curve: QuantEquityPoint[]
  created_at?: string
}

export interface QuantBacktestPayload {
  strategy_id?: string
  strategy_type?: StrategyType
  symbol: string
  market: string
  start_date: string
  end_date: string
  params: Record<string, number>
  risk?: StrategyRiskSettings
  save_result?: boolean
}

export interface QuantPaperPreview {
  symbol: string
  market: string
  strategy_type?: StrategyType
  strategy_id?: string | null
  backtest_id: string
  strategy_name?: string | null
  source_type: string
  signal: number
  signal_date: string
  latest_price: number
  action: 'buy' | 'sell' | 'hold'
  quantity: number
  lot_size: number
  current_quantity: number
  available_quantity: number
  available_cash: number
  total_equity: number
  target_position_ratio: number
  current_position_ratio: number
  target_quantity: number
  estimated_amount: number
  can_apply: boolean
  rationale: string
}

export type QuantPaperSignalStatus = 'pending' | 'applied' | 'no_action'

export interface QuantPaperSignal extends QuantPaperPreview {
  id: string
  user_id?: string
  status: QuantPaperSignalStatus
  created_at: string
  updated_at: string
  applied_at?: string
  applied_side?: 'buy' | 'sell'
  applied_quantity?: number
  applied_price?: number
  applied_amount?: number
  applied_commission?: number
  paper_order_id?: string
  paper_trade_id?: string
}

export const quantApi = {
  listTemplates() {
    return ApiClient.get<QuantTemplate[]>('/api/quant/templates')
  },
  listStrategies() {
    return ApiClient.get<QuantStrategy[]>('/api/quant/strategies')
  },
  createStrategy(payload: QuantStrategyPayload) {
    return ApiClient.post<QuantStrategy>('/api/quant/strategies', payload, { showLoading: true })
  },
  updateStrategy(strategyId: string, payload: Partial<QuantStrategyPayload>) {
    return ApiClient.put<QuantStrategy>(`/api/quant/strategies/${strategyId}`, payload, { showLoading: true })
  },
  deleteStrategy(strategyId: string) {
    return ApiClient.delete<{ id: string }>(`/api/quant/strategies/${strategyId}`, { showLoading: true })
  },
  runBacktest(payload: QuantBacktestPayload) {
    return ApiClient.post<QuantBacktestResult>('/api/quant/backtests/run', payload, {
      showLoading: true,
      timeout: 120000
    })
  },
  listBacktests(limit = 20) {
    return ApiClient.get<QuantBacktestResult[]>('/api/quant/backtests', { limit })
  },
  getBacktest(backtestId: string) {
    return ApiClient.get<QuantBacktestResult>(`/api/quant/backtests/${backtestId}`)
  },
  getPaperPreview(backtestId: string) {
    return ApiClient.get<QuantPaperPreview>(`/api/quant/backtests/${backtestId}/paper-preview`)
  },
  createPaperSignal(backtestId: string) {
    return ApiClient.post<QuantPaperSignal>(`/api/quant/backtests/${backtestId}/paper-signals`, {}, { showLoading: true })
  },
  listPaperSignals(limit = 20) {
    return ApiClient.get<QuantPaperSignal[]>('/api/quant/paper-signals', { limit })
  }
}
