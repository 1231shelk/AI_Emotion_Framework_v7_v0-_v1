"""
世界内容数据模型

定义虚拟世界资讯条目的数据结构。
这些内容是"世界内的资讯"，不是直接的现实映射。
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional
from datetime import datetime
import uuid


class ContentType(Enum):
    """
    世界内容类型
    
    - BULLETIN: 世界公告（重要通知、事件预告）
    - RUMOR: 世界传闻（街头巷尾的流言）
    - WEATHER: 天气播报（世界内天气描述）
    - BRIEF: 世界简报（近期动态摘要）
    - ATMOSPHERE: 氛围条目（场景氛围描述）
    """
    BULLETIN = "bulletin"
    RUMOR = "rumor"
    WEATHER = "weather"
    BRIEF = "brief"
    ATMOSPHERE = "atmosphere"


class ContentPriority(Enum):
    """
    内容优先级
    
    - URGENT: 紧急（立即展示）
    - HIGH: 高优先级
    - NORMAL: 普通优先级
    - LOW: 低优先级（背景信息）
    """
    URGENT = 1
    HIGH = 2
    NORMAL = 3
    LOW = 4


@dataclass
class WorldContentItem:
    """
    世界内容条目
    
    代表一条虚拟世界内的资讯内容。
    内容来源可以是转译后的现实素材，也可以是纯虚构内容。
    """
    content_id: str = field(default_factory=lambda: f"wc_{uuid.uuid4().hex[:8]}")
    content_type: ContentType = ContentType.BRIEF
    title: str = ""
    body: str = ""
    summary: str = ""
    tags: List[str] = field(default_factory=list)
    source_type: str = "translated_reality"
    created_at: float = field(default_factory=lambda: datetime.now().timestamp())
    expires_at: Optional[float] = None
    priority: int = 5
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def is_expired(self, now_ts: Optional[float] = None) -> bool:
        """
        检查内容是否过期
        
        Args:
            now_ts: 当前时间戳，默认使用当前时间
            
        Returns:
            是否已过期
        """
        if self.expires_at is None:
            return False
        now = now_ts or datetime.now().timestamp()
        return now > self.expires_at
    
    def to_dict(self) -> Dict[str, Any]:
        """
        转换为字典
        
        Returns:
            字典表示
        """
        return {
            "content_id": self.content_id,
            "content_type": self.content_type.value,
            "title": self.title,
            "body": self.body,
            "summary": self.summary,
            "tags": self.tags,
            "source_type": self.source_type,
            "created_at": self.created_at,
            "expires_at": self.expires_at,
            "priority": self.priority,
            "metadata": self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "WorldContentItem":
        """
        从字典创建实例
        
        Args:
            data: 字典数据
            
        Returns:
            WorldContentItem 实例
        """
        return cls(
            content_id=data.get("content_id", f"wc_{uuid.uuid4().hex[:8]}"),
            content_type=ContentType(data.get("content_type", "brief")),
            title=data.get("title", ""),
            body=data.get("body", ""),
            summary=data.get("summary", ""),
            tags=data.get("tags", []),
            source_type=data.get("source_type", "translated_reality"),
            created_at=data.get("created_at", datetime.now().timestamp()),
            expires_at=data.get("expires_at"),
            priority=data.get("priority", 5),
            metadata=data.get("metadata", {})
        )


@dataclass
class WorldContentSnapshot:
    """
    世界内容快照
    
    代表某一时刻世界内容库的完整状态。
    用于快速获取各类内容的当前状态。
    """
    bulletins: List[WorldContentItem] = field(default_factory=list)
    rumors: List[WorldContentItem] = field(default_factory=list)
    weather_feed: List[WorldContentItem] = field(default_factory=list)
    briefs: List[WorldContentItem] = field(default_factory=list)
    atmosphere_notes: List[WorldContentItem] = field(default_factory=list)
    
    @property
    def total_count(self) -> int:
        """
        获取总内容数量
        
        Returns:
            总数量
        """
        return (
            len(self.bulletins) + 
            len(self.rumors) + 
            len(self.weather_feed) + 
            len(self.briefs) + 
            len(self.atmosphere_notes)
        )
    
    def get_all_items(self) -> List[WorldContentItem]:
        """
        获取所有内容条目
        
        Returns:
            所有条目列表
        """
        return (
            self.bulletins + 
            self.rumors + 
            self.weather_feed + 
            self.briefs + 
            self.atmosphere_notes
        )
    
    def to_dict(self) -> Dict[str, Any]:
        """
        转换为字典
        
        Returns:
            字典表示
        """
        return {
            "bulletins": [item.to_dict() for item in self.bulletins],
            "rumors": [item.to_dict() for item in self.rumors],
            "weather_feed": [item.to_dict() for item in self.weather_feed],
            "briefs": [item.to_dict() for item in self.briefs],
            "atmosphere_notes": [item.to_dict() for item in self.atmosphere_notes],
            "total_count": self.total_count
        }


@dataclass
class WorldContentQuery:
    """
    世界内容查询
    
    用于检索世界内容时指定查询条件。
    """
    content_types: Optional[List[ContentType]] = None
    tags: Optional[List[str]] = None
    keywords: Optional[str] = None
    limit: int = 10
    include_expired: bool = False
    min_priority: int = 1
    
    def to_dict(self) -> Dict[str, Any]:
        """
        转换为字典
        
        Returns:
            字典表示
        """
        return {
            "content_types": [ct.value for ct in self.content_types] if self.content_types else None,
            "tags": self.tags,
            "keywords": self.keywords,
            "limit": self.limit,
            "include_expired": self.include_expired,
            "min_priority": self.min_priority
        }
