# Quant Next Steps

This file captures the recommended follow-up roadmap after the current quant MVP.

## Current Baseline

- Quant workbench UI is available.
- Saved strategies, single-symbol backtests, and paper-trading suggestions are connected.
- Paper-trading suggestions can now be saved and tracked through execution.

## Recommended Order

### P0: Turn suggestions into an executable queue

Goal: make the current research-to-paper workflow operational instead of manual-only.

- Add pending-signal filters on the quant page.
- Add batch actions for `pending` signals:
  - apply selected signals to paper trading
  - archive or dismiss stale signals
- Add signal detail drawer:
  - backtest summary
  - current signal snapshot
  - execution history
- Add basic safeguards:
  - prevent duplicate execution for the same signal
  - show stale-price warning when signal date is not current day

Why first:

- The current system already generates useful suggestions.
- The biggest ROI now is improving execution throughput and traceability.

## P1: Add daily signal generation

Goal: reduce manual steps and make the module usable as a daily routine.

- Add a daily scheduler to recompute saved active strategies.
- Generate new `quant_paper_signals` automatically for watched symbols.
- Add deduplication rules:
  - same user
  - same strategy
  - same symbol
  - same signal date
- Add run logs for scheduled jobs.
- Add a simple "today's signals" view.

Why second:

- Automation makes the module sticky.
- This builds on the existing signal persistence model without changing the core backtest engine.

## P2: Improve strategy research depth

Goal: make the quant module better for iteration, not just execution.

- Add parameter sweep / grid search for template strategies.
- Add strategy comparison view:
  - return
  - drawdown
  - Sharpe
  - trade count
  - alpha vs buy-and-hold
- Add more built-in templates:
  - breakout
  - volatility filter
  - mean reversion with trend filter
- Add benchmark selection and richer metrics.

Why third:

- Better research quality improves the signal quality that later flows into paper trading.

## P3: Expand from single-symbol to portfolio

Goal: move from toy backtests to something closer to a usable portfolio process.

- Add screening-to-universe integration.
- Add equal-weight multi-symbol backtests.
- Add portfolio constraints:
  - max holdings
  - per-position cap
  - turnover cap
- Add portfolio-level paper signal generation.

Risks:

- This is a bigger architectural step.
- It should come after the single-symbol workflow is stable.

## P4: Add operational tooling

Goal: support ongoing use and later handoff.

- Add audit timeline for each signal:
  - created
  - reviewed
  - applied
  - expired
- Add notifications:
  - new pending signals
  - failed scheduled runs
  - large drawdown warning
- Add export:
  - signal history
  - execution history
  - backtest summary

## Suggested Definition Of Done For The Next Iteration

The next iteration should be considered complete when all items below are true:

- A user can filter and review pending signals in one place.
- A user can execute a saved signal without regenerating it.
- A signal cannot be applied twice by mistake.
- Applied signals clearly show execution status and linked order/trade IDs.

## Explicitly Not Recommended Yet

- Real-money brokerage integration
- Intraday or minute-level strategies
- Complex derivatives support
- Cross-market portfolio optimization

Reason:

- These would expand scope faster than the current architecture is ready for.
