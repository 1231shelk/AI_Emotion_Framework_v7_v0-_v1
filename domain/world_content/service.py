"""
世界内容服务

提供世界内容的统一管理接口。
负责内容刷新、检索和快照生成。

========================================
模块边界约束（第四次整改）
========================================

【正确定位】
world_content 模块应该是：
> 虚拟世界的内容媒体层

也就是把现实信号或世界状态转成：
- 王国日报
- 城市通报
- 宫廷传闻
- 气象播报
- 战况摘要

【必须保留】
- 世界内容生成
- 内容摘要
- 内容存储
- 内容检索
- 内容风格化转译

【绝对禁止】
- 直接改 world state
- 直接下执行命令
- 直接投递给用户
- 直接充当 reality_feed
- 直接推动主链

【核心原则】
把"描述世界"和"改变世界"彻底拆开。
world_content 只负责说世界，不负责改世界。

【输出规范】
输出 WorldContentItem，供 ReplyComposer 或主动消息系统使用。
"""

from typing import Dict, List, Optional, Any, Union
from datetime import datetime
import logging
import asyncio

from .models import ContentType, WorldContentItem, WorldContentSnapshot, WorldContentQuery
from .repository import InMemoryWorldContentRepository
from .translator import WorldContentTranslator

logger = logging.getLogger(__name__)


class WorldContentService:
    """
    世界内容服务
    
    统一管理虚拟世界资讯内容的门面服务。
    
    核心职责：
    1. 从现实素材刷新世界内容
    2. 提供各类内容的检索接口
    3. 生成世界内容快照
    4. 管理内容生命周期（过期清理）
    """
    
    def __init__(
        self,
        repository: Optional[InMemoryWorldContentRepository] = None,
        translator: Optional[WorldContentTranslator] = None
    ):
        """
        初始化世界内容服务
        
        Args:
            repository: 内容仓库（可选，默认使用内存仓库）
            translator: 内容转译器（可选）
        """
        self.repository = repository or InMemoryWorldContentRepository()
        self.translator = translator or WorldContentTranslator()
        self._last_refresh_time: Optional[float] = None
        self._refresh_interval: int = 1800
        self._refresh_stats: Dict[str, Any] = {
            "total_refreshes": 0,
            "total_items_added": 0,
            "last_refresh_count": 0,
            "last_failures": []
        }
    
    def _normalize_signal(self, signal: Any) -> Dict[str, Any]:
        """
        统一适配信号格式
        
        支持 RealitySignal 对象和 dict，统一转换为 dict。
        
        Args:
            signal: 信号（RealitySignal 对象或 dict）
            
        Returns:
            标准化的字典
        """
        if hasattr(signal, "to_dict"):
            return signal.to_dict()
        if isinstance(signal, dict):
            return signal
        return {}
    
    def _get_signal_type(self, signal: Any) -> str:
        """
        获取信号类型
        
        Args:
            signal: 信号
            
        Returns:
            信号类型字符串
        """
        if hasattr(signal, "signal_type"):
            st = signal.signal_type
            if hasattr(st, "value"):
                return st.value
            return str(st)
        
        if isinstance(signal, dict):
            return signal.get("signal_type", "")
        
        return ""
    
    async def refresh_from_reality(
        self, 
        reality_signals: List[Any]
    ) -> int:
        """
        从现实素材刷新世界内容
        
        Args:
            reality_signals: 现实素材列表（支持 RealitySignal 对象或 dict）
            
        Returns:
            新增内容数量
        """
        new_items: List[WorldContentItem] = []
        failures: List[Dict[str, Any]] = []
        
        for signal in reality_signals:
            signal_type = self._get_signal_type(signal)
            normalized = self._normalize_signal(signal)
            
            try:
                if signal_type == "weather":
                    item = self._process_weather_signal(normalized)
                    if item:
                        new_items.append(item)
                        
                elif signal_type == "news":
                    items = self._process_news_signal(normalized)
                    new_items.extend(items)
                    
                elif signal_type == "holiday":
                    item = self._process_holiday_signal(normalized)
                    if item:
                        new_items.append(item)
                        
            except Exception as e:
                failures.append({
                    "signal_type": signal_type,
                    "error": str(e),
                    "time": datetime.now().isoformat()
                })
                logger.warning(f"Failed to process reality signal: {e}")
        
        added_count = self.repository.add_batch(new_items)
        self._last_refresh_time = datetime.now().timestamp()
        
        self._refresh_stats["total_refreshes"] += 1
        self._refresh_stats["total_items_added"] += added_count
        self._refresh_stats["last_refresh_count"] = added_count
        self._refresh_stats["last_failures"] = failures[-10:]
        
        logger.info(f"Refreshed world content: {added_count} new items from {len(reality_signals)} signals")
        return added_count
    
    def translate_and_store(self, signal: Any) -> bool:
        """
        转译并存储单条信号（兼容旧接口）
        
        Args:
            signal: 现实素材信号
            
        Returns:
            是否成功添加
        """
        signal_type = self._get_signal_type(signal)
        normalized = self._normalize_signal(signal)
        
        try:
            if signal_type == "weather":
                item = self._process_weather_signal(normalized)
                if item:
                    return self.repository.add(item)
                    
            elif signal_type == "news":
                items = self._process_news_signal(normalized)
                added = False
                for item in items:
                    if self.repository.add(item):
                        added = True
                return added
                
            elif signal_type == "holiday":
                item = self._process_holiday_signal(normalized)
                if item:
                    return self.repository.add(item)
        except Exception as e:
            logger.warning(f"Failed to translate and store signal: {e}")
            return False
        
        return False
    
    def _process_weather_signal(self, signal: Dict[str, Any]) -> Optional[WorldContentItem]:
        """
        处理天气信号
        
        Args:
            signal: 天气信号
            
        Returns:
            天气内容条目
        """
        payload = signal.get("payload", {})
        return self.translator.translate_weather(
            weather_data=payload,
            temperature=payload.get("temperature")
        )
    
    def _process_news_signal(self, signal: Dict[str, Any]) -> List[WorldContentItem]:
        """
        处理新闻信号
        
        Args:
            signal: 新闻信号
            
        Returns:
            内容条目列表
        """
        payload = signal.get("payload", {})
        if isinstance(payload, list):
            items = []
            for news in payload[:5]:
                items.extend(self.translator.translate_news(news))
            return items
        else:
            return self.translator.translate_news(payload)
    
    def _process_holiday_signal(self, signal: Dict[str, Any]) -> Optional[WorldContentItem]:
        """
        处理节日信号
        
        Args:
            signal: 节日信号
            
        Returns:
            公告内容条目
        """
        payload = signal.get("payload", {})
        return self.translator.translate_holiday(payload)
    
    def get_daily_bulletins(self, limit: int = 5) -> List[WorldContentItem]:
        """
        获取今日公告
        
        Args:
            limit: 返回数量限制
            
        Returns:
            公告列表
        """
        return self.repository.list_by_type(ContentType.BULLETIN, limit=limit)
    
    def get_weather_feed(self) -> List[WorldContentItem]:
        """
        获取天气播报
        
        Returns:
            天气播报列表
        """
        return self.repository.list_by_type(ContentType.WEATHER, limit=3)
    
    def get_rumors(self, limit: int = 5) -> List[WorldContentItem]:
        """
        获取传闻
        
        Args:
            limit: 返回数量限制
            
        Returns:
            传闻列表
        """
        return self.repository.list_by_type(ContentType.RUMOR, limit=limit)
    
    def get_world_brief(self, limit: int = 5) -> List[WorldContentItem]:
        """
        获取世界简报
        
        Args:
            limit: 返回数量限制
            
        Returns:
            简报列表
        """
        return self.repository.list_by_type(ContentType.BRIEF, limit=limit)
    
    def get_atmosphere_notes(self, limit: int = 3) -> List[WorldContentItem]:
        """
        获取氛围条目
        
        Args:
            limit: 返回数量限制
            
        Returns:
            氛围条目列表
        """
        return self.repository.list_by_type(ContentType.ATMOSPHERE, limit=limit)
    
    def get_latest_content(self, limit: int = 10) -> List[WorldContentItem]:
        """
        获取最新内容（兼容旧接口）
        
        按优先级和时间排序返回最新内容。
        
        Args:
            limit: 返回数量限制
            
        Returns:
            内容列表
        """
        return self.repository.latest(limit=limit)
    
    def get_content_by_type(
        self, 
        content_type: Union[str, ContentType], 
        limit: int = 5
    ) -> List[WorldContentItem]:
        """
        按类型获取内容（兼容旧接口）
        
        Args:
            content_type: 内容类型（字符串或枚举）
            limit: 返回数量限制
            
        Returns:
            内容列表
        """
        if isinstance(content_type, str):
            type_map = {
                "bulletin": ContentType.BULLETIN,
                "rumor": ContentType.RUMOR,
                "weather": ContentType.WEATHER,
                "brief": ContentType.BRIEF,
                "atmosphere": ContentType.ATMOSPHERE,
            }
            content_type = type_map.get(content_type.lower(), ContentType.BRIEF)
        
        return self.repository.list_by_type(content_type, limit=limit)
    
    def get_content_by_types(
        self,
        content_types: List[Union[str, ContentType]],
        limit_per_type: int = 5
    ) -> List[WorldContentItem]:
        """
        按多个内容类型批量获取世界内容
        
        Args:
            content_types: 内容类型列表（字符串或枚举）
            limit_per_type: 每种类型的返回数量限制
            
        Returns:
            去重并按优先级排序的内容列表
        """
        if not content_types:
            return []
        
        all_items: List[WorldContentItem] = []
        seen_ids = set()
        
        for content_type in content_types:
            items = self.get_content_by_type(content_type, limit=limit_per_type)
            for item in items:
                item_id = getattr(item, "id", None)
                if item_id is not None:
                    if item_id in seen_ids:
                        continue
                    seen_ids.add(item_id)
                all_items.append(item)
        
        def _sort_key(x):
            priority = getattr(x, "priority", 0)
            created_at = getattr(x, "created_at", None)
            ts = created_at.timestamp() if created_at else 0
            return (priority, ts)
        
        all_items.sort(key=_sort_key, reverse=True)
        return all_items
    
    def search_relevant_content(
        self, 
        query: str, 
        limit: int = 5,
        content_types: Optional[List[ContentType]] = None
    ) -> List[WorldContentItem]:
        """
        搜索相关内容
        
        Args:
            query: 搜索关键词
            limit: 返回数量限制
            content_types: 限制内容类型（可选）
            
        Returns:
            匹配的内容列表
        """
        return self.repository.search(query, limit=limit, content_types=content_types)
    
    def get_snapshot(self) -> WorldContentSnapshot:
        """
        获取世界内容快照
        
        Returns:
            世界内容快照
        """
        return self.repository.get_snapshot()
    
    def get_content_by_id(self, content_id: str) -> Optional[WorldContentItem]:
        """
        根据 ID 获取内容
        
        Args:
            content_id: 内容 ID
            
        Returns:
            内容条目
        """
        return self.repository.get(content_id)
    
    def add_content(self, item: WorldContentItem) -> bool:
        """
        直接添加内容条目
        
        Args:
            item: 内容条目
            
        Returns:
            是否添加成功
        """
        return self.repository.add(item)
    
    def generate_atmosphere(
        self, 
        time_of_day: str,
        weather: str,
        location: str = "城中"
    ) -> WorldContentItem:
        """
        生成氛围条目并添加到仓库
        
        Args:
            time_of_day: 时段
            weather: 天气
            location: 地点
            
        Returns:
            氛围内容条目
        """
        item = self.translator.generate_atmosphere(time_of_day, weather, location)
        self.repository.add(item)
        return item
    
    def generate_random_rumor(self) -> WorldContentItem:
        """
        生成随机传闻并添加到仓库
        
        Returns:
            传闻内容条目
        """
        item = self.translator.generate_random_rumor()
        self.repository.add(item)
        return item
    
    def should_refresh(self) -> bool:
        """
        判断是否需要刷新内容
        
        Returns:
            是否需要刷新
        """
        if self._last_refresh_time is None:
            return True
        
        elapsed = datetime.now().timestamp() - self._last_refresh_time
        return elapsed > self._refresh_interval
    
    def purge_expired(self) -> int:
        """
        清理过期内容
        
        Returns:
            清理的数量
        """
        return self.repository.purge_expired()
    
    def get_stats(self) -> Dict[str, Any]:
        """
        获取服务统计信息
        
        Returns:
            统计信息字典
        """
        return {
            "total_items": self.repository.count(),
            "by_type": {
                ct.value: self.repository.count_by_type(ct)
                for ct in ContentType
            },
            "last_refresh": self._last_refresh_time,
            "should_refresh": self.should_refresh(),
            "refresh_stats": self._refresh_stats
        }
    
    def clear(self) -> None:
        """
        清空所有内容
        """
        self.repository.clear()
        self._last_refresh_time = None
