"""
世界脑

V6 核心组件：世界状态提案和内容判断。

改进：
1. LLM 优先输出结构化提案
2. Fallback 简化为最保守输出
3. 不再依赖关键词表驱动
4. 单一结构返回（移除 side-effect）
5. 默认时间推进为 0
"""

from typing import Any, Dict, List, Optional
import logging
import json

from .base import BaseBrain
from application.schemas import (
    WorldUpdateProposal,
    WorldContentProposal,
    WorldBrainOutput
)

logger = logging.getLogger(__name__)


WORLD_SCHEMA = {
    "type": "object",
    "properties": {
        "time_advance_minutes": {"type": "integer", "minimum": 0, "maximum": 1440},
        "suggested_location": {"type": "string"},
        "npc_context_hint": {"type": "string"},
        "world_commit_needed": {"type": "boolean"},
        "user_is_asking_world_content": {"type": "boolean"},
        "content_types_needed": {
            "type": "array",
            "items": {"type": "string"}
        },
        "content_category": {"type": "string"},
        "retrieval_query": {"type": "string"},
        "change_trigger": {"type": "string"},
        "confidence": {"type": "number"},
        "reasoning": {"type": "string"}
    },
    "required": ["time_advance_minutes", "world_commit_needed"]
}


class WorldBrain(BaseBrain):
    """
    世界脑
    
    V6 职责：
    1. 提出世界状态更新建议
    2. 判断用户是否询问世界内容
    3. 提供世界上下文提示
    
    改进：
    - LLM 优先输出结构化提案
    - Fallback 简化为最保守输出
    - 不再依赖关键词表驱动
    - 单一结构返回
    - 默认时间推进为 0
    """
    
    def __init__(self, llm=None, world_service=None, world_content_service=None):
        self.llm = llm
        self.world_service = world_service
        self.world_content_service = world_content_service
    
    @property
    def name(self) -> str:
        return "world"
    
    async def process(self, context: Any) -> WorldBrainOutput:
        """处理世界"""
        if self.llm:
            try:
                proposal = await self._llm_decide(context)
                if proposal:
                    return self._build_output_from_llm(proposal)
            except Exception as e:
                logger.warning(f"LLM 世界决策失败，使用 fallback: {e}")
        
        return self._fallback_decide()
    
    async def _llm_decide(self, context: Any) -> Optional[Dict[str, Any]]:
        """LLM 结构化决策"""
        prompt = self._build_decision_prompt(context)
        
        try:
            response = await self.llm.generate(prompt)
            
            return self._parse_llm_response(response)
        except Exception as e:
            logger.error(f"LLM 世界决策解析失败: {e}")
        
        return None
    
    def _build_decision_prompt(self, context: Any) -> str:
        """
        构建决策提示
        
        V7 改进：
        - 添加更明确的判断要求
        - 添加最近事件摘要
        - 添加当前世界内容摘要
        - 明确区分现实聊天和世界信息查询
        """
        world_summary = ""
        if context.world_state:
            world_summary = f"""
当前世界状态：
- 能量: {getattr(context.world_state, 'energy', 70.0):.0f}%
- 饥饿: {getattr(context.world_state, 'hunger', 0.0):.0f}%
- 位置: {context.get_location_name() or '宿舍'}
"""
        
        recent_events_summary = "无最近事件"
        if getattr(context, "recent_events", None):
            lines = []
            for evt in context.recent_events[:3]:
                title = getattr(evt, "title", None) or str(evt)
                lines.append(f"- {title}")
            recent_events_summary = "最近事件：\n" + "\n".join(lines)
        
        world_content_summary = "无现有世界内容"
        if getattr(context, "world_content_items", None):
            lines = []
            for item in context.world_content_items[:3]:
                title = getattr(item, "title", None) or str(item)
                lines.append(f"- {title}")
            world_content_summary = "现有世界内容：\n" + "\n".join(lines)
        
        return f"""请分析以下对话并输出世界更新提案。

用户输入: {context.user_input}

{world_summary}

{recent_events_summary}

{world_content_summary}

请特别判断以下几类需求：
1. 用户是否在询问世界新闻、近期动态、最近发生的事
2. 用户是否在询问某个地点/区域的事件进展
3. 用户是否在询问公告、传闻、简报、天气、城市消息
4. 用户是否只是普通聊天或情感倾诉，此时不要错误地判定为需要读取世界内容

重要：如果用户没有主动涉及虚拟世界、地点、NPC、事件、新闻、公告等内容，且主要是在进行现实聊天或情绪表达，请优先避免触发世界内容读取。

请输出 JSON 格式的世界提案，包含以下字段：
- time_advance_minutes: 时间推进分钟数 (0-1440)，默认为 0，只有明确提到时间变化时才推进
- suggested_location: 建议移动到的位置 (可选)
- npc_context_hint: NPC 上下文提示
- world_commit_needed: 是否需要世界更新 (true/false)
- user_is_asking_world_content: 用户是否询问世界内容 (true/false)
- content_types_needed: 需要的内容类型数组 (bulletin/rumor/brief/weather_feed)
- content_category: 内容分类
- retrieval_query: 检索查询
- change_trigger: 变化触发类型 (explicit_user_intent/implicit_context/ambient_progression/fallback/none)
- confidence: 置信度 (0-1)
- reasoning: 决策理由

重要：默认情况下 time_advance_minutes 应为 0，不要随意推进时间。

只输出 JSON，不要其他内容。"""
    
    def _parse_llm_response(self, response: str) -> Optional[Dict[str, Any]]:
        """解析 LLM 响应"""
        try:
            json_str = response.strip()
            if json_str.startswith("```json"):
                json_str = json_str[7:]
            if json_str.startswith("```"):
                json_str = json_str[3:]
            if json_str.endswith("```"):
                json_str = json_str[:-3]
            
            return json.loads(json_str.strip())
        except json.JSONDecodeError:
            return None
    
    def _build_output_from_llm(self, proposal: Dict[str, Any]) -> WorldBrainOutput:
        """从 LLM 输出构建 WorldBrainOutput"""
        world_update = WorldUpdateProposal(
            time_advance_minutes=proposal.get("time_advance_minutes", 0),
            suggested_location=proposal.get("suggested_location"),
            npc_context_hint=proposal.get("npc_context_hint", ""),
            world_commit_needed=proposal.get("world_commit_needed", False),
            reasoning=proposal.get("reasoning", ""),
            change_trigger=proposal.get("change_trigger", "none"),
            confidence=proposal.get("confidence", 0.5)
        )
        
        content_proposal = None
        if proposal.get("user_is_asking_world_content"):
            content_proposal = WorldContentProposal(
                user_is_asking_world_content=True,
                content_types_needed=proposal.get("content_types_needed", []),
                content_category=proposal.get("content_category", ""),
                retrieval_query=proposal.get("retrieval_query", "")
            )
        
        should_apply = world_update.world_commit_needed and world_update.confidence >= 0.5
        should_read = content_proposal is not None and content_proposal.user_is_asking_world_content
        
        return WorldBrainOutput(
            world_update_proposal=world_update,
            world_content_proposal=content_proposal,
            should_apply_update=should_apply,
            should_read_world_content=should_read
        )
    
    def _fallback_decide(self) -> WorldBrainOutput:
        """
        Fallback 最保守输出
        
        V6 简化：只返回最保守的世界输出
        - 不推进时间
        - 不更新位置
        - 不读取世界内容
        - confidence=0.3
        """
        world_update = WorldUpdateProposal(
            time_advance_minutes=0,
            suggested_location=None,
            npc_context_hint="",
            world_commit_needed=False,
            reasoning="fallback: 无效 LLM 世界输出的最保守提案",
            change_trigger="fallback",
            confidence=0.3
        )
        
        content_proposal = WorldContentProposal(
            user_is_asking_world_content=False,
            content_types_needed=[],
            content_category="",
            retrieval_query=""
        )
        
        return WorldBrainOutput(
            world_update_proposal=world_update,
            world_content_proposal=content_proposal,
            should_apply_update=False,
            should_read_world_content=False
        )
