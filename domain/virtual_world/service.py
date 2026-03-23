"""
虚拟世界服务

V5 核心组件：世界状态管理。

========================================
模块边界约束（第四次整改）
========================================

【正确定位】
virtual_world 模块只做一件事：
> 管理虚拟世界真实状态

【必须保留】
- 世界时间 (WorldTime)
- 地点/场景 (Location)
- 环境状态 (WorldState)
- 世界事件状态 (WorldEvent)
- snapshot()
- advance_time()
- set_location()
- apply_changes()

【绝对禁止】
- 直接抓现实新闻
- 直接生成给用户看的世界新闻文案
- 直接触发主动消息
- 直接承担世界内容转译
- 直接决定回复内容

【修改规则】
以后谁想真正修改世界，都必须：
1. 先形成 ExecutablePlan.world_updates
2. 再经过 Executor
3. 最终调用 virtual world service

【输出规范】
世界状态变成唯一可信真相源。
"""

from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, time
import logging
import random

logger = logging.getLogger(__name__)


class Weather(Enum):
    """天气类型"""
    SUNNY = "晴朗"
    CLOUDY = "多云"
    RAINY = "下雨"
    SNOWY = "下雪"
    WINDY = "大风"


@dataclass
class Location:
    """位置"""
    name: str
    description: str = ""


@dataclass
class WorldState:
    """世界状态"""
    energy: float = 70.0
    hunger: float = 0.0
    boredom: float = 0.0
    
    weather: Weather = Weather.SUNNY
    temperature: float = 22.0
    
    location: Location = None
    time: time = None
    
    def __post_init__(self):
        if self.location is None:
            self.location = Location(name="宿舍")
        if self.time is None:
            self.time = time(12, 0)


@dataclass
class WorldEvent:
    """世界事件"""
    id: str
    event_type: str
    description: str
    timestamp: datetime = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()


class VirtualWorldService:
    """
    虚拟世界服务
    
    管理世界状态和事件。
    """
    
    def __init__(self):
        self.state = WorldState()
        self.events: List[WorldEvent] = []
        self._event_counter = 0
    
    def get_world_state(self) -> WorldState:
        """获取世界状态"""
        return self.state
    
    def update_world_state(self, time_advance: float = 1.0) -> WorldState:
        """更新世界状态"""
        self.state.energy = max(0, min(100, self.state.energy - random.uniform(0.5, 2.0)))
        self.state.hunger = max(0, min(100, self.state.hunger + random.uniform(0.5, 1.5)))
        
        current_minutes = self.state.time.hour * 60 + self.state.time.minute
        new_minutes = (current_minutes + int(time_advance)) % (24 * 60)
        self.state.time = time(new_minutes // 60, new_minutes % 60)
        
        if random.random() < 0.1:
            self.state.weather = random.choice(list(Weather))
        
        return self.state
    
    def add_event(self, event_type: str, description: str) -> WorldEvent:
        """添加事件"""
        self._event_counter += 1
        event = WorldEvent(
            id=f"evt_{self._event_counter}",
            event_type=event_type,
            description=description
        )
        self.events.append(event)
        
        if len(self.events) > 100:
            self.events = self.events[-100:]
        
        return event
    
    def get_recent_events(self, limit: int = 5) -> List[WorldEvent]:
        """获取最近事件"""
        return self.events[-limit:]
    
    def set_location(self, location_name: str) -> None:
        """设置位置"""
        self.state.location = Location(name=location_name)
    
    def restore_energy(self, amount: float = 30.0) -> None:
        """恢复能量"""
        self.state.energy = min(100, self.state.energy + amount)
    
    def reduce_hunger(self, amount: float = 50.0) -> None:
        """减少饥饿"""
        self.state.hunger = max(0, self.state.hunger - amount)
