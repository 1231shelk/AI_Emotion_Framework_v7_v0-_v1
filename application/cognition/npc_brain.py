"""
NPC 脑

V5 核心组件：NPC 交互判断。
"""

from typing import Any, Dict, List, Optional
import logging

from .base import BaseBrain
from application.schemas import NPCInteractionHint

logger = logging.getLogger(__name__)


class NPCBrain(BaseBrain):
    """
    NPC 脑
    
    职责：
    1. 判断是否需要 NPC 介入
    2. 选择合适的 NPC
    3. 提供对话提示
    """
    
    NPC_KEYWORDS = {
        "小明": ["小明", "明哥"],
        "小红": ["小红", "红姐"],
        "老师": ["老师", "教授"]
    }
    
    def __init__(self, llm=None, npc_manager=None):
        self.llm = llm
        self.npc_manager = npc_manager
    
    @property
    def name(self) -> str:
        return "npc"
    
    async def process(self, context: Any) -> NPCInteractionHint:
        """处理 NPC"""
        user_input = context.user_input
        nearby_npcs = context.nearby_npcs
        
        npc_id = self._detect_npc_mention(user_input)
        
        should_involve = self._should_involve(user_input, nearby_npcs, npc_id)
        
        intervention_type = self._determine_intervention(user_input)
        
        dialogue_hint = self._generate_dialogue_hint(user_input, npc_id)
        
        return NPCInteractionHint(
            should_involve_npc=should_involve,
            npc_id=npc_id,
            intervention_type=intervention_type,
            dialogue_hint=dialogue_hint
        )
    
    def _detect_npc_mention(self, text: str) -> Optional[str]:
        """检测 NPC 提及"""
        for npc_id, keywords in self.NPC_KEYWORDS.items():
            for keyword in keywords:
                if keyword in text:
                    return npc_id
        return None
    
    def _should_involve(
        self,
        text: str,
        nearby_npcs: List[Any],
        npc_id: Optional[str]
    ) -> bool:
        """判断是否需要 NPC 介入"""
        if npc_id:
            return True
        
        if nearby_npcs and any(k in text for k in ["一起", "我们", "咱们"]):
            return True
        
        return False
    
    def _determine_intervention(self, text: str) -> str:
        """确定介入类型"""
        if any(k in text for k in ["帮忙", "帮助", "协助"]):
            return "assist"
        elif any(k in text for k in ["聊天", "说话", "聊聊"]):
            return "chat"
        elif any(k in text for k in ["一起", "我们"]):
            return "join"
        else:
            return "none"
    
    def _generate_dialogue_hint(self, text: str, npc_id: Optional[str]) -> str:
        """生成对话提示"""
        if npc_id:
            return f"用户提到了 {npc_id}"
        return ""
