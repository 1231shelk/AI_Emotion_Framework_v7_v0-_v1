"""
层级记忆模型

定义记忆相关的数据结构
"""

from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime


class MemoryType(Enum):
    """记忆类型枚举"""
    EPISODIC = "episodic"
    SEMANTIC = "semantic"
    WORKING = "working"
    PROCEDURAL = "procedural"


class MemoryImportance(Enum):
    """记忆重要性级别"""
    CRITICAL = 5
    HIGH = 4
    MEDIUM = 3
    LOW = 2
    TRIVIAL = 1


@dataclass
class Memory:
    """记忆条目"""
    id: str
    type: MemoryType
    content: str
    importance: MemoryImportance
    timestamp: datetime
    access_count: int = 0
    last_accessed: datetime = field(default_factory=datetime.now)
    tags: List[str] = field(default_factory=list)
    embedding: Optional[List[float]] = None
    related_memories: List[str] = field(default_factory=list)
    decay_rate: float = 0.1
    emotional_context: Optional[Dict[str, float]] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "type": self.type.value,
            "content": self.content,
            "importance": self.importance.value,
            "timestamp": self.timestamp.isoformat(),
            "access_count": self.access_count,
            "last_accessed": self.last_accessed.isoformat(),
            "tags": self.tags,
            "decay_rate": self.decay_rate,
            "emotional_context": self.emotional_context
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Memory":
        return cls(
            id=data["id"],
            type=MemoryType(data["type"]),
            content=data["content"],
            importance=MemoryImportance(data["importance"]),
            timestamp=datetime.fromisoformat(data["timestamp"]),
            access_count=data.get("access_count", 0),
            last_accessed=datetime.fromisoformat(data["last_accessed"]) if data.get("last_accessed") else datetime.now(),
            tags=data.get("tags", []),
            decay_rate=data.get("decay_rate", 0.1),
            emotional_context=data.get("emotional_context")
        )
