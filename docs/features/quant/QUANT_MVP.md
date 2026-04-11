# Quant MVP

This branch adds a quant research workbench under `/api/quant` plus a frontend page for strategy management, backtests, and paper-trading suggestions.

## Scope

- Strategy template registry
- Saved reusable strategies
- Single-symbol daily backtesting
- MongoDB persistence for strategies and backtest results
- Paper-trading suggestion preview, save, and execution tracking

## Supported Templates

- `ma_cross`
- `rsi_reversion`

## Current Limits

- Market support: `CN` only
- Frequency support: `daily` only
- Portfolio mode: single symbol, long only
- Execution model: close-to-close, with configurable commission and slippage

## Main Endpoints

- `GET /api/quant/health`
- `GET /api/quant/templates`
- `GET /api/quant/strategies`
- `POST /api/quant/strategies`
- `GET /api/quant/strategies/{strategy_id}`
- `PUT /api/quant/strategies/{strategy_id}`
- `DELETE /api/quant/strategies/{strategy_id}`
- `POST /api/quant/backtests/run`
- `GET /api/quant/backtests`
- `GET /api/quant/backtests/{backtest_id}`
- `GET /api/quant/backtests/{backtest_id}/paper-preview`
- `POST /api/quant/backtests/{backtest_id}/paper-signals`
- `GET /api/quant/paper-signals`

## Persistence

- `quant_strategies`: saved reusable strategies
- `quant_backtests`: stored backtest runs
- `quant_paper_signals`: saved paper-trading suggestions with execution status

## Research To Execution Flow

1. Run or select a stored backtest in the quant workbench.
2. Generate a paper-trading preview from the latest strategy signal.
3. Save the suggestion as a `quant_paper_signals` record.
4. Open the paper-trading order dialog with the suggestion context prefilled.
5. When the paper order is filled, the suggestion record is updated to `applied`.

## Next Recommended Steps

See also: `docs/features/quant/QUANT_NEXT_STEPS.md`

1. Add strategy scheduler integration.
2. Add multi-symbol equal-weight portfolio backtests.
3. Add screening-to-universe integration.
4. Add pending-signal filters and batch execution for paper trading.
