"""
记忆服务

V5 核心组件：记忆存储和检索。

========================================
模块边界约束（第四次整改）
========================================

【正确定位】
memory 模块应该是：
> 独立可升级的记忆引擎

而不是：
> 最近消息缓存 + 记忆检索 + 记忆决策 + 文本拼装 的混合体

【两层概念】
第一层：会话上下文
- recent messages
- 短期上下文缓存

第二层：正式记忆
- 检索记忆
- 长期记忆
- 压缩记忆

【必须保留】
- 记忆实体 (Memory, MemoryItem)
- 记忆存储规则
- 记忆检索规则
- 记忆评分/排序
- 记忆摘要/压缩
- 分层记忆演化能力

【绝对禁止】
- 直接控制主链
- 直接生成回复
- 直接替代 recent messages 上下文
- 直接裁决工具调用
- 直接决定 world update
- 充当总控

【输出规范】
对外统一通过 memory service 暴露，输出 MemoryDecision 正式 schema。
"""

from typing import Dict, Any, Optional, List
from dataclasses import dataclass
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


@dataclass
class Message:
    """消息"""
    id: str
    role: str
    content: str
    timestamp: datetime = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()


@dataclass
class Memory:
    """记忆"""
    id: str
    content: str
    memory_type: str
    tags: List[str]
    importance: float
    timestamp: datetime = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()


class MemoryServiceInterface:
    """记忆服务接口"""
    
    def store_message(self, role: str, content: str) -> Message:
        raise NotImplementedError
    
    def get_recent_messages(self, limit: int = 10) -> List[Message]:
        raise NotImplementedError
    
    def store_memory(self, content: str, memory_type: str, tags: List[str], importance: float) -> Memory:
        raise NotImplementedError
    
    def retrieve_memories(self, query: str, limit: int = 5) -> List[Memory]:
        raise NotImplementedError


class MemoryService(MemoryServiceInterface):
    """
    记忆服务
    
    管理消息和记忆的存储与检索。
    """
    
    def __init__(self):
        self.messages: List[Message] = []
        self.memories: List[Memory] = []
        self._message_counter = 0
        self._memory_counter = 0
    
    def store_message(self, role: str, content: str) -> Message:
        """存储消息"""
        self._message_counter += 1
        message = Message(
            id=f"msg_{self._message_counter}",
            role=role,
            content=content
        )
        self.messages.append(message)
        
        if len(self.messages) > 1000:
            self.messages = self.messages[-1000:]
        
        return message
    
    def get_recent_messages(self, limit: int = 10) -> List[Message]:
        """获取最近消息"""
        return self.messages[-limit:]
    
    def store_memory(self, content: str, memory_type: str, tags: List[str], importance: float) -> Memory:
        """存储记忆"""
        self._memory_counter += 1
        memory = Memory(
            id=f"mem_{self._memory_counter}",
            content=content,
            memory_type=memory_type,
            tags=tags,
            importance=importance
        )
        self.memories.append(memory)
        
        if len(self.memories) > 500:
            self.memories = sorted(self.memories, key=lambda x: x.importance, reverse=True)[:500]
        
        return memory
    
    def retrieve_memories(self, query: str, limit: int = 5) -> List[Memory]:
        """检索记忆"""
        relevant = []
        query_lower = query.lower()
        
        for memory in self.memories:
            score = 0
            if query_lower in memory.content.lower():
                score += 0.5
            for tag in memory.tags:
                if tag.lower() in query_lower:
                    score += 0.3
            score += memory.importance * 0.2
            
            if score > 0:
                relevant.append((memory, score))
        
        relevant.sort(key=lambda x: x[1], reverse=True)
        return [m for m, s in relevant[:limit]]
