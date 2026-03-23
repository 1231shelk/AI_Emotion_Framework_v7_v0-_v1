"""
回复生成器

V6 核心组件：专门负责回复生成。

V6 改进：
- 强制注入执行结果
- 工具失败时优先走模板兜底
- 执行失败时不全靠 LLM 自由发挥
"""

from typing import Any, Dict, Optional, Callable
import logging

from application.orchestration.turn_context import TurnContext
from application.prompting.builder import PromptBuilder
from application.messaging.outbound_queue import OutboundMessage, MessageType
from datetime import datetime

logger = logging.getLogger(__name__)


class ReplyComposer:
    """
    回复生成器
    
    专门负责回复生成的组件。
    
    处理流程：
    1. 检查执行结果，决定回复策略
    2. 从 TurnContext 提取信息
    3. 构建 prompt（强制注入执行结果）
    4. 选择模型
    5. 调用 LLM 生成回复
    6. 创建 OutboundMessage
    
    V7 改进：
    - 新增世界内容判断方法
    - 支持世界出场许可机制
    
    不负责：
    - 工具执行
    - 世界更新
    - 记忆存储
    """
    
    FALLBACK_TEMPLATES = {
        "tool_failure": "抱歉，我尝试查询信息时遇到了问题。请稍后再试。",
        "tool_not_found": "抱歉，我暂时无法提供这个功能。",
        "high_support": "我理解你现在可能需要更多支持。让我来帮助你。",
        "emergency": "抱歉，我现在状态不太好，请稍后再聊。"
    }
    
    def __init__(
        self,
        prompt_builder: PromptBuilder,
        outbound_queue: Any,
        model_router: Optional[Any] = None
    ):
        self.prompt_builder = prompt_builder
        self.outbound_queue = outbound_queue
        self.model_router = model_router
    
    async def compose(
        self,
        turn_context: TurnContext,
        services: Dict[str, Any]
    ) -> tuple:
        """
        生成回复
        
        Args:
            turn_context: 轮次上下文
            services: 服务字典
            
        Returns:
            (response_text, outbound_message)
        """
        include_world_content = self._should_include_world_content(turn_context)
        expand_world_topic = self._should_expand_world_topic(turn_context)
        
        execution_result = turn_context.execution_result
        
        if execution_result and execution_result.has_tool_failures():
            logger.warning(f"工具执行失败: {execution_result.get_failed_tools()}")
            response_text = await self._compose_with_failure(turn_context, services, include_world_content, expand_world_topic)
        elif execution_result and execution_result.tool_results:
            response_text = await self._compose_with_results(turn_context, services, include_world_content, expand_world_topic)
        else:
            response_text = await self._compose_normal(turn_context, services, include_world_content, expand_world_topic)
        
        outbound_msg = self._create_outbound_message(turn_context, response_text)
        
        await self.outbound_queue.enqueue(outbound_msg)
        
        return response_text, outbound_msg
    
    async def _compose_with_failure(
        self,
        turn_context: TurnContext,
        services: Dict[str, Any],
        include_world_content: bool = False,
        expand_world_topic: bool = False
    ) -> str:
        """执行失败时的回复策略"""
        execution_result = turn_context.execution_result
        failed_tools = execution_result.get_failed_tools()
        
        for tool_name in failed_tools:
            if "not found" in str(execution_result.error or "").lower():
                return self.FALLBACK_TEMPLATES["tool_not_found"]
        
        character_context = services.get("character_context", {})
        llm = self._select_llm(turn_context, services)
        
        prompt = self.prompt_builder.build_from_turn_context(
            turn_context,
            character_context,
            include_execution_result=True,
            include_supervisor_decision=True,
            include_world_content=include_world_content,
            expand_world_topic=expand_world_topic
        )
        
        try:
            return await llm.generate(prompt)
        except Exception as e:
            logger.error(f"LLM 生成失败: {e}")
            return self.FALLBACK_TEMPLATES["tool_failure"]
    
    async def _compose_with_results(
        self,
        turn_context: TurnContext,
        services: Dict[str, Any],
        include_world_content: bool = False,
        expand_world_topic: bool = False
    ) -> str:
        """有执行结果时的回复策略"""
        character_context = services.get("character_context", {})
        llm = self._select_llm(turn_context, services)
        
        prompt = self.prompt_builder.build_from_turn_context(
            turn_context,
            character_context,
            include_execution_result=True,
            include_supervisor_decision=True,
            include_world_content=include_world_content,
            expand_world_topic=expand_world_topic
        )
        
        try:
            return await llm.generate(prompt)
        except Exception as e:
            logger.error(f"LLM 生成失败: {e}")
            return "抱歉，我暂时无法回应，请稍后再试。"
    
    async def _compose_normal(
        self,
        turn_context: TurnContext,
        services: Dict[str, Any],
        include_world_content: bool = False,
        expand_world_topic: bool = False
    ) -> str:
        """正常回复策略"""
        character_context = services.get("character_context", {})
        llm = self._select_llm(turn_context, services)
        
        prompt = self.prompt_builder.build_from_turn_context(
            turn_context,
            character_context,
            include_execution_result=True,
            include_supervisor_decision=True,
            include_world_content=include_world_content,
            expand_world_topic=expand_world_topic
        )
        
        try:
            return await llm.generate(prompt)
        except Exception as e:
            logger.error(f"LLM 生成失败: {e}")
            return "抱歉，我暂时无法回应，请稍后再试。"
    
    def _select_llm(
        self,
        turn_context: TurnContext,
        services: Dict[str, Any]
    ) -> Any:
        """选择回复模型"""
        reply_llm_getter = services.get("reply_llm")
        
        if callable(reply_llm_getter):
            return reply_llm_getter(turn_context)
        
        if self.model_router and turn_context.supervisor_decision:
            tier = turn_context.supervisor_decision.final_model_tier
            return self.model_router.get_llm_for_tier(tier)
        
        return services.get("llm")
    
    def _create_outbound_message(
        self,
        turn_context: TurnContext,
        response_text: str
    ) -> OutboundMessage:
        """创建出站消息"""
        metadata = {}
        
        if turn_context.emotion_insight:
            metadata["emotion"] = turn_context.emotion_insight.primary_emotion
        
        if turn_context.behavior_plan_v2:
            metadata["mode"] = turn_context.behavior_plan_v2.mode
        
        if turn_context.supervisor_decision:
            metadata["model_tier"] = turn_context.supervisor_decision.final_model_tier
        
        if turn_context.execution_result:
            metadata["execution_success"] = turn_context.execution_result.success
            if turn_context.execution_result.tool_results:
                metadata["tools_used"] = [r.tool_name for r in turn_context.execution_result.tool_results if r.success]
        
        return OutboundMessage(
            id=f"msg_{datetime.now().timestamp()}",
            message_type=MessageType.RESPONSE,
            content=response_text,
            metadata=metadata
        )
    
    def _should_include_world_content(self, turn_context: TurnContext) -> bool:
        """
        V7: 判断本轮最终回复是否允许带入世界内容
        
        规则：
        - 用户显式提到世界要素时，允许展开
        - 否则按模式控制
        """
        mode = getattr(turn_context, "world_expression_mode", "suppressed")
        user_text = (getattr(turn_context, "user_input", "") or "").strip()

        explicit_world_keywords = [
            "世界", "新闻", "事件", "公告", "传闻", "消息", "最近发生",
            "城里", "外面", "酒馆", "王城", "北境", "边境",
            "npc", "那个人", "那个商人", "那个老板", "那个骑士",
            "你那边", "那边怎么样", "发生什么", "有什么事"
        ]

        user_explicitly_mentions_world = any(k in user_text for k in explicit_world_keywords)

        if user_explicitly_mentions_world:
            return True

        if mode == "active":
            return True

        if mode == "contextual":
            return True

        if mode == "light":
            return True

        return False
    
    def _should_expand_world_topic(self, turn_context: TurnContext) -> bool:
        """
        V7: 判断是否允许把世界事件/新闻/NPC动态作为本轮回复的重要组成部分展开
        """
        mode = getattr(turn_context, "world_expression_mode", "suppressed")
        user_text = (getattr(turn_context, "user_input", "") or "").strip()

        explicit_expand_keywords = [
            "新闻", "最近发生什么", "最近有什么事", "有什么消息",
            "公告", "传闻", "最近怎么样", "城里发生了什么",
            "那个事件", "那件事", "边境", "王城", "外面怎么了",
            "某某人在吗", "某某人最近", "那个npc", "那个地方"
        ]

        if any(k in user_text for k in explicit_expand_keywords):
            return True
        
        if self._is_following_world_context(turn_context):
            return True

        return mode == "active"
    
    def _is_following_world_context(self, turn_context: TurnContext) -> bool:
        """
        V7: 判断用户是否在承接前文世界上下文
        
        比如：
        - "那件事后来呢"
        - "那个老板还在吗"
        - "之前那个公告"
        """
        user_text = (getattr(turn_context, "user_input", "") or "").strip()

        followup_patterns = [
            "那件事", "那个事", "后来呢", "后来怎么样",
            "上次那个", "之前那个", "那个公告", "那个消息",
            "那个老板", "那个人", "还在吗", "怎么样了"
        ]

        if any(p in user_text for p in followup_patterns):
            return True

        execution_result = getattr(turn_context, "execution_result", None)
        if execution_result and getattr(execution_result, "world_content_result", None):
            return True

        return False
