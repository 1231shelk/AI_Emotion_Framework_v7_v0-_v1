"""
记忆相关 Schema

V6 统一字段体系：
- should_store: 是否存储
- memory_type: 记忆类型
- summary: 摘要
- tags: 标签列表
- importance: 重要性（0-1）

第二次整改：
- 补充 from_dict() 方法
"""

from typing import Any, Dict, List
from dataclasses import dataclass


@dataclass
class MemoryDecision:
    """
    记忆决策
    
    来自 MemoryBrain 的输出，包含记忆存储决策。
    
    统一字段说明：
    - should_store: 是否应该存储
    - memory_type: 记忆类型（episodic/semantic/procedural）
    - summary: 记忆摘要
    - tags: 标签列表
    - importance: 重要性（0-1）
    """
    should_store: bool
    memory_type: str
    summary: str
    tags: List[str]
    importance: float
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "should_store": self.should_store,
            "memory_type": self.memory_type,
            "summary": self.summary,
            "tags": self.tags,
            "importance": self.importance
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MemoryDecision":
        return cls(
            should_store=data.get("should_store", False),
            memory_type=data.get("memory_type", "episodic"),
            summary=data.get("summary", ""),
            tags=data.get("tags", []),
            importance=data.get("importance", 0.5)
        )
