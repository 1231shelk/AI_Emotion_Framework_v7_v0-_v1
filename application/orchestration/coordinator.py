"""
Agent 协调器

核心组件：门面协调器。

职责：
1. start() / stop() 生命周期
2. handle_user_input() 入口 - 委托给 TurnOrchestrator
3. get_state() 状态查询
4. 组装各个子组件

服务持有分工：
- Coordinator 持有：LLM、工具、NPC管理器、角色配置
- Orchestrator 持有：BrainRegistry、PromptBuilder、OutboundQueue
- Coordinator 通过 services 字典传递服务给 Orchestrator

不负责：
- 具体编排逻辑（由 TurnOrchestrator 负责）
- 后台任务（由 BackgroundRuntime 负责）
- 事件订阅（由 EventBridge 负责）
"""

from typing import Dict, Any, Optional, List
import logging
import asyncio
from datetime import datetime

from domain.emotion.service import EmotionService
from domain.memory.service import MemoryServiceInterface
from domain.virtual_world.service import VirtualWorldService
from domain.proactivity.service import ProactiveInteractionService
from domain.tools import BaseTool
from domain.npc import NPCManager
from infrastructure.llm.base import BaseLLM
from infrastructure.events.bus import global_event_bus, EventType

from application.orchestration.turn_orchestrator import TurnOrchestrator
from application.orchestration.background_runtime import BackgroundRuntime
from application.orchestration.event_bridge import EventBridge
from application.orchestration.turn_context import TurnContext
from application.cognition import BrainRegistry
from application.cognition.model_router import ModelRouter
from application.prompting.builder import PromptBuilder
from application.messaging.outbound_queue import OutboundQueue
from application.messaging.response_models import AgentResponse

logger = logging.getLogger(__name__)


class AgentCoordinator:
    """
    Agent 协调器
    
    门面协调器：
    - 组装子组件
    - 管理生命周期
    - 委托编排给 TurnOrchestrator
    
    服务持有分工：
    - 本类持有：LLM、工具、NPC管理器、角色配置、领域服务
    - TurnOrchestrator 持有：BrainRegistry、PromptBuilder、OutboundQueue
    - 通过 services 字典传递给 Orchestrator
    
    子组件：
    - TurnOrchestrator: 轮次编排（主流程）
    - BackgroundRuntime: 后台任务
    - EventBridge: 事件桥接
    """
    
    def __init__(
        self,
        llm: BaseLLM,
        emotion_service: EmotionService,
        memory_service: MemoryServiceInterface,
        virtual_world_service: VirtualWorldService,
        proactive_service: ProactiveInteractionService,
        character_context: Optional[Dict[str, Any]] = None,
        prompt_builder: Optional[PromptBuilder] = None,
        tools: Optional[Dict[str, BaseTool]] = None,
        npc_manager: Optional[NPCManager] = None,
        model_router: Optional[ModelRouter] = None,
        brain_llms: Optional[Dict[str, BaseLLM]] = None,
        reply_llm: Optional[BaseLLM] = None,
        world_content_service=None,
        reality_feed_service=None
    ):
        self.llm = llm
        self.emotion_service = emotion_service
        self.memory_service = memory_service
        self.virtual_world_service = virtual_world_service
        self.proactive_service = proactive_service
        self.character_context = character_context or {}
        self.tools = tools or {}
        self.npc_manager = npc_manager
        self.model_router = model_router
        self.brain_llms = brain_llms or {}
        self.reply_llm = reply_llm or llm
        self.world_content_service = world_content_service
        self.reality_feed_service = reality_feed_service
        
        self.prompt_builder = prompt_builder or PromptBuilder(style="friendly")
        
        self.brain_registry = BrainRegistry()
        self._setup_brains()
        
        self.outbound_queue = OutboundQueue(memory_service=memory_service)
        
        self.turn_orchestrator = TurnOrchestrator(
            brain_registry=self.brain_registry,
            prompt_builder=self.prompt_builder,
            outbound_queue=self.outbound_queue,
            world_content_service=world_content_service,
            reality_feed_service=reality_feed_service,
            tools=self.tools,
            world_service=virtual_world_service
        )
        
        self.background_runtime = BackgroundRuntime(
            world_service=virtual_world_service,
            proactive_service=proactive_service
        )
        
        self.event_bridge = EventBridge()
        self._setup_events()
        
        self.is_running = False
        self.current_conversation_id = None
        self.last_interaction_time = datetime.now().timestamp()
        
        logger.info("AgentCoordinator 初始化完成")
    
    def _setup_brains(self) -> None:
        """设置六脑系统"""
        from application.cognition import (
            EmotionBrain, MemoryBrain, WorldBrain,
            NPCBrain, BehaviorBrain, SupervisorBrain
        )
        
        emotion_llm = self.brain_llms.get("emotion", self.llm)
        self.brain_registry.register(
            EmotionBrain(llm=emotion_llm, emotion_service=self.emotion_service),
            priority=10
        )
        
        memory_llm = self.brain_llms.get("memory", self.llm)
        self.brain_registry.register(
            MemoryBrain(llm=memory_llm, memory_service=self.memory_service),
            priority=20
        )
        
        world_llm = self.brain_llms.get("world", self.llm)
        self.brain_registry.register(
            WorldBrain(llm=world_llm, world_service=self.virtual_world_service, 
                      world_content_service=self.world_content_service),
            priority=30
        )
        
        npc_llm = self.brain_llms.get("npc", self.llm)
        self.brain_registry.register(
            NPCBrain(llm=npc_llm, npc_manager=self.npc_manager),
            priority=40
        )
        
        behavior_llm = self.brain_llms.get("behavior", self.llm)
        self.brain_registry.register(
            BehaviorBrain(llm=behavior_llm),
            priority=50
        )
        
        supervisor_llm = self.brain_llms.get("supervisor", self.llm)
        self.brain_registry.register(
            SupervisorBrain(llm=supervisor_llm, character_config=self.character_context),
            priority=100
        )
        
        logger.info(f"六脑系统初始化完成: {self.brain_registry.list_brains()}")
    
    def _setup_events(self) -> None:
        """设置事件处理器"""
        self.event_bridge.register(EventType.MESSAGE_RECEIVED, self._on_message_received)
        self.event_bridge.register(EventType.MESSAGE_SENT, self._on_message_sent)
        self.event_bridge.register(EventType.EMOTION_UPDATED, self._on_emotion_updated)
        self.event_bridge.register(EventType.PROACTIVE_TRIGGERED, self._on_proactive_triggered)
    
    def _on_message_received(self, message) -> None:
        self.last_interaction_time = datetime.now().timestamp()
        self.proactive_service.update_last_interaction()
    
    def _on_message_sent(self, message) -> None:
        self.last_interaction_time = datetime.now().timestamp()
    
    def _on_emotion_updated(self, emotional_state) -> None:
        logger.debug(f"情绪更新: {emotional_state}")
    
    def _on_proactive_triggered(self, data) -> None:
        logger.info(f"主动消息触发: {data}")
    
    async def start(self) -> None:
        """启动系统"""
        if self.is_running:
            return
        
        self.is_running = True
        self.current_conversation_id = f"conv_{datetime.now().timestamp()}"
        
        self.event_bridge.bind()
        await self.background_runtime.start()
        
        self.event_bridge.publish(EventType.SYSTEM_STARTED, {
            "conversation_id": self.current_conversation_id
        })
        
        logger.info(f"AgentCoordinator 启动，会话 ID: {self.current_conversation_id}")
    
    async def stop(self) -> None:
        """停止系统"""
        if not self.is_running:
            return
        
        self.is_running = False
        
        await self.background_runtime.stop()
        self.event_bridge.unbind()
        
        self.event_bridge.publish(EventType.SYSTEM_STOPPED, {
            "conversation_id": self.current_conversation_id
        })
        
        logger.info("AgentCoordinator 停止")
    
    async def handle_user_input(
        self,
        user_input: str,
        context: Optional[Dict[str, Any]] = None
    ) -> AgentResponse:
        """
        处理用户输入
        
        主入口方法，委托给 TurnOrchestrator
        """
        if not self.is_running:
            await self.start()
        
        self.last_interaction_time = datetime.now().timestamp()
        self.proactive_service.update_last_interaction()
        
        turn_context = TurnContext()
        
        user_message = self.memory_service.store_message(
            role="human",
            content=user_input
        )
        turn_context.set_user_input(user_input, user_message.id)
        
        services = self._build_services_dict()
        
        response_text, outbound_msg = await self.turn_orchestrator.orchestrate(
            user_input=user_input,
            turn_context=turn_context,
            services=services
        )
        
        self.event_bridge.publish(EventType.MESSAGE_SENT, outbound_msg)
        
        return AgentResponse(
            text=response_text,
            world_state=turn_context.world_state,
            recent_messages_count=len(turn_context.recent_messages),
            relevant_memories_count=len(turn_context.relevant_memories),
            response_message_id=outbound_msg.id,
            delivery_required=True,
            emotion_insight=turn_context.emotion_insight.to_dict() if turn_context.emotion_insight else None,
            memory_decision=turn_context.memory_decision.to_dict() if turn_context.memory_decision else None,
            world_update_proposal=turn_context.world_update_proposal.to_dict() if turn_context.world_update_proposal else None,
            npc_interaction_hint=turn_context.npc_interaction_hint.to_dict() if turn_context.npc_interaction_hint else None,
            behavior_plan_v2=turn_context.behavior_plan_v2.to_dict() if turn_context.behavior_plan_v2 else None,
            supervisor_decision=turn_context.supervisor_decision.to_dict() if turn_context.supervisor_decision else None,
            execution_result=turn_context.execution_result.to_dict() if turn_context.execution_result else None,
            world_changes=turn_context.world_changes,
            debug={
                "phase": turn_context.phase,
                "model_tier": turn_context.supervisor_decision.final_model_tier if turn_context.supervisor_decision else None,
                "trace": turn_context.execution_result.trace if turn_context.execution_result else [],
                "warnings": turn_context.execution_result.warnings if turn_context.execution_result else []
            },
            _turn_context=turn_context
        )
    
    def _build_services_dict(self) -> Dict[str, Any]:
        """构建服务字典"""
        return {
            "llm": self.llm,
            "reply_llm": self._select_reply_llm,
            "emotion_service": self.emotion_service,
            "memory_service": self.memory_service,
            "virtual_world_service": self.virtual_world_service,
            "npc_manager": self.npc_manager,
            "tools": self.tools,
            "character_context": self.character_context,
            "model_router": self.model_router
        }
    
    def _select_reply_llm(self, turn_context: TurnContext) -> BaseLLM:
        """根据 Supervisor 决策选择回复模型"""
        llm = self.reply_llm
        
        if turn_context.supervisor_decision and self.model_router:
            tier = getattr(turn_context.supervisor_decision, "final_model_tier", "standard")
            if tier == "fast":
                llm = self.model_router.get_cheap_llm()
            elif tier == "premium":
                llm = self.model_router.get_top_llm()
        
        return llm
    
    def get_agent_state(self) -> Dict[str, Any]:
        """获取 Agent 状态"""
        return {
            "is_running": self.is_running,
            "conversation_id": self.current_conversation_id,
            "tools_available": list(self.tools.keys()),
            "npc_manager_enabled": self.npc_manager is not None,
            "world_content_enabled": self.world_content_service is not None,
            "last_interaction": self.last_interaction_time,
            "background_runtime": self.background_runtime.get_status()
        }
    
    def get_pending_messages(self, limit: int = 20) -> List[Dict[str, Any]]:
        """获取待发送消息"""
        messages = self.outbound_queue.get_pending(limit)
        return [
            {
                "id": msg.id,
                "message_type": msg.message_type.value,
                "content": msg.content
            }
            for msg in messages
        ]
    
    async def mark_message_delivered(self, message_id: str) -> bool:
        """标记消息已发送"""
        return await self.outbound_queue.mark_delivered(message_id)
