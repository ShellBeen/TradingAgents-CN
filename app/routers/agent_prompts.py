"""
分析师提示词管理 API
提供默认提示词查询接口
"""

from fastapi import APIRouter
from typing import Dict, Any

from tradingagents.agents.default_prompts import get_all_default_prompts

router = APIRouter()


@router.get("/defaults", response_model=Dict[str, Any])
async def get_default_agent_prompts():
    """获取所有分析师的默认提示词模板"""
    prompts = get_all_default_prompts()
    return {
        "success": True,
        "data": prompts,
        "message": "获取默认提示词成功"
    }
