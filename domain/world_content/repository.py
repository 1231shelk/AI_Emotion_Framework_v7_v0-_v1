"""
世界内容仓库

提供世界内容的存储和检索功能。
当前使用内存存储，后续可扩展为持久化存储。
"""

from typing import Dict, List, Optional, Any
from datetime import datetime
import logging
import re

from .models import ContentType, WorldContentItem, WorldContentSnapshot, WorldContentQuery

logger = logging.getLogger(__name__)


class InMemoryWorldContentRepository:
    """
    内存世界内容仓库
    
    提供世界内容的 CRUD 操作和检索功能。
    所有内容存储在内存中，适合本地运行和测试。
    """
    
    def __init__(self, max_items: int = 500):
        """
        初始化仓库
        
        Args:
            max_items: 最大存储条目数
        """
        self._items: Dict[str, WorldContentItem] = {}
        self._max_items = max_items
        self._type_index: Dict[ContentType, List[str]] = {
            ct: [] for ct in ContentType
        }
        self._tag_index: Dict[str, List[str]] = {}
    
    def add(self, item: WorldContentItem) -> bool:
        """
        添加内容条目
        
        Args:
            item: 内容条目
            
        Returns:
            是否添加成功
        """
        try:
            self._items[item.content_id] = item
            
            if item.content_type in self._type_index:
                if item.content_id not in self._type_index[item.content_type]:
                    self._type_index[item.content_type].append(item.content_id)
            
            for tag in item.tags:
                if tag not in self._tag_index:
                    self._tag_index[tag] = []
                if item.content_id not in self._tag_index[tag]:
                    self._tag_index[tag].append(item.content_id)
            
            self._enforce_max_items()
            
            logger.debug(f"Added world content: {item.content_id} ({item.content_type.value})")
            return True
            
        except Exception as e:
            logger.error(f"Failed to add world content: {e}")
            return False
    
    def add_batch(self, items: List[WorldContentItem]) -> int:
        """
        批量添加内容条目
        
        Args:
            items: 内容条目列表
            
        Returns:
            成功添加的数量
        """
        success_count = 0
        for item in items:
            if self.add(item):
                success_count += 1
        return success_count
    
    def get(self, content_id: str) -> Optional[WorldContentItem]:
        """
        根据 ID 获取内容条目
        
        Args:
            content_id: 内容 ID
            
        Returns:
            内容条目，不存在则返回 None
        """
        return self._items.get(content_id)
    
    def remove(self, content_id: str) -> bool:
        """
        删除内容条目
        
        Args:
            content_id: 内容 ID
            
        Returns:
            是否删除成功
        """
        if content_id not in self._items:
            return False
        
        item = self._items[content_id]
        
        if item.content_type in self._type_index:
            if content_id in self._type_index[item.content_type]:
                self._type_index[item.content_type].remove(content_id)
        
        for tag in item.tags:
            if tag in self._tag_index and content_id in self._tag_index[tag]:
                self._tag_index[tag].remove(content_id)
        
        del self._items[content_id]
        return True
    
    def list_by_type(
        self, 
        content_type: ContentType, 
        limit: int = 10,
        include_expired: bool = False
    ) -> List[WorldContentItem]:
        """
        按类型列出内容
        
        Args:
            content_type: 内容类型
            limit: 返回数量限制
            include_expired: 是否包含过期内容
            
        Returns:
            内容列表
        """
        now = datetime.now().timestamp()
        ids = self._type_index.get(content_type, [])
        
        items = []
        for item_id in ids:
            item = self._items.get(item_id)
            if item:
                if include_expired or not item.is_expired(now):
                    items.append(item)
        
        items.sort(key=lambda x: x.created_at, reverse=True)
        return items[:limit]
    
    def list_by_tag(
        self, 
        tag: str, 
        limit: int = 10,
        include_expired: bool = False
    ) -> List[WorldContentItem]:
        """
        按标签列出内容
        
        Args:
            tag: 标签
            limit: 返回数量限制
            include_expired: 是否包含过期内容
            
        Returns:
            内容列表
        """
        now = datetime.now().timestamp()
        ids = self._tag_index.get(tag, [])
        
        items = []
        for item_id in ids:
            item = self._items.get(item_id)
            if item:
                if include_expired or not item.is_expired(now):
                    items.append(item)
        
        items.sort(key=lambda x: x.created_at, reverse=True)
        return items[:limit]
    
    def search(
        self, 
        query: str, 
        limit: int = 5,
        content_types: Optional[List[ContentType]] = None
    ) -> List[WorldContentItem]:
        """
        搜索内容
        
        使用关键词匹配标题、正文和标签。
        
        Args:
            query: 搜索关键词
            limit: 返回数量限制
            content_types: 限制内容类型（可选）
            
        Returns:
            匹配的内容列表
        """
        now = datetime.now().timestamp()
        query_lower = query.lower()
        query_words = set(query_lower.split())
        
        scored_items = []
        
        for item in self._items.values():
            if item.is_expired(now):
                continue
            
            if content_types and item.content_type not in content_types:
                continue
            
            score = 0.0
            
            if query_lower in item.title.lower():
                score += 3.0
            elif query_lower in item.body.lower():
                score += 2.0
            elif query_lower in item.summary.lower():
                score += 1.5
            
            title_words = set(item.title.lower().split())
            body_words = set(item.body.lower().split())
            common_words = query_words & (title_words | body_words)
            score += len(common_words) * 0.5
            
            for tag in item.tags:
                if query_lower in tag.lower():
                    score += 1.0
            
            if score > 0:
                scored_items.append((item, score))
        
        scored_items.sort(key=lambda x: x[1], reverse=True)
        return [item for item, _ in scored_items[:limit]]
    
    def latest(self, limit: int = 10) -> List[WorldContentItem]:
        """
        获取最新内容
        
        Args:
            limit: 返回数量限制
            
        Returns:
            最新内容列表
        """
        now = datetime.now().timestamp()
        items = [
            item for item in self._items.values()
            if not item.is_expired(now)
        ]
        items.sort(key=lambda x: x.created_at, reverse=True)
        return items[:limit]
    
    def get_snapshot(self) -> WorldContentSnapshot:
        """
        获取世界内容快照
        
        Returns:
            世界内容快照
        """
        return WorldContentSnapshot(
            bulletins=self.list_by_type(ContentType.BULLETIN, limit=5),
            rumors=self.list_by_type(ContentType.RUMOR, limit=5),
            weather_feed=self.list_by_type(ContentType.WEATHER, limit=3),
            briefs=self.list_by_type(ContentType.BRIEF, limit=5),
            atmosphere_notes=self.list_by_type(ContentType.ATMOSPHERE, limit=3)
        )
    
    def purge_expired(self) -> int:
        """
        清理过期内容
        
        Returns:
            清理的数量
        """
        now = datetime.now().timestamp()
        expired_ids = [
            item_id for item_id, item in self._items.items()
            if item.is_expired(now)
        ]
        
        for item_id in expired_ids:
            self.remove(item_id)
        
        if expired_ids:
            logger.info(f"Purged {len(expired_ids)} expired world content items")
        
        return len(expired_ids)
    
    def clear(self) -> None:
        """
        清空所有内容
        """
        self._items.clear()
        for ct in self._type_index:
            self._type_index[ct] = []
        self._tag_index.clear()
        logger.info("World content repository cleared")
    
    def count(self) -> int:
        """
        获取内容总数
        
        Returns:
            内容总数
        """
        return len(self._items)
    
    def count_by_type(self, content_type: ContentType) -> int:
        """
        按类型统计内容数量
        
        Args:
            content_type: 内容类型
            
        Returns:
            该类型的内容数量
        """
        return len(self._type_index.get(content_type, []))
    
    def _enforce_max_items(self) -> None:
        """
        强制执行最大条目限制
        
        当内容超过限制时，删除最旧的过期内容。
        """
        if len(self._items) <= self._max_items:
            return
        
        purged = self.purge_expired()
        
        if len(self._items) > self._max_items:
            items_by_time = sorted(
                self._items.values(),
                key=lambda x: x.created_at
            )
            
            to_remove = len(self._items) - self._max_items
            for item in items_by_time[:to_remove]:
                self.remove(item.content_id)
            
            logger.info(f"Removed {to_remove} oldest items to enforce max limit")
