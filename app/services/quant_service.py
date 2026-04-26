"""
Quant MVP service:
- strategy template discovery
- strategy persistence
- single-symbol daily backtesting
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd
from bson import ObjectId
from bson.errors import InvalidId

from app.core.database import get_mongo_db
from app.models.quant import (
    QuantBacktestRequest,
    QuantStrategyCreate,
    QuantStrategyUpdate,
    StrategyRiskSettings,
    StrategyType,
)
from tradingagents.dataflows.data_source_manager import get_data_source_manager
from tradingagents.tools.analysis.indicators import boll, kdj, macd


STRATEGY_TEMPLATES: Dict[str, Dict[str, Any]] = {
    StrategyType.MA_CROSS.value: {
        "key": StrategyType.MA_CROSS.value,
        "display_name": "Moving Average Cross",
        "description": "Long-only trend-following strategy using short and long moving averages.",
        "market": "CN",
        "frequency": "daily",
        "defaults": {
            "short_window": 5,
            "long_window": 20,
        },
        "parameters": [
            {
                "name": "short_window",
                "type": "int",
                "min": 2,
                "max": 120,
                "default": 5,
                "description": "Fast moving average window.",
            },
            {
                "name": "long_window",
                "type": "int",
                "min": 3,
                "max": 250,
                "default": 20,
                "description": "Slow moving average window.",
            },
        ],
    },
    StrategyType.RSI_REVERSION.value: {
        "key": StrategyType.RSI_REVERSION.value,
        "display_name": "RSI Reversion",
        "description": "Long-only mean-reversion strategy that buys oversold signals and exits on recovery.",
        "market": "CN",
        "frequency": "daily",
        "defaults": {
            "rsi_window": 14,
            "entry_threshold": 30.0,
            "exit_threshold": 55.0,
        },
        "parameters": [
            {
                "name": "rsi_window",
                "type": "int",
                "min": 2,
                "max": 60,
                "default": 14,
                "description": "RSI lookback window.",
            },
            {
                "name": "entry_threshold",
                "type": "float",
                "min": 1,
                "max": 50,
                "default": 30.0,
                "description": "Enter when RSI is less than or equal to this value.",
            },
            {
                "name": "exit_threshold",
                "type": "float",
                "min": 20,
                "max": 90,
                "default": 55.0,
                "description": "Exit when RSI is greater than or equal to this value.",
            },
        ],
    },
    StrategyType.VOLUME_BOLL_KDJ_MACD.value: {
        "key": StrategyType.VOLUME_BOLL_KDJ_MACD.value,
        "display_name": "Volume + BOLL/KDJ/MACD",
        "description": "Long-only breakout strategy requiring volume confirmation, BOLL breakout, KDJ golden cross, and MACD trend confirmation.",
        "market": "CN",
        "frequency": "daily",
        "defaults": {
            "boll_window": 20,
            "boll_std": 2.0,
            "kdj_n": 9,
            "kdj_m1": 3,
            "kdj_m2": 3,
            "macd_fast": 12,
            "macd_slow": 26,
            "macd_signal": 9,
            "volume_window": 20,
            "volume_multiplier": 1.2,
        },
        "parameters": [
            {
                "name": "boll_window",
                "type": "int",
                "min": 5,
                "max": 120,
                "default": 20,
                "description": "BOLL moving average window.",
            },
            {
                "name": "boll_std",
                "type": "float",
                "min": 1.0,
                "max": 4.0,
                "default": 2.0,
                "description": "BOLL standard deviation multiplier.",
            },
            {
                "name": "kdj_n",
                "type": "int",
                "min": 5,
                "max": 30,
                "default": 9,
                "description": "KDJ lookback window.",
            },
            {
                "name": "kdj_m1",
                "type": "int",
                "min": 2,
                "max": 10,
                "default": 3,
                "description": "KDJ K smoothing factor.",
            },
            {
                "name": "kdj_m2",
                "type": "int",
                "min": 2,
                "max": 10,
                "default": 3,
                "description": "KDJ D smoothing factor.",
            },
            {
                "name": "macd_fast",
                "type": "int",
                "min": 4,
                "max": 30,
                "default": 12,
                "description": "MACD fast EMA window.",
            },
            {
                "name": "macd_slow",
                "type": "int",
                "min": 8,
                "max": 60,
                "default": 26,
                "description": "MACD slow EMA window.",
            },
            {
                "name": "macd_signal",
                "type": "int",
                "min": 3,
                "max": 30,
                "default": 9,
                "description": "MACD signal EMA window.",
            },
            {
                "name": "volume_window",
                "type": "int",
                "min": 5,
                "max": 120,
                "default": 20,
                "description": "Rolling volume average window.",
            },
            {
                "name": "volume_multiplier",
                "type": "float",
                "min": 0.5,
                "max": 5.0,
                "default": 1.2,
                "description": "Required multiple of average volume for entry.",
            },
        ],
    },
}

PAPER_SIGNAL_STATUS_PENDING = "pending"
PAPER_SIGNAL_STATUS_APPLIED = "applied"
PAPER_SIGNAL_STATUS_NO_ACTION = "no_action"


class QuantService:
    """Persistence and execution service for the quant MVP."""

    def __init__(self) -> None:
        self.db = None
        self._indexes_ensured = False

    async def _get_db(self):
        if self.db is None:
            self.db = get_mongo_db()
        return self.db

    async def ensure_indexes(self) -> None:
        if self._indexes_ensured:
            return
        db = await self._get_db()
        await db.quant_strategies.create_index([("user_id", 1), ("created_at", -1)], name="idx_quant_strategy_user_time")
        await db.quant_strategies.create_index([("user_id", 1), ("status", 1)], name="idx_quant_strategy_user_status")
        await db.quant_backtests.create_index([("user_id", 1), ("created_at", -1)], name="idx_quant_backtest_user_time")
        await db.quant_backtests.create_index([("user_id", 1), ("symbol", 1), ("created_at", -1)], name="idx_quant_backtest_user_symbol")
        await db.quant_paper_signals.create_index([("user_id", 1), ("created_at", -1)], name="idx_quant_signal_user_time")
        await db.quant_paper_signals.create_index(
            [("user_id", 1), ("backtest_id", 1), ("status", 1), ("created_at", -1)],
            name="idx_quant_signal_user_backtest_status",
        )
        self._indexes_ensured = True

    def list_templates(self) -> List[Dict[str, Any]]:
        return list(STRATEGY_TEMPLATES.values())

    def _normalize_user_id(self, user_id: str) -> str:
        return str(user_id)

    def _now(self) -> datetime:
        return datetime.utcnow()

    def _serialize_doc(self, doc: Dict[str, Any]) -> Dict[str, Any]:
        def _convert(value: Any) -> Any:
            if isinstance(value, ObjectId):
                return str(value)
            if isinstance(value, datetime):
                return value.isoformat()
            if isinstance(value, list):
                return [_convert(item) for item in value]
            if isinstance(value, dict):
                normalized: Dict[str, Any] = {}
                for key, val in value.items():
                    normalized_key = "id" if key == "_id" else key
                    normalized[normalized_key] = _convert(val)
                return normalized
            return value

        return _convert(doc)

    def _normalize_symbol(self, symbol: str, market: str) -> str:
        cleaned = str(symbol).strip().upper()
        if market.upper() == "CN" and cleaned.isdigit():
            return cleaned.zfill(6)
        return cleaned

    def _normalize_market(self, market: str) -> str:
        return str(market or "CN").strip().upper()

    def _parse_object_id(self, value: str, field_name: str) -> ObjectId:
        try:
            return ObjectId(value)
        except (InvalidId, TypeError) as exc:
            raise ValueError(f"Invalid {field_name}") from exc

    def _normalize_risk(self, risk: StrategyRiskSettings | Dict[str, Any] | None) -> Dict[str, Any]:
        if risk is None:
            return StrategyRiskSettings().model_dump()
        if isinstance(risk, StrategyRiskSettings):
            return risk.model_dump()
        return StrategyRiskSettings(**risk).model_dump()

    def _normalize_params(self, strategy_type: StrategyType | str, params: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        strategy_key = strategy_type.value if isinstance(strategy_type, StrategyType) else str(strategy_type)
        if strategy_key not in STRATEGY_TEMPLATES:
            raise ValueError(f"Unsupported strategy_type: {strategy_key}")

        merged = {
            **STRATEGY_TEMPLATES[strategy_key]["defaults"],
            **(params or {}),
        }

        if strategy_key == StrategyType.MA_CROSS.value:
            short_window = int(merged["short_window"])
            long_window = int(merged["long_window"])
            if short_window < 2 or long_window < 3:
                raise ValueError("MA windows are out of range")
            if short_window >= long_window:
                raise ValueError("short_window must be smaller than long_window")
            merged["short_window"] = short_window
            merged["long_window"] = long_window
            return merged

        if strategy_key == StrategyType.RSI_REVERSION.value:
            rsi_window = int(merged["rsi_window"])
            entry_threshold = float(merged["entry_threshold"])
            exit_threshold = float(merged["exit_threshold"])
            if rsi_window < 2:
                raise ValueError("rsi_window must be at least 2")
            if not (1 <= entry_threshold < exit_threshold <= 90):
                raise ValueError("RSI thresholds must satisfy 1 <= entry_threshold < exit_threshold <= 90")
            merged["rsi_window"] = rsi_window
            merged["entry_threshold"] = entry_threshold
            merged["exit_threshold"] = exit_threshold
            return merged

        if strategy_key == StrategyType.VOLUME_BOLL_KDJ_MACD.value:
            boll_window = int(merged["boll_window"])
            boll_std = float(merged["boll_std"])
            kdj_n = int(merged["kdj_n"])
            kdj_m1 = int(merged["kdj_m1"])
            kdj_m2 = int(merged["kdj_m2"])
            macd_fast = int(merged["macd_fast"])
            macd_slow = int(merged["macd_slow"])
            macd_signal = int(merged["macd_signal"])
            volume_window = int(merged["volume_window"])
            volume_multiplier = float(merged["volume_multiplier"])

            if boll_window < 5:
                raise ValueError("boll_window must be at least 5")
            if not (1.0 <= boll_std <= 4.0):
                raise ValueError("boll_std must be between 1.0 and 4.0")
            if kdj_n < 5:
                raise ValueError("kdj_n must be at least 5")
            if kdj_m1 < 2 or kdj_m2 < 2:
                raise ValueError("kdj_m1 and kdj_m2 must be at least 2")
            if macd_fast < 2 or macd_slow < 3 or macd_fast >= macd_slow:
                raise ValueError("MACD windows must satisfy 2 <= macd_fast < macd_slow")
            if macd_signal < 2:
                raise ValueError("macd_signal must be at least 2")
            if volume_window < 5:
                raise ValueError("volume_window must be at least 5")
            if volume_multiplier <= 0:
                raise ValueError("volume_multiplier must be positive")

            merged["boll_window"] = boll_window
            merged["boll_std"] = boll_std
            merged["kdj_n"] = kdj_n
            merged["kdj_m1"] = kdj_m1
            merged["kdj_m2"] = kdj_m2
            merged["macd_fast"] = macd_fast
            merged["macd_slow"] = macd_slow
            merged["macd_signal"] = macd_signal
            merged["volume_window"] = volume_window
            merged["volume_multiplier"] = volume_multiplier
            return merged

        raise ValueError(f"Unsupported strategy_type: {strategy_key}")

    async def create_strategy(self, user_id: str, payload: QuantStrategyCreate) -> Dict[str, Any]:
        db = await self._get_db()
        await self.ensure_indexes()

        now = self._now()
        market = self._normalize_market(payload.market)
        doc = {
            "user_id": self._normalize_user_id(user_id),
            "name": payload.name.strip(),
            "description": (payload.description or "").strip() or None,
            "strategy_type": payload.strategy_type.value,
            "market": market,
            "rebalance_frequency": payload.rebalance_frequency.strip().lower(),
            "params": self._normalize_params(payload.strategy_type, payload.params),
            "risk": self._normalize_risk(payload.risk),
            "status": payload.status.value,
            "tags": payload.tags,
            "created_at": now,
            "updated_at": now,
        }
        result = await db.quant_strategies.insert_one(doc)
        doc["_id"] = result.inserted_id
        return self._serialize_doc(doc)

    async def list_strategies(self, user_id: str) -> List[Dict[str, Any]]:
        db = await self._get_db()
        await self.ensure_indexes()
        cursor = db.quant_strategies.find({"user_id": self._normalize_user_id(user_id)}).sort([("updated_at", -1), ("created_at", -1)])
        docs = await cursor.to_list(length=None)
        return [self._serialize_doc(doc) for doc in docs]

    async def get_strategy(self, user_id: str, strategy_id: str) -> Optional[Dict[str, Any]]:
        db = await self._get_db()
        await self.ensure_indexes()
        doc = await db.quant_strategies.find_one(
            {"_id": self._parse_object_id(strategy_id, "strategy_id"), "user_id": self._normalize_user_id(user_id)}
        )
        if not doc:
            return None
        return self._serialize_doc(doc)

    async def update_strategy(self, user_id: str, strategy_id: str, payload: QuantStrategyUpdate) -> Optional[Dict[str, Any]]:
        db = await self._get_db()
        await self.ensure_indexes()

        existing = await db.quant_strategies.find_one(
            {"_id": self._parse_object_id(strategy_id, "strategy_id"), "user_id": self._normalize_user_id(user_id)}
        )
        if not existing:
            return None

        strategy_type = payload.strategy_type.value if payload.strategy_type else existing["strategy_type"]
        merged_params = dict(existing.get("params") or {})
        if payload.params is not None:
            merged_params.update(payload.params)

        update_doc: Dict[str, Any] = {
            "updated_at": self._now(),
            "strategy_type": strategy_type,
            "params": self._normalize_params(strategy_type, merged_params),
        }
        if payload.name is not None:
            update_doc["name"] = payload.name.strip()
        if payload.description is not None:
            update_doc["description"] = payload.description.strip() or None
        if payload.market is not None:
            update_doc["market"] = self._normalize_market(payload.market)
        if payload.rebalance_frequency is not None:
            update_doc["rebalance_frequency"] = payload.rebalance_frequency.strip().lower()
        if payload.risk is not None:
            update_doc["risk"] = self._normalize_risk(payload.risk)
        if payload.status is not None:
            update_doc["status"] = payload.status.value
        if payload.tags is not None:
            update_doc["tags"] = payload.tags

        await db.quant_strategies.update_one({"_id": existing["_id"]}, {"$set": update_doc})
        existing.update(update_doc)
        return self._serialize_doc(existing)

    async def delete_strategy(self, user_id: str, strategy_id: str) -> bool:
        db = await self._get_db()
        await self.ensure_indexes()
        result = await db.quant_strategies.delete_one(
            {"_id": self._parse_object_id(strategy_id, "strategy_id"), "user_id": self._normalize_user_id(user_id)}
        )
        return result.deleted_count > 0

    async def list_backtests(self, user_id: str, limit: int = 20) -> List[Dict[str, Any]]:
        db = await self._get_db()
        await self.ensure_indexes()
        cursor = db.quant_backtests.find({"user_id": self._normalize_user_id(user_id)}).sort("created_at", -1).limit(int(limit))
        docs = await cursor.to_list(length=None)
        return [self._serialize_doc(doc) for doc in docs]

    async def get_backtest(self, user_id: str, backtest_id: str) -> Optional[Dict[str, Any]]:
        db = await self._get_db()
        await self.ensure_indexes()
        doc = await db.quant_backtests.find_one(
            {"_id": self._parse_object_id(backtest_id, "backtest_id"), "user_id": self._normalize_user_id(user_id)}
        )
        if not doc:
            return None
        return self._serialize_doc(doc)

    async def run_backtest(self, user_id: str, payload: QuantBacktestRequest) -> Dict[str, Any]:
        db = await self._get_db()
        await self.ensure_indexes()

        strategy_doc = None
        strategy_id = None
        if payload.strategy_id:
            strategy_doc = await db.quant_strategies.find_one(
                {"_id": self._parse_object_id(payload.strategy_id, "strategy_id"), "user_id": self._normalize_user_id(user_id)}
            )
            if not strategy_doc:
                raise ValueError("Strategy not found")
            strategy_id = str(strategy_doc["_id"])
            strategy_type = strategy_doc["strategy_type"]
            params = dict(strategy_doc.get("params") or {})
            params.update(payload.params or {})
            risk = dict(strategy_doc.get("risk") or {})
            if payload.risk is not None:
                risk.update(payload.risk.model_dump())
            market = self._normalize_market(payload.market or strategy_doc.get("market", "CN"))
            strategy_name = strategy_doc.get("name")
        else:
            strategy_type = payload.strategy_type.value
            params = dict(payload.params or {})
            risk = self._normalize_risk(payload.risk)
            market = self._normalize_market(payload.market)
            strategy_name = STRATEGY_TEMPLATES[strategy_type]["display_name"]

        normalized_params = self._normalize_params(strategy_type, params)
        normalized_risk = self._normalize_risk(risk)
        symbol = self._normalize_symbol(payload.symbol, market)

        result = self._execute_backtest(
            symbol=symbol,
            market=market,
            strategy_type=strategy_type,
            params=normalized_params,
            risk=normalized_risk,
            start_date=payload.start_date.isoformat(),
            end_date=payload.end_date.isoformat(),
            strategy_name=strategy_name,
        )

        response_doc = {
            "user_id": self._normalize_user_id(user_id),
            "strategy_id": strategy_id,
            "strategy_name": strategy_name,
            "strategy_snapshot": {
                "strategy_type": strategy_type,
                "market": market,
                "params": normalized_params,
                "risk": normalized_risk,
            },
            **result,
            "created_at": self._now(),
        }

        if payload.save_result:
            insert_result = await db.quant_backtests.insert_one(response_doc)
            response_doc["_id"] = insert_result.inserted_id

        return self._serialize_doc(response_doc)

    async def list_paper_signals(self, user_id: str, limit: int = 20) -> List[Dict[str, Any]]:
        db = await self._get_db()
        await self.ensure_indexes()
        cursor = db.quant_paper_signals.find({"user_id": self._normalize_user_id(user_id)}).sort("created_at", -1).limit(int(limit))
        docs = await cursor.to_list(length=None)
        return [self._serialize_doc(doc) for doc in docs]

    async def create_paper_signal(self, user_id: str, backtest_id: str) -> Dict[str, Any]:
        db = await self._get_db()
        await self.ensure_indexes()

        backtest = await self._get_backtest_doc(user_id, backtest_id)
        if not backtest:
            raise ValueError("Backtest not found")

        preview = await self._build_paper_trade_preview_from_backtest(user_id, backtest)
        now = self._now()
        signal_doc = {
            "user_id": self._normalize_user_id(user_id),
            "status": PAPER_SIGNAL_STATUS_PENDING if preview["can_apply"] else PAPER_SIGNAL_STATUS_NO_ACTION,
            "created_at": now,
            "updated_at": now,
            **preview,
        }
        insert_result = await db.quant_paper_signals.insert_one(signal_doc)
        signal_doc["_id"] = insert_result.inserted_id
        return self._serialize_doc(signal_doc)

    async def build_paper_trade_preview(self, user_id: str, backtest_id: str) -> Dict[str, Any]:
        backtest = await self._get_backtest_doc(user_id, backtest_id)
        if not backtest:
            raise ValueError("Backtest not found")
        return await self._build_paper_trade_preview_from_backtest(user_id, backtest)

    async def _get_backtest_doc(self, user_id: str, backtest_id: str) -> Optional[Dict[str, Any]]:
        db = await self._get_db()
        await self.ensure_indexes()
        return await db.quant_backtests.find_one(
            {"_id": self._parse_object_id(backtest_id, "backtest_id"), "user_id": self._normalize_user_id(user_id)}
        )

    async def _build_paper_trade_preview_from_backtest(self, user_id: str, backtest: Dict[str, Any]) -> Dict[str, Any]:
        db = await self._get_db()
        snapshot = dict(backtest.get("strategy_snapshot") or {})
        strategy_type = snapshot.get("strategy_type") or backtest.get("strategy_type")
        market = self._normalize_market(snapshot.get("market") or backtest.get("market") or "CN")
        symbol = self._normalize_symbol(str(backtest.get("symbol") or ""), market)
        if not symbol:
            raise ValueError("Backtest symbol is missing")

        params = self._normalize_params(strategy_type, snapshot.get("params") or {})
        risk = self._normalize_risk(snapshot.get("risk") or {})

        current_signal = await self._compute_current_signal(
            symbol=symbol,
            market=market,
            strategy_type=strategy_type,
            params=params,
            risk=risk,
            strategy_name=backtest.get("strategy_name") or STRATEGY_TEMPLATES[strategy_type]["display_name"],
        )

        from app.routers.paper import _get_available_quantity, _get_last_price, _get_or_create_account

        account = await _get_or_create_account(self._normalize_user_id(user_id))
        currency = "CNY" if market == "CN" else "HKD" if market == "HK" else "USD"
        latest_price = await _get_last_price(symbol, market)
        if latest_price is None or latest_price <= 0:
            raise ValueError(f"Unable to fetch latest price for {symbol}")

        position_doc = await db["paper_positions"].find_one({"user_id": self._normalize_user_id(user_id), "code": symbol})
        current_quantity = int((position_doc or {}).get("quantity", 0))
        available_quantity = await _get_available_quantity(self._normalize_user_id(user_id), symbol, market)

        total_equity = await self._calculate_currency_equity(self._normalize_user_id(user_id), currency)
        cash = account.get("cash", {})
        available_cash = float(cash.get(currency, 0.0)) if isinstance(cash, dict) else float(cash or 0.0)

        lot_size = 100 if market == "CN" else 1
        target_position_ratio = float(risk.get("max_position", 1.0)) if current_signal["signal"] > 0 else 0.0
        current_notional = current_quantity * latest_price
        target_notional = total_equity * target_position_ratio
        delta_notional = target_notional - current_notional
        target_quantity = int(target_notional / latest_price / lot_size) * lot_size

        action = "hold"
        quantity = 0

        if current_signal["signal"] <= 0:
            if available_quantity > 0:
                action = "sell"
                quantity = available_quantity
        elif delta_notional > latest_price * lot_size * 0.5:
            affordable_quantity = int(available_cash / latest_price / lot_size) * lot_size
            quantity = min(int(delta_notional / latest_price / lot_size) * lot_size, affordable_quantity)
            if quantity > 0:
                action = "buy"
        elif delta_notional < -latest_price * lot_size * 0.5:
            quantity = min(available_quantity, int(abs(delta_notional) / latest_price / lot_size) * lot_size)
            if quantity > 0:
                action = "sell"

        current_position_ratio = round(current_notional / total_equity, 6) if total_equity > 0 else 0.0
        estimated_amount = round(quantity * latest_price, 2)

        if action == "hold":
            rationale = "当前信号与现有仓位基本一致，无需调仓。"
        elif action == "buy":
            rationale = "当前策略信号为做多，且当前持仓低于目标仓位，建议补仓到目标暴露。"
        else:
            rationale = "当前策略信号为平仓/降仓，建议减仓或清仓以回到目标暴露。"

        return {
            "symbol": symbol,
            "market": market,
            "strategy_type": strategy_type,
            "strategy_id": backtest.get("strategy_id"),
            "backtest_id": str(backtest["_id"]),
            "strategy_name": backtest.get("strategy_name"),
            "source_type": "quant_backtest",
            "signal": current_signal["signal"],
            "signal_date": current_signal["signal_date"],
            "latest_price": round(float(latest_price), 4),
            "action": action,
            "quantity": int(quantity),
            "lot_size": lot_size,
            "current_quantity": current_quantity,
            "available_quantity": available_quantity,
            "available_cash": round(available_cash, 2),
            "total_equity": round(total_equity, 2),
            "target_position_ratio": round(target_position_ratio, 6),
            "current_position_ratio": current_position_ratio,
            "target_quantity": int(target_quantity),
            "estimated_amount": estimated_amount,
            "can_apply": action in {"buy", "sell"} and quantity > 0,
            "rationale": rationale,
        }

    def _execute_backtest(
        self,
        *,
        symbol: str,
        market: str,
        strategy_type: str,
        params: Dict[str, Any],
        risk: Dict[str, Any],
        start_date: str,
        end_date: str,
        strategy_name: str,
    ) -> Dict[str, Any]:
        if market != "CN":
            raise ValueError("Quant MVP currently supports CN daily backtests only")

        manager = get_data_source_manager()
        df = manager.get_stock_dataframe(symbol, start_date, end_date, period="daily")
        price_df = self._prepare_price_frame(df)
        if price_df.empty:
            raise ValueError(f"No historical data available for {symbol}")

        if strategy_type == StrategyType.MA_CROSS.value:
            backtest_df = self._build_ma_cross_signals(price_df, params, risk)
        elif strategy_type == StrategyType.RSI_REVERSION.value:
            backtest_df = self._build_rsi_reversion_signals(price_df, params, risk)
        elif strategy_type == StrategyType.VOLUME_BOLL_KDJ_MACD.value:
            backtest_df = self._build_volume_boll_kdj_macd_signals(price_df, params, risk)
        else:
            raise ValueError(f"Unsupported strategy type: {strategy_type}")

        backtest_df = self._run_portfolio_math(backtest_df, risk)
        trades, closed_trade_pnls = self._extract_trades(backtest_df, risk)
        metrics = self._calculate_metrics(backtest_df, closed_trade_pnls, risk)

        equity_curve = [
            {
                "date": row.date.isoformat(),
                "close": round(float(row.close), 4),
                "signal": int(1 if row.target_position > 0 else 0),
                "position": round(float(row.position), 4),
                "equity": round(float(row.equity), 2),
                "drawdown": round(float(row.drawdown), 6),
            }
            for row in backtest_df.itertuples(index=False)
        ]

        return {
            "symbol": symbol,
            "market": market,
            "start_date": start_date,
            "end_date": end_date,
            "engine_version": "quant-mvp-v1",
            "strategy_type": strategy_type,
            "summary": f"{strategy_name} backtest finished for {symbol} with {metrics['total_return']:.2%} total return.",
            "metrics": metrics,
            "trades": trades,
            "equity_curve": equity_curve,
        }

    async def _compute_current_signal(
        self,
        *,
        symbol: str,
        market: str,
        strategy_type: str,
        params: Dict[str, Any],
        risk: Dict[str, Any],
        strategy_name: str,
    ) -> Dict[str, Any]:
        lookback_days = self._get_signal_lookback_days(strategy_type, params)
        end_date = datetime.utcnow().date()
        start_date = end_date - timedelta(days=lookback_days)

        result = self._execute_backtest(
            symbol=symbol,
            market=market,
            strategy_type=strategy_type,
            params=params,
            risk=risk,
            start_date=start_date.isoformat(),
            end_date=end_date.isoformat(),
            strategy_name=strategy_name,
        )
        curve = result.get("equity_curve") or []
        if not curve:
            raise ValueError("No signal data generated")
        latest = curve[-1]
        return {
            "signal": int(latest.get("signal", 0)),
            "signal_date": latest.get("date"),
        }

    def _get_signal_lookback_days(self, strategy_type: str, params: Dict[str, Any]) -> int:
        if strategy_type == StrategyType.MA_CROSS.value:
            return max(int(params.get("long_window", 20)) * 8, 180)
        if strategy_type == StrategyType.RSI_REVERSION.value:
            return max(int(params.get("rsi_window", 14)) * 10, 120)
        if strategy_type == StrategyType.VOLUME_BOLL_KDJ_MACD.value:
            longest_window = max(
                int(params.get("boll_window", 20)),
                int(params.get("kdj_n", 9)),
                int(params.get("macd_slow", 26)),
                int(params.get("volume_window", 20)),
            )
            return max(longest_window * 12, 180)
        return 180

    async def _calculate_currency_equity(self, user_id: str, currency: str) -> float:
        db = await self._get_db()
        from app.routers.paper import _get_last_price, _get_or_create_account

        account = await _get_or_create_account(user_id)
        cash = account.get("cash", {})
        cash_value = float(cash.get(currency, 0.0)) if isinstance(cash, dict) else float(cash or 0.0)

        positions = await db["paper_positions"].find({"user_id": user_id, "currency": currency}).to_list(None)
        positions_value = 0.0
        for item in positions:
            last_price = await _get_last_price(item.get("code"), item.get("market", "CN"))
            if last_price is None:
                continue
            positions_value += float(last_price) * int(item.get("quantity", 0))

        return cash_value + positions_value

    def _prepare_price_frame(self, df: pd.DataFrame) -> pd.DataFrame:
        if df is None or df.empty:
            return pd.DataFrame()

        out = df.copy()
        if "date" not in out.columns:
            if isinstance(out.index, pd.DatetimeIndex):
                out = out.reset_index().rename(columns={out.index.name or "index": "date"})
            else:
                return pd.DataFrame()

        out["date"] = pd.to_datetime(out["date"], errors="coerce")
        out = out.dropna(subset=["date", "close"]).sort_values("date").drop_duplicates(subset=["date"], keep="last")

        for column in ["open", "high", "low", "close", "vol", "amount"]:
            if column in out.columns:
                out[column] = pd.to_numeric(out[column], errors="coerce")

        out = out.dropna(subset=["close"])
        if "open" not in out.columns:
            out["open"] = out["close"]
        if "high" not in out.columns:
            out["high"] = out["close"]
        if "low" not in out.columns:
            out["low"] = out["close"]
        if "vol" not in out.columns:
            out["vol"] = np.nan

        return out[["date", "open", "high", "low", "close", "vol"]].reset_index(drop=True)

    def _build_ma_cross_signals(self, df: pd.DataFrame, params: Dict[str, Any], risk: Dict[str, Any]) -> pd.DataFrame:
        out = df.copy()
        out["fast_ma"] = out["close"].rolling(window=int(params["short_window"])).mean()
        out["slow_ma"] = out["close"].rolling(window=int(params["long_window"])).mean()
        out = out.dropna(subset=["fast_ma", "slow_ma"]).copy()
        out["target_position"] = np.where(out["fast_ma"] > out["slow_ma"], float(risk["max_position"]), 0.0)
        return out

    def _build_rsi_reversion_signals(self, df: pd.DataFrame, params: Dict[str, Any], risk: Dict[str, Any]) -> pd.DataFrame:
        out = df.copy()
        out["rsi"] = self._compute_rsi(out["close"], int(params["rsi_window"]))
        out = out.dropna(subset=["rsi"]).copy()

        positions: List[float] = []
        in_position = False
        max_position = float(risk["max_position"])
        entry_threshold = float(params["entry_threshold"])
        exit_threshold = float(params["exit_threshold"])

        for row in out.itertuples(index=False):
            rsi_value = float(row.rsi)
            if not in_position and rsi_value <= entry_threshold:
                in_position = True
            elif in_position and rsi_value >= exit_threshold:
                in_position = False
            positions.append(max_position if in_position else 0.0)

        out["target_position"] = positions
        return out

    def _build_volume_boll_kdj_macd_signals(self, df: pd.DataFrame, params: Dict[str, Any], risk: Dict[str, Any]) -> pd.DataFrame:
        out = df.copy()
        if "vol" not in out.columns or out["vol"].dropna().empty:
            raise ValueError("Volume data is required for volume_boll_kdj_macd")

        boll_df = boll(out["close"], n=int(params["boll_window"]), k=float(params["boll_std"]))
        kdj_df = kdj(
            out["high"],
            out["low"],
            out["close"],
            n=int(params["kdj_n"]),
            m1=int(params["kdj_m1"]),
            m2=int(params["kdj_m2"]),
        )
        macd_df = macd(
            out["close"],
            fast=int(params["macd_fast"]),
            slow=int(params["macd_slow"]),
            signal=int(params["macd_signal"]),
        )

        for frame in (boll_df, kdj_df, macd_df):
            for column in frame.columns:
                out[column] = frame[column]

        out["volume_ma"] = out["vol"].rolling(
            window=int(params["volume_window"]),
            min_periods=int(params["volume_window"]),
        ).mean()

        out["entry_signal"] = (
            (out["close"] > out["boll_upper"])
            & (out["close"].shift(1) <= out["boll_upper"].shift(1))
            & (out["kdj_k"] > out["kdj_d"])
            & (out["kdj_k"].shift(1) <= out["kdj_d"].shift(1))
            & (out["vol"] >= out["volume_ma"] * float(params["volume_multiplier"]))
            & (out["dif"] > out["dea"])
            & (out["macd_hist"] > 0)
        )
        out["exit_signal"] = (
            (out["close"] < out["boll_mid"])
            | ((out["kdj_k"] < out["kdj_d"]) & (out["kdj_k"].shift(1) >= out["kdj_d"].shift(1)))
            | (out["dif"] < out["dea"])
            | (out["macd_hist"] < 0)
        )
        out = out.dropna(
            subset=[
                "boll_mid",
                "boll_upper",
                "kdj_k",
                "kdj_d",
                "dif",
                "dea",
                "macd_hist",
                "volume_ma",
            ]
        ).copy()

        positions: List[float] = []
        in_position = False
        max_position = float(risk["max_position"])

        for row in out.itertuples(index=False):
            if not in_position and bool(row.entry_signal):
                in_position = True
            elif in_position and bool(row.exit_signal):
                in_position = False
            positions.append(max_position if in_position else 0.0)

        out["target_position"] = positions
        return out

    def _run_portfolio_math(self, df: pd.DataFrame, risk: Dict[str, Any]) -> pd.DataFrame:
        out = df.copy()
        out["asset_return"] = out["close"].pct_change().fillna(0.0)
        out["position"] = out["target_position"].shift(1).fillna(0.0)
        out["turnover"] = out["target_position"].diff().abs().fillna(out["target_position"].abs())

        cost_rate = (float(risk["commission_bps"]) + float(risk["slippage_bps"])) / 10000.0
        out["strategy_return"] = out["position"] * out["asset_return"] - out["turnover"] * cost_rate

        initial_cash = float(risk["initial_cash"])
        out["equity"] = initial_cash * (1.0 + out["strategy_return"]).cumprod()
        out["benchmark_equity"] = initial_cash * (1.0 + out["asset_return"]).cumprod()
        out["rolling_peak"] = out["equity"].cummax()
        out["drawdown"] = out["equity"] / out["rolling_peak"] - 1.0
        return out

    def _extract_trades(self, df: pd.DataFrame, risk: Dict[str, Any]) -> tuple[List[Dict[str, Any]], List[float]]:
        trades: List[Dict[str, Any]] = []
        closed_trade_pnls: List[float] = []
        changes = df["target_position"].diff().fillna(df["target_position"])
        cost_rate = (float(risk["commission_bps"]) + float(risk["slippage_bps"])) / 10000.0

        open_trade: Optional[Dict[str, Any]] = None
        for row, change in zip(df.itertuples(index=False), changes):
            if abs(float(change)) < 1e-12:
                continue

            target_position = float(row.target_position)
            previous_position = round(float(target_position - change), 4)
            side = "buy" if change > 0 else "sell"
            trade = {
                "date": row.date.isoformat(),
                "side": side,
                "price": round(float(row.close), 4),
                "position_before": previous_position,
                "position_after": round(target_position, 4),
            }

            if side == "buy" and previous_position == 0 and target_position > 0:
                open_trade = {
                    "entry_date": row.date,
                    "entry_price": float(row.close),
                }
            elif side == "sell" and open_trade is not None and target_position == 0:
                pnl_pct = float(row.close) / open_trade["entry_price"] - 1.0 - 2 * cost_rate
                trade["round_trip_pnl_pct"] = round(pnl_pct, 6)
                trade["holding_days"] = int((row.date - open_trade["entry_date"]).days)
                closed_trade_pnls.append(pnl_pct)
                open_trade = None

            trades.append(trade)

        return trades, closed_trade_pnls

    def _calculate_metrics(self, df: pd.DataFrame, closed_trade_pnls: List[float], risk: Dict[str, Any]) -> Dict[str, Any]:
        strategy_returns = df["strategy_return"].fillna(0.0)
        asset_returns = df["asset_return"].fillna(0.0)
        equity = df["equity"]

        total_return = float(equity.iloc[-1] / float(risk["initial_cash"]) - 1.0)
        buy_hold_return = float(df["benchmark_equity"].iloc[-1] / float(risk["initial_cash"]) - 1.0)
        periods = len(df)
        annualized_return = (1.0 + total_return) ** (252 / periods) - 1.0 if periods > 0 and total_return > -1 else -1.0
        annualized_volatility = float(strategy_returns.std(ddof=0) * np.sqrt(252))
        sharpe_ratio = 0.0
        if annualized_volatility > 0:
            sharpe_ratio = float(strategy_returns.mean() / strategy_returns.std(ddof=0) * np.sqrt(252))

        max_drawdown = float(df["drawdown"].min()) if not df.empty else 0.0
        exposure = float(df["position"].mean()) if not df.empty else 0.0
        win_rate = float(sum(p > 0 for p in closed_trade_pnls) / len(closed_trade_pnls)) if closed_trade_pnls else None
        alpha = total_return - buy_hold_return

        return {
            "initial_cash": round(float(risk["initial_cash"]), 2),
            "final_equity": round(float(equity.iloc[-1]), 2),
            "total_return": round(total_return, 6),
            "annualized_return": round(float(annualized_return), 6),
            "annualized_volatility": round(annualized_volatility, 6),
            "sharpe_ratio": round(sharpe_ratio, 6),
            "max_drawdown": round(max_drawdown, 6),
            "buy_hold_return": round(buy_hold_return, 6),
            "alpha_vs_buy_hold": round(alpha, 6),
            "trade_count": int((df["target_position"].diff().abs().fillna(df["target_position"].abs()) > 0).sum()),
            "round_trip_count": len(closed_trade_pnls),
            "win_rate": None if win_rate is None else round(win_rate, 6),
            "exposure_ratio": round(exposure, 6),
            "best_day": round(float(strategy_returns.max()), 6),
            "worst_day": round(float(strategy_returns.min()), 6),
            "benchmark_volatility": round(float(asset_returns.std(ddof=0) * np.sqrt(252)), 6),
        }

    def _compute_rsi(self, close: pd.Series, window: int) -> pd.Series:
        delta = close.diff()
        gain = delta.clip(lower=0.0)
        loss = -delta.clip(upper=0.0)
        avg_gain = gain.ewm(alpha=1 / float(window), adjust=False).mean()
        avg_loss = loss.ewm(alpha=1 / float(window), adjust=False).mean()
        rs = avg_gain / avg_loss.replace(0, np.nan)
        rsi = 100 - (100 / (1 + rs))
        return rsi


quant_service = QuantService()


def get_quant_service() -> QuantService:
    return quant_service
