"""
层级记忆适配器

将 HierarchicalMemoryManager 适配为 MemoryServiceInterface
"""

from typing import Dict, Any, Optional, List
from datetime import datetime
import logging

from domain.memory.service import MemoryServiceInterface
from domain.memory.models import MemoryItem
from domain.memory.hierarchical.models import Memory, MemoryType, MemoryImportance

logger = logging.getLogger(__name__)


class HierarchicalMemoryAdapter(MemoryServiceInterface):
    """
    层级记忆适配器
    
    将 HierarchicalMemoryManager 适配为统一接口，
    外部调用者无需关心底层是简单列表还是层级记忆。
    """
    
    def __init__(self, hierarchical_manager):
        """
        初始化适配器
        
        Args:
            hierarchical_manager: HierarchicalMemoryManager 实例
        """
        self.manager = hierarchical_manager
        self._id_mapping: Dict[str, str] = {}
    
    def store_message(self, role: str, content: str, 
                     emotional_state: Optional[Any] = None,
                     metadata: Optional[Dict[str, Any]] = None) -> MemoryItem:
        """
        存储消息
        
        将消息存储为情景记忆
        """
        full_content = f"[{role}]: {content}"
        
        tags = ["对话", role]
        if metadata and metadata.get("tags"):
            tags.extend(metadata["tags"])
        
        emotional_context = None
        if emotional_state:
            emotional_context = {
                "valence": getattr(emotional_state, 'valence', 0.0),
                "arousal": getattr(emotional_state, 'arousal', 0.5)
            }
        
        importance = MemoryImportance.MEDIUM
        if metadata and metadata.get("important"):
            importance = MemoryImportance.HIGH
        
        memory_id = self.manager.add_memory(
            content=full_content,
            memory_type=MemoryType.EPISODIC,
            importance=importance,
            tags=tags,
            emotional_context=emotional_context
        )
        
        item_id = f"msg_{datetime.now().timestamp()}"
        self._id_mapping[item_id] = memory_id
        
        return MemoryItem(
            id=item_id,
            role=role,
            content=content,
            timestamp=datetime.now().timestamp(),
            emotional_state=emotional_state,
            metadata=metadata
        )
    
    def get_recent_messages(self, limit: int = 10) -> List[MemoryItem]:
        """
        获取最近的消息
        
        从工作记忆和情景记忆中获取最近消息
        """
        memories = self.manager.retrieve_memory(
            query="对话",
            memory_type=MemoryType.WORKING,
            top_k=limit
        )
        
        if len(memories) < limit:
            episodic = self.manager.retrieve_memory(
                query="对话",
                memory_type=MemoryType.EPISODIC,
                top_k=limit - len(memories)
            )
            memories.extend(episodic)
        
        items = []
        for mem in memories[:limit]:
            role = "unknown"
            content = mem.content
            
            if mem.content.startswith("[human]:"):
                role = "human"
                content = mem.content.split("]: ", 1)[-1] if "]: " in mem.content else mem.content
            elif mem.content.startswith("[ai]:"):
                role = "ai"
                content = mem.content.split("]: ", 1)[-1] if "]: " in mem.content else mem.content
            
            ts = mem.timestamp.timestamp() if hasattr(mem.timestamp, 'timestamp') else float(mem.timestamp)
            
            items.append(MemoryItem(
                id=mem.id,
                role=role,
                content=content,
                timestamp=ts,
                emotional_state=None,
                metadata={"importance": mem.importance.value}
            ))
        
        return items
    
    def retrieve_memories(self, query: str, limit: int = 5) -> List[MemoryItem]:
        """
        检索相关记忆
        """
        memories = self.manager.retrieve_memory(query=query, top_k=limit)
        
        items = []
        for mem in memories:
            ts = mem.timestamp.timestamp() if hasattr(mem.timestamp, 'timestamp') else float(mem.timestamp)
            
            content = mem.content
            if mem.content.startswith("[human]:"):
                content = mem.content.split("]: ", 1)[-1] if "]: " in mem.content else mem.content
            elif mem.content.startswith("[ai]:"):
                content = mem.content.split("]: ", 1)[-1] if "]: " in mem.content else mem.content
            
            items.append(MemoryItem(
                id=mem.id,
                role="memory",
                content=content,
                timestamp=ts,
                emotional_state=None,
                metadata={
                    "type": mem.type.value,
                    "importance": mem.importance.value,
                    "tags": mem.tags
                }
            ))
        
        return items
    
    def get_memory_by_id(self, memory_id: str) -> Optional[MemoryItem]:
        """
        根据ID获取记忆
        """
        hierarchical_id = self._id_mapping.get(memory_id, memory_id)
        memory = self.manager._find_memory_by_id(hierarchical_id)
        
        if not memory:
            return None
        
        return MemoryItem(
            id=memory.id,
            role="memory",
            content=memory.content,
            timestamp=memory.timestamp,
            emotional_state=None,
            metadata={"type": memory.type.value}
        )
    
    def consolidate(self) -> None:
        """
        整合记忆
        
        将工作记忆中的重要内容转移到长期记忆
        """
        self.manager.consolidate_memory()
    
    def apply_forgetting(self) -> None:
        """
        应用遗忘机制
        """
        self.manager.apply_forgetting()
    
    def get_stats(self) -> Dict[str, Any]:
        """
        获取记忆统计
        """
        return self.manager.get_memory_summary()
