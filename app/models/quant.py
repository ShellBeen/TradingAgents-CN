"""
Quant models for the MVP research and backtest workflow.
"""

from __future__ import annotations

from datetime import date
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, model_validator


class StrategyType(str, Enum):
    """Built-in strategy templates supported by the MVP."""

    MA_CROSS = "ma_cross"
    RSI_REVERSION = "rsi_reversion"
    VOLUME_BOLL_KDJ_MACD = "volume_boll_kdj_macd"


class StrategyStatus(str, Enum):
    """Lifecycle status for a saved strategy."""

    DRAFT = "draft"
    ACTIVE = "active"
    ARCHIVED = "archived"


class StrategyRiskSettings(BaseModel):
    """Execution assumptions used by the backtest engine."""

    initial_cash: float = Field(default=100000.0, gt=0)
    commission_bps: float = Field(default=5.0, ge=0)
    slippage_bps: float = Field(default=5.0, ge=0)
    max_position: float = Field(default=1.0, gt=0, le=1.0)


class QuantStrategyCreate(BaseModel):
    """Request model for creating a reusable strategy."""

    name: str = Field(..., min_length=1, max_length=80)
    description: Optional[str] = Field(default=None, max_length=500)
    strategy_type: StrategyType
    market: str = Field(default="CN", max_length=10)
    rebalance_frequency: str = Field(default="daily", max_length=20)
    params: Dict[str, Any] = Field(default_factory=dict)
    risk: StrategyRiskSettings = Field(default_factory=StrategyRiskSettings)
    status: StrategyStatus = StrategyStatus.ACTIVE
    tags: List[str] = Field(default_factory=list)


class QuantStrategyUpdate(BaseModel):
    """Request model for updating a saved strategy."""

    name: Optional[str] = Field(default=None, min_length=1, max_length=80)
    description: Optional[str] = Field(default=None, max_length=500)
    strategy_type: Optional[StrategyType] = None
    market: Optional[str] = Field(default=None, max_length=10)
    rebalance_frequency: Optional[str] = Field(default=None, max_length=20)
    params: Optional[Dict[str, Any]] = None
    risk: Optional[StrategyRiskSettings] = None
    status: Optional[StrategyStatus] = None
    tags: Optional[List[str]] = None


class QuantBacktestRequest(BaseModel):
    """Request model for running a single-symbol daily backtest."""

    strategy_id: Optional[str] = None
    strategy_type: Optional[StrategyType] = None
    symbol: str = Field(..., min_length=1, max_length=20)
    market: str = Field(default="CN", max_length=10)
    start_date: date
    end_date: date
    params: Dict[str, Any] = Field(default_factory=dict)
    risk: Optional[StrategyRiskSettings] = None
    save_result: bool = True

    @model_validator(mode="after")
    def validate_strategy_source(self) -> "QuantBacktestRequest":
        if bool(self.strategy_id) == bool(self.strategy_type):
            raise ValueError("Provide exactly one of strategy_id or strategy_type")
        if self.start_date > self.end_date:
            raise ValueError("start_date must be earlier than or equal to end_date")
        return self


class QuantBacktestListQuery(BaseModel):
    """Simple query model for listing stored backtests."""

    limit: int = Field(default=20, ge=1, le=100)
