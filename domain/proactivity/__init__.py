"""
主动交互模块

V5 核心组件：主动消息生成。
"""

from .service import ProactiveInteractionService, ProactiveMessageCandidate
from .models import ProactiveMessage, TriggerType, TriggerCondition

__all__ = [
    "ProactiveInteractionService",
    "ProactiveMessageCandidate",
    "ProactiveMessage",
    "TriggerType",
    "TriggerCondition",
]
