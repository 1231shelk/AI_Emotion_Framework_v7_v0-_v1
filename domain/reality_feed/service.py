"""
现实素材采集服务

负责从各种来源采集现实素材。
只负责采集和整理，不负责转译和影响 Agent 状态。

========================================
模块边界约束（第四次整改）
========================================

【正确定位】
reality_feed 模块只负责：
> 采集现实信号，并封装成正式结构

比如：
- 新闻 (news)
- 天气 (weather)
- 时间/节日 (time/holiday)
- 特定外部事件

【必须保留】
- 现实数据采集
- 去噪/抽取
- 基础标准化
- 输出 RealitySignal

【绝对禁止】
- 直接改虚拟世界状态
- 直接生成最终回复
- 直接发主动消息
- 直接充当 world_content
- 直接决定是否触发世界事件

【信号停留规则】
现实素材只能先停留在"信号层"。
它能说："外部世界有台风/战争/节日/降温"。
但它不能直接说："虚拟世界现在进入战争状态"。

【输出规范】
链路：RealityFeed -> RealitySignal -> WorldContent/Policy -> ExecutablePlan -> Executor -> VirtualWorld
"""

from typing import Dict, List, Optional, Any
from datetime import datetime
import logging
import asyncio

from .models import RealitySignal, RealitySignalType

logger = logging.getLogger(__name__)


class RealityFeedService:
    """
    现实素材采集服务
    
    核心职责：
    1. 编排调用现有工具（weather, news 等）
    2. 整理成统一的素材格式
    3. 提供给世界内容转译器使用
    
    重要：
    - 这层不直接调 API，而是编排调用已有工具
    - 素材不直接影响 Agent 状态
    - 只在被请求时采集
    """
    
    def __init__(self, tools: Optional[Dict[str, Any]] = None, config: Optional[Dict[str, Any]] = None):
        """
        初始化现实素材服务
        
        Args:
            tools: 工具注册表（包含 weather, news 等工具）
            config: 配置字典（可包含 weather_city 等）
        """
        self.tools = tools or {}
        self.config = config or {}
        self._signal_cache: List[RealitySignal] = []
        self._last_collect_time: Optional[float] = None
        self._cache_ttl: int = 600
        self._collect_stats: Dict[str, Any] = {
            "success_count": 0,
            "failure_count": 0,
            "last_failures": []
        }
    
    async def collect_signals(
        self, 
        force_refresh: bool = False
    ) -> List[RealitySignal]:
        """
        采集现实素材
        
        Args:
            force_refresh: 是否强制刷新
            
        Returns:
            素材列表
        """
        if not force_refresh and self._is_cache_valid():
            return self._signal_cache
        
        signals: List[RealitySignal] = []
        
        weather_signal = await self._collect_weather()
        if weather_signal:
            signals.append(weather_signal)
        
        news_signals = await self._collect_news()
        signals.extend(news_signals)
        
        holiday_signal = self._collect_holiday()
        if holiday_signal:
            signals.append(holiday_signal)
        
        time_signal = self._collect_time()
        if time_signal:
            signals.append(time_signal)
        
        self._signal_cache = signals
        self._last_collect_time = datetime.now().timestamp()
        
        logger.info(f"Collected {len(signals)} reality signals")
        return signals
    
    async def _collect_weather(self) -> Optional[RealitySignal]:
        """
        采集天气素材
        
        Returns:
            天气素材
        """
        if "weather" not in self.tools:
            logger.debug("Weather tool not available")
            return None
        
        city = self.config.get("weather_city", "北京")
        
        try:
            tool = self.tools["weather"]
            result = await tool.execute(city=city)
            
            if result.success and result.data:
                self._collect_stats["success_count"] += 1
                return RealitySignal(
                    signal_type=RealitySignalType.WEATHER,
                    title=f"天气: {result.data.get('weather', 'unknown')}",
                    raw_text=str(result.data),
                    payload=result.data,
                    source="weather_tool"
                )
            else:
                self._collect_stats["failure_count"] += 1
                self._collect_stats["last_failures"].append({
                    "type": "weather",
                    "error": result.error or "unknown error",
                    "time": datetime.now().isoformat()
                })
        except Exception as e:
            self._collect_stats["failure_count"] += 1
            self._collect_stats["last_failures"].append({
                "type": "weather",
                "error": str(e),
                "time": datetime.now().isoformat()
            })
            logger.warning(f"Failed to collect weather: {e}")
        
        if len(self._collect_stats["last_failures"]) > 10:
            self._collect_stats["last_failures"] = self._collect_stats["last_failures"][-10:]
        
        return None
    
    async def _collect_news(self) -> List[RealitySignal]:
        """
        采集新闻素材
        
        Returns:
            新闻素材列表
        """
        signals: List[RealitySignal] = []
        
        if "news" not in self.tools:
            logger.debug("News tool not available")
            return signals
        
        try:
            tool = self.tools["news"]
            result = await tool.execute(limit=5)
            
            if result.success and result.data:
                self._collect_stats["success_count"] += 1
                news_list = result.data if isinstance(result.data, list) else [result.data]
                
                for news in news_list[:5]:
                    content = news.get("description") or news.get("summary") or news.get("title", "")
                    
                    signal = RealitySignal(
                        signal_type=RealitySignalType.NEWS,
                        title=news.get("title", ""),
                        raw_text=content,
                        payload=news,
                        source="news_tool"
                    )
                    signals.append(signal)
            else:
                self._collect_stats["failure_count"] += 1
                self._collect_stats["last_failures"].append({
                    "type": "news",
                    "error": result.error or "unknown error",
                    "time": datetime.now().isoformat()
                })
        except Exception as e:
            self._collect_stats["failure_count"] += 1
            self._collect_stats["last_failures"].append({
                "type": "news",
                "error": str(e),
                "time": datetime.now().isoformat()
            })
            logger.warning(f"Failed to collect news: {e}")
        
        if len(self._collect_stats["last_failures"]) > 10:
            self._collect_stats["last_failures"] = self._collect_stats["last_failures"][-10:]
        
        return signals
    
    def _collect_holiday(self) -> Optional[RealitySignal]:
        """
        采集节日素材
        
        Returns:
            节日素材
        """
        now = datetime.now()
        
        holidays = {
            (1, 1): "元旦",
            (2, 14): "情人节",
            (3, 8): "妇女节",
            (5, 1): "劳动节",
            (6, 1): "儿童节",
            (10, 1): "国庆节",
            (12, 25): "圣诞节",
        }
        
        month_day = (now.month, now.day)
        
        if month_day in holidays:
            return RealitySignal(
                signal_type=RealitySignalType.HOLIDAY,
                title=f"今日节日: {holidays[month_day]}",
                raw_text=f"今天是{holidays[month_day]}",
                payload={
                    "name": holidays[month_day],
                    "date": now.strftime("%Y-%m-%d")
                },
                source="local_calendar"
            )
        
        return None
    
    def _collect_time(self) -> Optional[RealitySignal]:
        """
        采集时间素材
        
        Returns:
            时间素材
        """
        now = datetime.now()
        
        day_names = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
        
        return RealitySignal(
            signal_type=RealitySignalType.TIME,
            title=f"当前时间: {now.strftime('%H:%M')}",
            raw_text=f"{now.strftime('%Y-%m-%d %H:%M:%S')} {day_names[now.weekday()]}",
            payload={
                "time": now.strftime("%H:%M"),
                "date": now.strftime("%Y-%m-%d"),
                "day_of_week": day_names[now.weekday()],
                "is_weekend": now.weekday() >= 5,
                "hour": now.hour
            },
            source="system_clock"
        )
    
    def _is_cache_valid(self) -> bool:
        """
        检查缓存是否有效
        
        Returns:
            缓存是否有效
        """
        if self._last_collect_time is None:
            return False
        
        elapsed = datetime.now().timestamp() - self._last_collect_time
        return elapsed < self._cache_ttl
    
    def get_cached_signals(self) -> List[RealitySignal]:
        """
        获取缓存的素材
        
        Returns:
            缓存的素材列表
        """
        return self._signal_cache.copy()
    
    def clear_cache(self) -> None:
        """
        清空缓存
        """
        self._signal_cache.clear()
        self._last_collect_time = None
    
    def get_stats(self) -> Dict[str, Any]:
        """
        获取服务统计信息
        
        Returns:
            统计信息字典
        """
        type_counts = {}
        for signal in self._signal_cache:
            t = signal.signal_type.value
            type_counts[t] = type_counts.get(t, 0) + 1
        
        return {
            "cached_signals": len(self._signal_cache),
            "by_type": type_counts,
            "last_collect": self._last_collect_time,
            "cache_valid": self._is_cache_valid(),
            "available_tools": list(self.tools.keys()),
            "collect_stats": self._collect_stats,
            "config": {
                "weather_city": self.config.get("weather_city", "北京"),
                "cache_ttl": self._cache_ttl
            }
        }
