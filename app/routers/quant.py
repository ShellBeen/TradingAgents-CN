"""
Quant MVP API routes.
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.core.response import ok
from app.models.quant import QuantBacktestRequest, QuantStrategyCreate, QuantStrategyUpdate
from app.routers.auth_db import get_current_user
from app.services.quant_service import get_quant_service

router = APIRouter(prefix="/api/quant", tags=["quant"])


@router.get("/health", response_model=dict)
async def quant_health():
    return ok(
        {
            "module": "quant-mvp",
            "status": "ready",
            "supported_markets": ["CN"],
            "supported_frequencies": ["daily"],
        }
    )


@router.get("/templates", response_model=dict)
async def list_quant_templates():
    service = get_quant_service()
    return ok(service.list_templates())


@router.get("/strategies", response_model=dict)
async def list_quant_strategies(current_user: dict = Depends(get_current_user)):
    service = get_quant_service()
    strategies = await service.list_strategies(current_user["id"])
    return ok(strategies)


@router.post("/strategies", response_model=dict)
async def create_quant_strategy(payload: QuantStrategyCreate, current_user: dict = Depends(get_current_user)):
    try:
        service = get_quant_service()
        strategy = await service.create_strategy(current_user["id"], payload)
        return ok(strategy, "策略创建成功")
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"创建策略失败: {exc}")


@router.get("/strategies/{strategy_id}", response_model=dict)
async def get_quant_strategy(strategy_id: str, current_user: dict = Depends(get_current_user)):
    try:
        service = get_quant_service()
        strategy = await service.get_strategy(current_user["id"], strategy_id)
        if not strategy:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="策略不存在")
        return ok(strategy)
    except HTTPException:
        raise
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"获取策略失败: {exc}")


@router.put("/strategies/{strategy_id}", response_model=dict)
async def update_quant_strategy(
    strategy_id: str,
    payload: QuantStrategyUpdate,
    current_user: dict = Depends(get_current_user),
):
    try:
        service = get_quant_service()
        strategy = await service.update_strategy(current_user["id"], strategy_id, payload)
        if not strategy:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="策略不存在")
        return ok(strategy, "策略更新成功")
    except HTTPException:
        raise
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"更新策略失败: {exc}")


@router.delete("/strategies/{strategy_id}", response_model=dict)
async def delete_quant_strategy(strategy_id: str, current_user: dict = Depends(get_current_user)):
    try:
        service = get_quant_service()
        deleted = await service.delete_strategy(current_user["id"], strategy_id)
        if not deleted:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="策略不存在")
        return ok({"id": strategy_id}, "策略删除成功")
    except HTTPException:
        raise
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"删除策略失败: {exc}")


@router.post("/backtests/run", response_model=dict)
async def run_quant_backtest(payload: QuantBacktestRequest, current_user: dict = Depends(get_current_user)):
    try:
        service = get_quant_service()
        result = await service.run_backtest(current_user["id"], payload)
        return ok(result, "回测执行成功")
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"回测执行失败: {exc}")


@router.get("/backtests", response_model=dict)
async def list_quant_backtests(
    limit: int = Query(20, ge=1, le=100),
    current_user: dict = Depends(get_current_user),
):
    try:
        service = get_quant_service()
        items = await service.list_backtests(current_user["id"], limit=limit)
        return ok(items)
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"获取回测列表失败: {exc}")


@router.get("/backtests/{backtest_id}", response_model=dict)
async def get_quant_backtest(backtest_id: str, current_user: dict = Depends(get_current_user)):
    try:
        service = get_quant_service()
        item = await service.get_backtest(current_user["id"], backtest_id)
        if not item:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="回测结果不存在")
        return ok(item)
    except HTTPException:
        raise
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"获取回测结果失败: {exc}")


@router.get("/backtests/{backtest_id}/paper-preview", response_model=dict)
async def get_quant_backtest_paper_preview(backtest_id: str, current_user: dict = Depends(get_current_user)):
    try:
        service = get_quant_service()
        preview = await service.build_paper_trade_preview(current_user["id"], backtest_id)
        return ok(preview)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"生成模拟盘建议单失败: {exc}")


@router.post("/backtests/{backtest_id}/paper-signals", response_model=dict)
async def create_quant_backtest_paper_signal(backtest_id: str, current_user: dict = Depends(get_current_user)):
    try:
        service = get_quant_service()
        item = await service.create_paper_signal(current_user["id"], backtest_id)
        return ok(item, "建议单已保存")
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"保存建议单失败: {exc}")


@router.get("/paper-signals", response_model=dict)
async def list_quant_paper_signals(
    limit: int = Query(20, ge=1, le=100),
    current_user: dict = Depends(get_current_user),
):
    try:
        service = get_quant_service()
        items = await service.list_paper_signals(current_user["id"], limit=limit)
        return ok(items)
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"获取建议单列表失败: {exc}")
