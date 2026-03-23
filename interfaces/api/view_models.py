"""
API View Models

V6 新增：API 层视图模型。
解耦 API 响应与内部数据结构，避免内部 schema 演进影响 API 契约。

职责：
1. 定义 API 响应结构
2. 提供从内部对象转换的方法
3. 隐藏内部实现细节
"""

from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field


@dataclass
class EmotionalStateView:
    """情绪状态视图"""
    primary_emotion: str = "neutral"
    valence: float = 0.0
    arousal: float = 0.5
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "primary_emotion": self.primary_emotion,
            "valence": self.valence,
            "arousal": self.arousal
        }
    
    @classmethod
    def from_emotional_state(cls, emotional_state: Any) -> "EmotionalStateView":
        """从 EmotionalState 创建视图"""
        if emotional_state is None:
            return cls()
        
        dominant = getattr(emotional_state, "dominant_emotion", None)
        if callable(dominant):
            result = dominant()
            if isinstance(result, tuple) and len(result) >= 2:
                emotion_name = result[0].value if hasattr(result[0], "value") else str(result[0])
            else:
                emotion_name = "neutral"
        else:
            emotion_name = getattr(emotional_state, "primary_emotion", "neutral")
        
        return cls(
            primary_emotion=emotion_name,
            valence=getattr(emotional_state, "valence", 0.0),
            arousal=getattr(emotional_state, "arousal", 0.5)
        )


@dataclass
class WorldStateView:
    """世界状态视图"""
    energy: float = 70.0
    hunger: float = 0.0
    weather: str = "晴朗"
    location: str = "宿舍"
    time: str = "12:00"
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "energy": self.energy,
            "hunger": self.hunger,
            "weather": self.weather,
            "location": self.location,
            "time": self.time
        }
    
    @classmethod
    def from_world_state(cls, world_state: Any) -> "WorldStateView":
        """从 WorldState 创建视图"""
        if world_state is None:
            return cls()
        
        weather = "晴朗"
        if hasattr(world_state, "weather"):
            w = world_state.weather
            weather = w.value if hasattr(w, "value") else str(w)
        
        location = ""
        if hasattr(world_state, "location"):
            loc = world_state.location
            location = getattr(loc, "name", str(loc)) if loc else ""
        
        time_str = "12:00"
        if hasattr(world_state, "time"):
            t = world_state.time
            time_str = t.strftime("%H:%M") if hasattr(t, "strftime") else str(t)
        
        return cls(
            energy=getattr(world_state, "energy", 70.0),
            hunger=getattr(world_state, "hunger", 0.0),
            weather=weather,
            location=location,
            time=time_str
        )


@dataclass
class ChatResponseView:
    """聊天响应视图"""
    reply: str
    emotional_state: Optional[EmotionalStateView] = None
    world_state: Optional[WorldStateView] = None
    pending_count: int = 0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "reply": self.reply,
            "emotional_state": self.emotional_state.to_dict() if self.emotional_state else None,
            "world_state": self.world_state.to_dict() if self.world_state else None,
            "pending_count": self.pending_count
        }
    
    @classmethod
    def from_agent_response(
        cls,
        response: Any,
        pending_count: int = 0
    ) -> "ChatResponseView":
        """从 AgentResponse 创建视图"""
        emotional_view = None
        if hasattr(response, "emotional_state") and response.emotional_state:
            emotional_view = EmotionalStateView.from_emotional_state(response.emotional_state)
        
        world_view = None
        if hasattr(response, "world_state") and response.world_state:
            world_view = WorldStateView.from_world_state(response.world_state)
        
        return cls(
            reply=getattr(response, "text", ""),
            emotional_state=emotional_view,
            world_state=world_view,
            pending_count=pending_count
        )


@dataclass
class AgentStateView:
    """Agent 状态视图"""
    is_running: bool = False
    conversation_id: str = ""
    tools_available: List[str] = field(default_factory=list)
    npc_manager_enabled: bool = False
    world_content_enabled: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "is_running": self.is_running,
            "conversation_id": self.conversation_id,
            "tools_available": self.tools_available,
            "npc_manager_enabled": self.npc_manager_enabled,
            "world_content_enabled": self.world_content_enabled
        }
    
    @classmethod
    def from_agent_state(cls, state: Dict[str, Any]) -> "AgentStateView":
        """从 agent state 创建视图"""
        return cls(
            is_running=state.get("is_running", False),
            conversation_id=state.get("conversation_id", ""),
            tools_available=state.get("tools_available", []),
            npc_manager_enabled=state.get("npc_manager_enabled", False),
            world_content_enabled=state.get("world_content_enabled", False)
        )
