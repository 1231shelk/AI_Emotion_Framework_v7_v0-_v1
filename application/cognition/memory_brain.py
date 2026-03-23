"""
记忆脑

V5 核心组件：记忆存储决策。
"""

from typing import Any, Dict, List
import logging

from .base import BaseBrain
from application.schemas import MemoryDecision

logger = logging.getLogger(__name__)


class MemoryBrain(BaseBrain):
    """
    记忆脑
    
    职责：
    1. 判断是否需要存储记忆
    2. 确定记忆类型
    3. 生成记忆摘要
    """
    
    STORE_KEYWORDS = ["记住", "别忘了", "我喜欢", "我讨厌", "记住这个"]
    
    def __init__(self, llm=None, memory_service=None):
        self.llm = llm
        self.memory_service = memory_service
    
    @property
    def name(self) -> str:
        return "memory"
    
    async def process(self, context: Any) -> MemoryDecision:
        """处理记忆"""
        user_input = context.user_input
        
        should_store = self._should_store(user_input)
        memory_type = self._determine_type(user_input)
        importance = self._calculate_importance(user_input)
        
        return MemoryDecision(
            should_store=should_store,
            memory_type=memory_type,
            summary=user_input[:100] if should_store else "",
            tags=self._extract_tags(user_input),
            importance=importance
        )
    
    def _should_store(self, text: str) -> bool:
        """判断是否存储"""
        for keyword in self.STORE_KEYWORDS:
            if keyword in text:
                return True
        
        if len(text) > 100:
            return True
        
        return False
    
    def _determine_type(self, text: str) -> str:
        """确定记忆类型"""
        if any(k in text for k in ["我喜欢", "我讨厌", "我爱"]):
            return "preference"
        elif any(k in text for k in ["记住", "别忘了"]):
            return "instruction"
        else:
            return "episodic"
    
    def _calculate_importance(self, text: str) -> float:
        """计算重要性"""
        importance = 0.5
        
        if any(k in text for k in ["重要", "关键", "必须"]):
            importance += 0.3
        
        if any(k in text for k in ["我喜欢", "我讨厌", "我爱"]):
            importance += 0.2
        
        return min(1.0, importance)
    
    def _extract_tags(self, text: str) -> List[str]:
        """提取标签"""
        tags = []
        
        if "喜欢" in text:
            tags.append("preference")
        if "讨厌" in text:
            tags.append("dislike")
        if "重要" in text:
            tags.append("important")
        
        return tags
