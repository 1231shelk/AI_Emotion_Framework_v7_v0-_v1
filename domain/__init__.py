"""
领域层

V6 核心组件：领域模型和服务。

变更：
- 移除 domain.decision 的 Decision, BehaviorContext（已废弃）
- ActionType 从 application.orchestration.action_types 导入
"""

from application.orchestration.action_types import ActionType
from domain.emotion import EmotionService, EmotionalState
from domain.memory import MemoryService, Message, Memory
from domain.virtual_world import VirtualWorldService, WorldState
from domain.proactivity import ProactiveInteractionService
from domain.tools import BaseTool, ToolResult

__all__ = [
    "ActionType",
    "EmotionService",
    "EmotionalState",
    "MemoryService",
    "Message",
    "Memory",
    "VirtualWorldService",
    "WorldState",
    "ProactiveInteractionService",
    "BaseTool",
    "ToolResult"
]
