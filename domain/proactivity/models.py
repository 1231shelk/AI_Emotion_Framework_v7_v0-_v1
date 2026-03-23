"""
主动交互领域模型

定义主动交互相关的数据结构和接口。
"""

from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from enum import Enum


class TriggerType(Enum):
    """触发类型"""
    IDLE = "idle"  # 空闲触发
    EMOTION = "emotion"  # 情感触发
    TIME = "time"  # 时间触发
    VIRTUAL_EVENT = "virtual_event"  # 虚拟事件触发
    TYPING = "typing"  # 打字触发


@dataclass
class ProactiveMessage:
    """
    主动消息
    
    Attributes:
        content: 消息内容
        trigger_type: 触发类型
        priority: 优先级
        timestamp: 时间戳
    """
    content: str
    trigger_type: TriggerType
    priority: int  # 1-10，10最高
    timestamp: float


@dataclass
class TriggerCondition:
    """
    触发条件
    
    Attributes:
        trigger_type: 触发类型
        priority: 优先级
        cooldown: 冷却时间（秒）
        last_trigger_time: 上次触发时间
    """
    trigger_type: TriggerType
    priority: int
    cooldown: int
    last_trigger_time: float = 0.0
    
    def should_trigger(self, context: Dict[str, Any]) -> bool:
        """
        判断是否应该触发
        
        Args:
            context: 上下文信息
            
        Returns:
            是否应该触发
        """
        raise NotImplementedError