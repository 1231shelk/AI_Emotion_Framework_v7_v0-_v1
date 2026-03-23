"""
新闻工具

V6 统一工具协议:
- 所有返回都包含 tool_name 和 source
- 输出字段统一:title, summary, url, source
"""

from typing import Dict, Any, List
from datetime import datetime
import httpx
import logging

from domain.tools.base import BaseTool, ToolResult, ToolType

logger = logging.getLogger(__name__)


class NewsTool(BaseTool):
    """新闻查询工具(接入NewsAPI)"""
    
    @property
    def name(self) -> str:
        return "news"
    
    @property
    def description(self) -> str:
        return "查询最新新闻"
    
    @property
    def tool_type(self) -> ToolType:
        return ToolType.NEWS
    
    def __init__(self, api_key: str = None, base_url: str = "https://newsapi.org/v2"):
        self.api_key = api_key
        self.base_url = base_url
        self._use_mock = not api_key
        
        if self._use_mock:
            logger.warning("News API key not set, using mock data")
            self._mock_news = [
                {
                    "title": "科技巨头发布全新AI助手,能力显著提升",
                    "summary": "今日,多家科技公司同时发布了新一代AI助手产品,在自然语言理解和生成方面有显著提升...",
                    "source": "科技日报",
                    "url": "https://example.com/news/1",
                    "publish_time": "2024-01-15 09:30"
                },
                {
                    "title": "全球气候峰会达成历史性协议",
                    "summary": "经过两周的紧张谈判,各国代表终于就减排目标达成一致...",
                    "source": "国际新闻",
                    "url": "https://example.com/news/2",
                    "publish_time": "2024-01-14 18:45"
                },
                {
                    "title": "新药物临床试验取得突破",
                    "summary": "一种针对阿尔茨海默病的新疗法在三期临床试验中显示出积极效果...",
                    "source": "健康周刊",
                    "url": "https://example.com/news/3",
                    "publish_time": "2024-01-14 14:20"
                },
                {
                    "title": "股市创新高,投资者信心大增",
                    "summary": "受利好消息影响,今日股市大幅上涨,创下历史新高...",
                    "source": "财经新闻",
                    "url": "https://example.com/news/4",
                    "publish_time": "2024-01-13 16:00"
                },
                {
                    "title": "世界杯预选赛激战正酣",
                    "summary": "多国球队在昨晚的比赛中表现出色,精彩进球不断...",
                    "source": "体育频道",
                    "url": "https://example.com/news/5",
                    "publish_time": "2024-01-13 10:15"
                }
            ]
    
    async def execute(self, category: str = "all", limit: int = 5, **kwargs) -> ToolResult:
        """
        查询新闻
        
        Args:
            category: 新闻类别 - all/tech/business/sports/entertainment/health/science
            limit: 返回数量
            
        Returns:
            新闻列表
        """
        try:
            news_data = await self._get_news_data(category, limit)
            
            return ToolResult(
                success=True,
                data=news_data,
                tool_name=self.name,
                source="news_tool"
            )
        except Exception as e:
            logger.error(f"新闻查询失败: {e}")
            return ToolResult(
                success=False,
                data=None,
                error=str(e),
                tool_name=self.name,
                source="news_tool"
            )
    
    async def _get_news_data(self, category: str, limit: int) -> Dict[str, Any]:
        """获取新闻数据"""
        if self._use_mock:
            return self._get_mock_news(category, limit)
        return await self._get_newsapi_news(category, limit)
    
    async def _get_newsapi_news(self, category: str, limit: int) -> Dict[str, Any]:
        """
        调用NewsAPI获取真实新闻
        
        NewsAPI文档: https://newsapi.org/
        """
        async with httpx.AsyncClient(timeout=10.0) as client:
            # 使用头条新闻
            url = f"{self.base_url}/top-headlines"
            
            params = {
                "apiKey": self.api_key,
                "language": "zh",
                "pageSize": min(limit, 20)
            }
            
            # NewsAPI的category参数:business entertainment general health science sports technology
            category_map = {
                "tech": "technology",
                "business": "business",
                "sports": "sports",
                "entertainment": "entertainment",
                "health": "health",
                "science": "science",
                "all": "general"
            }
            
            if category in category_map:
                params["category"] = category_map[category]
            
            # 如果中文新闻不够,尝试获取英文新闻
            try:
                response = await client.get(url, params=params)
                data = response.json()
                
                if data.get("status") != "ok":
                    raise Exception(f"NewsAPI error: {data.get('message', 'Unknown error')}")
                
                articles = data.get("articles", [])
            except Exception:
                # 回退到英文新闻
                params["language"] = "en"
                response = await client.get(url, params=params)
                data = response.json()
                
                if data.get("status") != "ok":
                    raise Exception(f"NewsAPI error: {data.get('message', 'Unknown error')}")
                
                articles = data.get("articles", [])
            
            news_list = []
            for article in articles[:limit]:
                news_list.append({
                    "title": article.get("title", ""),
                    "summary": article.get("description", ""),
                    "source": article.get("source", {}).get("name", "Unknown"),
                    "url": article.get("url", ""),
                    "publish_time": article.get("publishedAt", "")
                })
            
            return {
                "category": category,
                "news": news_list,
                "count": len(news_list),
                "update_time": datetime.now().strftime("%Y-%m-%d %H:%M")
            }
    
    def _get_mock_news(self, category: str, limit: int) -> Dict[str, Any]:
        """获取模拟新闻数据"""
        import random
        
        filtered_news = self._mock_news.copy()
        
        if category != "all":
            category_keywords = {
                "tech": ["AI", "科技", "技术"],
                "business": ["股市", "财经"],
                "sports": ["世界杯", "体育"],
                "entertainment": [],
                "health": ["药物", "健康"],
                "science": []
            }
            
            if category in category_keywords:
                keywords = category_keywords[category]
                if keywords:
                    filtered_news = [
                        n for n in filtered_news
                        if any(k in n["title"] for k in keywords)
                    ]
        
        selected_news = filtered_news[:limit] if filtered_news else self._mock_news[:limit]
        
        return {
            "category": category,
            "news": selected_news,
            "count": len(selected_news),
            "update_time": datetime.now().strftime("%Y-%m-%d %H:%M")
        }
    
    def get_schema(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "type": self.tool_type.value,
            "parameters": {
                "type": "object",
                "properties": {
                    "category": {
                        "type": "string",
                        "enum": ["all", "tech", "business", "sports", "entertainment", "health", "science"],
                        "description": "新闻类别"
                    },
                    "limit": {
                        "type": "integer",
                        "description": "返回新闻数量",
                        "default": 5
                    }
                },
                "required": []
            }
        }
