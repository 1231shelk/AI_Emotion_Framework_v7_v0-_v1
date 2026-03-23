"""
虚拟世界事件模型

定义虚拟世界的事件数据结构。
"""

from typing import Dict, Any
from dataclasses import dataclass
from datetime import datetime

from domain.virtual_world.state import Location


@dataclass
class VirtualEvent:
    """
    虚拟事件
    
    Attributes:
        id: 事件ID
        type: 事件类型
        description: 事件描述
        location: 事件位置
        timestamp: 事件时间
        impact: 事件影响
    """
    id: str
    type: str
    description: str
    location: Location
    timestamp: float
    impact: Dict[str, Any]
    
    def to_dict(self) -> Dict[str, Any]:
        """
        转换为字典
        """
        return {
            "id": self.id,
            "type": self.type,
            "description": self.description,
            "location": self.location.to_dict(),
            "timestamp": self.timestamp,
            "impact": self.impact
        }


EVENT_IMPACTS = {
    "weather_change": {
        "emotion": {"valence": 0.1, "arousal": 0.2}
    },
    "activity_change": {
        "energy": -5.0
    },
    "social_encounter": {
        "emotion": {"valence": 0.3, "arousal": 0.2},
        "energy": -2.0
    },
    "environmental_change": {
        "emotion": {"valence": 0.1, "arousal": 0.1}
    }
}

EVENT_DESCRIPTIONS = {
    "weather_change": "天气突然变化了",
    "activity_change": "你决定开始新的活动",
    "social_encounter": "你遇到了一个朋友",
    "environmental_change": "周围的环境发生了变化"
}
