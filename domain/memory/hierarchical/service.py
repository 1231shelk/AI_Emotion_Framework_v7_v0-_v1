"""
层级记忆服务

实现多层次记忆管理
"""

from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
from collections import defaultdict
import logging
import json
import random

from .models import Memory, MemoryType, MemoryImportance

logger = logging.getLogger(__name__)


class HierarchicalMemoryManager:
    """
    层次化记忆管理器
    
    核心功能:
    1. 多层次记忆存储：工作记忆、情景记忆、语义记忆、程序记忆
    2. 智能遗忘机制：基于重要性、访问频率和时间的遗忘
    3. 记忆检索：基于语义相似度和相关性的检索
    4. 记忆整合：将新记忆与现有记忆关联
    5. 记忆强化：通过重复访问强化重要记忆
    """
    
    def __init__(self, embedding_model=None):
        self.working_memory: List[Memory] = []
        self.working_memory_capacity = 7
        
        self.episodic_memory: Dict[str, Memory] = {}
        self.semantic_memory: Dict[str, Memory] = {}
        self.procedural_memory: Dict[str, Memory] = {}
        
        self.memory_index: Dict[str, List[str]] = defaultdict(list)
        self.temporal_index: List[Tuple[datetime, str]] = []
        
        self.embedding_model = embedding_model
        self.embedding_cache: Dict[str, List[float]] = {}
        
        self.memory_stats = {
            "total_memories": 0,
            "memories_by_type": defaultdict(int),
            "total_accesses": 0
        }
        
        self.forgetting_curve = {
            MemoryImportance.CRITICAL: 0.0,
            MemoryImportance.HIGH: 0.01,
            MemoryImportance.MEDIUM: 0.05,
            MemoryImportance.LOW: 0.1,
            MemoryImportance.TRIVIAL: 0.2
        }
        
        logger.info("HierarchicalMemoryManager initialized")
    
    def add_memory(self, content: str, memory_type: MemoryType,
                   importance: MemoryImportance = MemoryImportance.MEDIUM,
                   tags: List[str] = None,
                   emotional_context: Dict[str, float] = None) -> str:
        memory_id = f"{memory_type.value}_{datetime.now().timestamp()}_{hash(content) % 10000}"
        
        memory = Memory(
            id=memory_id,
            type=memory_type,
            content=content,
            importance=importance,
            timestamp=datetime.now(),
            tags=tags or [],
            decay_rate=self.forgetting_curve[importance],
            emotional_context=emotional_context
        )
        
        if self.embedding_model:
            memory.embedding = self._generate_embedding(content)
        
        if memory_type == MemoryType.WORKING:
            self._add_to_working_memory(memory)
        elif memory_type == MemoryType.EPISODIC:
            self.episodic_memory[memory_id] = memory
        elif memory_type == MemoryType.SEMANTIC:
            self.semantic_memory[memory_id] = memory
        elif memory_type == MemoryType.PROCEDURAL:
            self.procedural_memory[memory_id] = memory
        
        for tag in memory.tags:
            self.memory_index[tag].append(memory_id)
        
        self.temporal_index.append((memory.timestamp, memory_id))
        
        self.memory_stats["total_memories"] += 1
        self.memory_stats["memories_by_type"][memory_type.value] += 1
        
        self._associate_related_memories(memory)
        
        logger.debug(f"Added memory {memory_id}")
        return memory_id
    
    def _add_to_working_memory(self, memory: Memory) -> None:
        self.working_memory.append(memory)
        
        if len(self.working_memory) > self.working_memory_capacity:
            oldest_memory = self.working_memory.pop(0)
            if oldest_memory.importance.value >= MemoryImportance.MEDIUM.value:
                self.add_memory(
                    oldest_memory.content,
                    MemoryType.EPISODIC,
                    oldest_memory.importance,
                    oldest_memory.tags
                )
    
    def retrieve_memory(self, query: str, memory_type: MemoryType = None,
                        top_k: int = 5, min_importance: MemoryImportance = None) -> List[Memory]:
        memory_collections = []
        
        if memory_type:
            if memory_type == MemoryType.WORKING:
                memory_collections.append(self.working_memory)
            elif memory_type == MemoryType.EPISODIC:
                memory_collections.append(list(self.episodic_memory.values()))
            elif memory_type == MemoryType.SEMANTIC:
                memory_collections.append(list(self.semantic_memory.values()))
            elif memory_type == MemoryType.PROCEDURAL:
                memory_collections.append(list(self.procedural_memory.values()))
        else:
            memory_collections = [
                self.working_memory,
                list(self.episodic_memory.values()),
                list(self.semantic_memory.values()),
                list(self.procedural_memory.values())
            ]
        
        all_memories = []
        for collection in memory_collections:
            all_memories.extend(collection)
        
        if min_importance:
            all_memories = [
                m for m in all_memories
                if m.importance.value >= min_importance.value
            ]
        
        scored_memories = []
        for memory in all_memories:
            score = self._calculate_relevance(query, memory)
            scored_memories.append((memory, score))
        
        scored_memories.sort(key=lambda x: x[1], reverse=True)
        
        for memory, _ in scored_memories[:top_k]:
            memory.access_count += 1
            memory.last_accessed = datetime.now()
        
        self.memory_stats["total_accesses"] += top_k
        
        return [memory for memory, score in scored_memories[:top_k]]
    
    def _calculate_relevance(self, query: str, memory: Memory) -> float:
        semantic_score = 0.0
        if self.embedding_model and memory.embedding:
            query_embedding = self._generate_embedding(query)
            semantic_score = self._cosine_similarity(query_embedding, memory.embedding)
        
        query_lower = query.lower()
        tag_score = 0.0
        for tag in memory.tags:
            if tag.lower() in query_lower:
                tag_score += 0.2
        tag_score = min(tag_score, 1.0)
        
        importance_weight = memory.importance.value / 5.0
        access_weight = min(memory.access_count / 10.0, 1.0)
        
        days_since_access = (datetime.now() - memory.last_accessed).days
        time_weight = 1.0 / (1.0 + days_since_access * 0.1)
        
        total_score = (
            semantic_score * 0.4 +
            tag_score * 0.2 +
            importance_weight * 0.2 +
            access_weight * 0.1 +
            time_weight * 0.1
        )
        
        return total_score
    
    def _generate_embedding(self, text: str) -> List[float]:
        if text in self.embedding_cache:
            return self.embedding_cache[text]
        
        if self.embedding_model:
            try:
                embedding = self.embedding_model.encode(text)
                self.embedding_cache[text] = embedding
                return embedding
            except Exception as e:
                logger.error(f"Error generating embedding: {e}")
        
        return [0.0] * 384
    
    def _cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        dot_product = sum(a * b for a, b in zip(vec1, vec2))
        norm1 = sum(a * a for a in vec1) ** 0.5
        norm2 = sum(b * b for b in vec2) ** 0.5
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        return dot_product / (norm1 * norm2)
    
    def _associate_related_memories(self, new_memory: Memory) -> None:
        related = self.retrieve_memory(
            new_memory.content,
            top_k=3,
            min_importance=MemoryImportance.LOW
        )
        
        for memory in related:
            if memory.id != new_memory.id:
                new_memory.related_memories.append(memory.id)
                memory.related_memories.append(new_memory.id)
    
    def reinforce_memory(self, memory_id: str) -> None:
        memory = self._find_memory_by_id(memory_id)
        
        if memory:
            memory.access_count += 1
            memory.last_accessed = datetime.now()
            
            if memory.importance != MemoryImportance.CRITICAL:
                current_level = memory.importance.value
                if current_level < 5:
                    new_importance = MemoryImportance(current_level + 1)
                    memory.importance = new_importance
    
    def consolidate_memory(self) -> None:
        for memory in self.working_memory:
            if memory.access_count >= 2:
                self.add_memory(
                    memory.content,
                    MemoryType.EPISODIC,
                    max(memory.importance, MemoryImportance.HIGH),
                    memory.tags
                )
        
        self.working_memory = []
        logger.info("Memory consolidation completed")
    
    def apply_forgetting(self) -> None:
        to_remove = []
        
        for memory_id, memory in self.episodic_memory.items():
            days_old = (datetime.now() - memory.timestamp).days
            forgetting_prob = 1.0 - (1.0 - memory.decay_rate) ** days_old
            
            if random.random() < forgetting_prob:
                if memory.importance == MemoryImportance.TRIVIAL:
                    to_remove.append(memory_id)
                elif memory.importance in [MemoryImportance.LOW, MemoryImportance.MEDIUM]:
                    current_level = memory.importance.value
                    if current_level > 1:
                        memory.importance = MemoryImportance(current_level - 1)
        
        for memory_id in to_remove:
            self._remove_memory(memory_id)
        
        logger.info(f"Applied forgetting, removed {len(to_remove)} memories")
    
    def _find_memory_by_id(self, memory_id: str) -> Optional[Memory]:
        if memory_id.startswith("working"):
            for memory in self.working_memory:
                if memory.id == memory_id:
                    return memory
        elif memory_id.startswith("episodic"):
            return self.episodic_memory.get(memory_id)
        elif memory_id.startswith("semantic"):
            return self.semantic_memory.get(memory_id)
        elif memory_id.startswith("procedural"):
            return self.procedural_memory.get(memory_id)
        
        return None
    
    def _remove_memory(self, memory_id: str) -> None:
        memory = self._find_memory_by_id(memory_id)
        if not memory:
            return
        
        if memory.type == MemoryType.WORKING:
            self.working_memory = [m for m in self.working_memory if m.id != memory_id]
        elif memory.type == MemoryType.EPISODIC:
            self.episodic_memory.pop(memory_id, None)
        elif memory.type == MemoryType.SEMANTIC:
            self.semantic_memory.pop(memory_id, None)
        elif memory.type == MemoryType.PROCEDURAL:
            self.procedural_memory.pop(memory_id, None)
        
        for tag in memory.tags:
            if memory_id in self.memory_index[tag]:
                self.memory_index[tag].remove(memory_id)
        
        self.temporal_index = [
            (ts, mid) for ts, mid in self.temporal_index
            if mid != memory_id
        ]
    
    def get_memory_summary(self) -> Dict[str, Any]:
        return {
            "working_memory_count": len(self.working_memory),
            "episodic_memory_count": len(self.episodic_memory),
            "semantic_memory_count": len(self.semantic_memory),
            "procedural_memory_count": len(self.procedural_memory),
            "total_memories": self.memory_stats["total_memories"],
            "memories_by_type": dict(self.memory_stats["memories_by_type"]),
            "total_accesses": self.memory_stats["total_accesses"]
        }
    
    def export_memories(self, filepath: str) -> None:
        all_memories = []
        
        for memory in self.working_memory:
            all_memories.append(memory.to_dict())
        for memory in self.episodic_memory.values():
            all_memories.append(memory.to_dict())
        for memory in self.semantic_memory.values():
            all_memories.append(memory.to_dict())
        for memory in self.procedural_memory.values():
            all_memories.append(memory.to_dict())
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(all_memories, f, ensure_ascii=False, indent=2)
        
        logger.info(f"Exported {len(all_memories)} memories")
    
    def import_memories(self, filepath: str) -> int:
        with open(filepath, 'r', encoding='utf-8') as f:
            memories_data = json.load(f)
        
        imported_count = 0
        for mem_data in memories_data:
            try:
                memory = Memory.from_dict(mem_data)
                
                if memory.type == MemoryType.WORKING:
                    self.working_memory.append(memory)
                elif memory.type == MemoryType.EPISODIC:
                    self.episodic_memory[memory.id] = memory
                elif memory.type == MemoryType.SEMANTIC:
                    self.semantic_memory[memory.id] = memory
                elif memory.type == MemoryType.PROCEDURAL:
                    self.procedural_memory[memory.id] = memory
                
                imported_count += 1
            except Exception as e:
                logger.error(f"Error importing memory: {e}")
        
        logger.info(f"Imported {imported_count} memories")
        return imported_count
