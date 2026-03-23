"""
记忆领域模型

定义记忆相关的数据结构和接口。
"""

from typing import Dict, List, Optional, Any, TYPE_CHECKING
from dataclasses import dataclass
from datetime import datetime

if TYPE_CHECKING:
    from domain.emotion.models import EmotionalState


@dataclass
class MemoryItem:
    """
    记忆项
    
    Attributes:
        id: 记忆ID
        content: 记忆内容
        role: 角色（human或ai）
        emotional_state: 情感状态（对象形式）
        timestamp: 时间戳
        metadata: 元数据
    """
    id: str
    content: str
    role: str
    emotional_state: Optional["EmotionalState"] = None
    timestamp: float = 0.0
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}
    
    def to_dict(self) -> Dict[str, Any]:
        """
        转换为字典
        
        Returns:
            字典表示
        """
        return {
            "id": self.id,
            "content": self.content,
            "role": self.role,
            "emotional_state": self.emotional_state.to_dict() if self.emotional_state else None,
            "timestamp": self.timestamp,
            "metadata": self.metadata
        }


Memory = MemoryItem


@dataclass
class MemoryEvent:
    """
    记忆事件
    
    Attributes:
        memory: 记忆
        event_type: 事件类型
        timestamp: 时间戳
    """
    memory: MemoryItem
    event_type: str
    timestamp: float
