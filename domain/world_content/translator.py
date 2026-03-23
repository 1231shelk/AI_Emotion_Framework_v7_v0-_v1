"""
世界内容转译器

将现实素材转换为虚拟世界内容。
核心职责：抽象化、风格化、去现实实体名。
"""

from typing import Dict, List, Optional, Any
from datetime import datetime
import logging
import random
import re

from .models import ContentType, WorldContentItem

logger = logging.getLogger(__name__)


class WorldContentTranslator:
    """
    世界内容转译器
    
    将现实世界的素材（天气、新闻、节日等）转换为虚拟世界内的内容。
    
    核心原则：
    1. 抽象化：去除现实实体名、直接指称
    2. 风格化：转换为符合虚拟世界气质的表达
    3. 分离：现实素材只生成内容，不直接影响 Agent 状态
    """
    
    WEATHER_TEMPLATES = {
        "sunny": {
            "title": "晴朗的一天",
            "body": "阳光洒在街道上，空气中带着一丝暖意。今天适合出门走走。",
            "summary": "晴朗温暖",
            "tags": ["天气", "晴朗"]
        },
        "cloudy": {
            "title": "多云的天气",
            "body": "云层遮住了阳光，天空呈现出柔和的灰白色。温度适中，适合散步。",
            "summary": "多云舒适",
            "tags": ["天气", "多云"]
        },
        "rainy": {
            "title": "细雨绵绵",
            "body": "雨点轻轻敲打着窗户，街道上行人稀少。记得带伞出门。",
            "summary": "有雨，记得带伞",
            "tags": ["天气", "雨天"]
        },
        "snowy": {
            "title": "雪花飘落",
            "body": "洁白的雪花从天空飘落，整个城市都披上了银装。出门注意保暖。",
            "summary": "有雪，注意保暖",
            "tags": ["天气", "雪天"]
        },
        "windy": {
            "title": "风起的日子",
            "body": "风在街道间穿梭，树叶沙沙作响。今天的风有点大，外出注意安全。",
            "summary": "风大，注意安全",
            "tags": ["天气", "大风"]
        }
    }
    
    NEWS_CATEGORY_MAP = {
        "科技": ["技术", "发明", "新发现"],
        "国际": ["远方", "异国", "边境"],
        "财经": ["市场", "交易", "商贾"],
        "健康": ["养生", "医术", "健康"],
        "教育": ["学府", "知识", "学问"],
        "娱乐": ["坊间", "趣闻", "乐事"],
        "体育": ["竞技", "比武", "赛事"]
    }
    
    def __init__(self, world_style: str = "modern_city"):
        """
        初始化转译器
        
        Args:
            world_style: 世界风格（modern_city, fantasy, scifi 等）
        """
        self.world_style = world_style
        self._rng = random.Random()
    
    def translate_weather(
        self, 
        weather_data: Dict[str, Any],
        temperature: Optional[float] = None
    ) -> WorldContentItem:
        """
        转译天气数据
        
        Args:
            weather_data: 天气数据
            temperature: 温度（可选）
            
        Returns:
            天气播报内容条目
        """
        weather_type = weather_data.get("weather", "sunny").lower()
        
        if "晴" in weather_type or "sunny" in weather_type:
            template = self.WEATHER_TEMPLATES["sunny"]
        elif "云" in weather_type or "cloudy" in weather_type:
            template = self.WEATHER_TEMPLATES["cloudy"]
        elif "雨" in weather_type or "rain" in weather_type:
            template = self.WEATHER_TEMPLATES["rainy"]
        elif "雪" in weather_type or "snow" in weather_type:
            template = self.WEATHER_TEMPLATES["snowy"]
        elif "风" in weather_type or "wind" in weather_type:
            template = self.WEATHER_TEMPLATES["windy"]
        else:
            template = self.WEATHER_TEMPLATES["sunny"]
        
        body = template["body"]
        if temperature is not None:
            if temperature > 30:
                body += " 今天比较热，注意防暑。"
            elif temperature < 10:
                body += " 天气偏冷，多穿点衣服。"
        
        expires_at = datetime.now().timestamp() + 3600
        
        return WorldContentItem(
            content_type=ContentType.WEATHER,
            title=template["title"],
            body=body,
            summary=template["summary"],
            tags=template["tags"],
            source_type="translated_reality",
            expires_at=expires_at,
            priority=6,
            metadata={
                "original_weather": weather_type,
                "temperature": temperature
            }
        )
    
    def translate_news(
        self, 
        news_data: Dict[str, Any]
    ) -> List[WorldContentItem]:
        """
        转译新闻数据
        
        将现实新闻转换为世界简报或传闻。
        去除现实实体名，保持抽象化。
        
        Args:
            news_data: 新闻数据
            
        Returns:
            内容条目列表
        """
        items = []
        
        category = news_data.get("category", "general")
        title = news_data.get("title", "")
        description = news_data.get("description") or news_data.get("summary") or title
        
        if not title:
            return items
        
        world_category = self._map_category(category)
        abstract_title = self._abstractize_text(title)
        abstract_body = self._abstractize_text(description) if description else abstract_title
        
        state_hint = self._extract_state_hint(category, description)
        npc_topic_hint = self._extract_npc_topic_hint(category, description)
        mood_shift_hint = self._extract_mood_shift_hint(category, description)
        
        if category in ["科技", "国际", "财经"]:
            item = WorldContentItem(
                content_type=ContentType.BRIEF,
                title=f"城中简报：{world_category}动态",
                body=f"据城中消息，{abstract_body}",
                summary=abstract_title[:50],
                tags=["简报", world_category],
                source_type="translated_reality",
                priority=5,
                metadata={
                    "original_category": category,
                    "state_hint": state_hint,
                    "npc_topic_hint": npc_topic_hint,
                    "mood_shift_hint": mood_shift_hint
                }
            )
            items.append(item)
        else:
            item = WorldContentItem(
                content_type=ContentType.RUMOR,
                title=f"坊间传闻",
                body=f"听说{abstract_body}",
                summary=abstract_title[:30],
                tags=["传闻", world_category],
                source_type="translated_reality",
                priority=4,
                metadata={
                    "original_category": category,
                    "state_hint": state_hint,
                    "npc_topic_hint": npc_topic_hint,
                    "mood_shift_hint": mood_shift_hint
                }
            )
            items.append(item)
        
        return items
    
    def translate_holiday(
        self, 
        holiday_data: Dict[str, Any]
    ) -> WorldContentItem:
        """
        转译节日数据
        
        Args:
            holiday_data: 节日数据
            
        Returns:
            公告内容条目
        """
        holiday_name = holiday_data.get("name", "节日")
        
        return WorldContentItem(
            content_type=ContentType.BULLETIN,
            title=f"城中公告：{holiday_name}",
            body=f"今天是{holiday_name}，城中洋溢着节日的气氛。愿大家度过愉快的一天。",
            summary=f"今日是{holiday_name}",
            tags=["公告", "节日"],
            source_type="translated_reality",
            priority=7,
            metadata={
                "holiday_name": holiday_name
            }
        )
    
    def generate_atmosphere(
        self, 
        time_of_day: str,
        weather: str,
        location: str = "城中"
    ) -> WorldContentItem:
        """
        生成氛围条目
        
        根据时间和天气生成场景氛围描述。
        
        Args:
            time_of_day: 时段（morning, afternoon, evening, night）
            weather: 天气
            location: 地点
            
        Returns:
            氛围内容条目
        """
        atmosphere_templates = {
            "morning": {
                "sunny": "清晨的阳光透过窗户洒进来，街道上开始热闹起来。",
                "cloudy": "清晨的云层遮住了阳光，空气带着一丝凉意。",
                "rainy": "清晨的雨声唤醒了城市，街道上行人匆匆。",
                "default": "新的一天开始了。"
            },
            "afternoon": {
                "sunny": "午后的阳光正烈，街道上行人稀少，都在寻找阴凉处。",
                "cloudy": "午后的云层让温度舒适了不少，适合出门走走。",
                "rainy": "午后的雨还在下，咖啡馆里坐满了避雨的人。",
                "default": "午后时光。"
            },
            "evening": {
                "sunny": "夕阳西下，天空被染成了橙红色，街道上的人们开始回家。",
                "cloudy": "傍晚的云层映着余晖，呈现出美丽的紫红色。",
                "rainy": "傍晚的雨渐渐停了，空气中弥漫着泥土的芬芳。",
                "default": "傍晚时分。"
            },
            "night": {
                "sunny": "夜幕降临，星星点点的灯光亮起，城市换上了另一副面孔。",
                "cloudy": "夜晚的云层遮住了星光，街道显得格外安静。",
                "rainy": "夜雨淅沥，窗外的世界被雨水笼罩。",
                "default": "夜深了。"
            }
        }
        
        time_templates = atmosphere_templates.get(time_of_day, atmosphere_templates["afternoon"])
        body = time_templates.get(weather, time_templates["default"])
        
        return WorldContentItem(
            content_type=ContentType.ATMOSPHERE,
            title=f"{location}的氛围",
            body=body,
            summary=f"{time_of_day}时分，{weather}",
            tags=["氛围", time_of_day],
            source_type="generated",
            priority=3,
            metadata={
                "time_of_day": time_of_day,
                "weather": weather,
                "location": location
            }
        )
    
    def generate_random_rumor(self) -> WorldContentItem:
        """
        生成随机传闻
        
        Returns:
            传闻内容条目
        """
        rumor_templates = [
            ("街角的书店", "听说街角那家书店的老板收藏了一本古籍，从不示人。"),
            ("城中的咖啡馆", "据说城中那家老咖啡馆的墙上，藏着许多人的秘密。"),
            ("公园的长椅", "有人说公园那棵老树下，埋着几十年前的时光胶囊。"),
            ("夜市的摊位", "夜市最深处的那家摊位，据说能买到稀奇古怪的东西。"),
            ("图书馆的角落", "图书馆最里面的角落，有人深夜听到过奇怪的声音。"),
        ]
        
        location, body = self._rng.choice(rumor_templates)
        
        return WorldContentItem(
            content_type=ContentType.RUMOR,
            title=f"坊间传闻：{location}",
            body=body,
            summary=f"关于{location}的传闻",
            tags=["传闻", "坊间"],
            source_type="generated",
            priority=3,
            metadata={
                "location": location
            }
        )
    
    def _map_category(self, category: str) -> str:
        """
        映射新闻类别到世界内类别
        
        Args:
            category: 原始类别
            
        Returns:
            世界内类别
        """
        return self.NEWS_CATEGORY_MAP.get(category, ["城中"])[0]
    
    def _abstractize_text(self, text: str) -> str:
        """
        抽象化文本
        
        去除现实实体名、直接指称，转换为抽象表达。
        
        Args:
            text: 原始文本
            
        Returns:
            抽象化后的文本
        """
        if not text:
            return ""
        
        abstract_text = text
        
        real_entities = [
            "中国", "美国", "日本", "韩国", "欧洲", "亚洲",
            "北京", "上海", "广州", "深圳", "纽约", "东京",
            "特朗普", "拜登", "普京", "习近平",
            "苹果", "谷歌", "微软", "阿里巴巴", "腾讯",
        ]
        
        for entity in real_entities:
            abstract_text = abstract_text.replace(entity, "某地")
        
        abstract_text = re.sub(r'\d{4}年', '近期', abstract_text)
        abstract_text = re.sub(r'\d+月\d+日', '最近', abstract_text)
        
        if len(abstract_text) > 200:
            abstract_text = abstract_text[:200] + "..."
        
        return abstract_text
    
    def _extract_state_hint(self, category: str, text: str) -> str:
        """
        提取状态影响提示
        
        Args:
            category: 新闻类别
            text: 新闻文本
            
        Returns:
            状态影响提示
        """
        hints = {
            "健康": "health_awareness",
            "财经": "market_attention",
            "科技": "tech_interest",
            "体育": "energy_boost",
            "娱乐": "mood_light"
        }
        return hints.get(category, "")
    
    def _extract_npc_topic_hint(self, category: str, text: str) -> str:
        """
        提取 NPC 话题提示
        
        Args:
            category: 新闻类别
            text: 新闻文本
            
        Returns:
            NPC 话题提示
        """
        topic_map = {
            "科技": "technology",
            "国际": "world_affairs",
            "财经": "economy",
            "健康": "wellness",
            "教育": "education",
            "娱乐": "entertainment",
            "体育": "sports"
        }
        return topic_map.get(category, "general")
    
    def _extract_mood_shift_hint(self, category: str, text: str) -> str:
        """
        提取情绪变化提示
        
        Args:
            category: 新闻类别
            text: 新闻文本
            
        Returns:
            情绪变化提示
        """
        negative_keywords = ["危机", "灾难", "战争", "疫情", "下跌", "损失"]
        positive_keywords = ["突破", "增长", "成功", "创新", "胜利", "庆祝"]
        
        text_lower = text.lower() if text else ""
        
        for kw in negative_keywords:
            if kw in text_lower:
                return "slightly_concerned"
        
        for kw in positive_keywords:
            if kw in text_lower:
                return "slightly_uplifted"
        
        return "neutral"
    
    def set_seed(self, seed: int) -> None:
        """
        设置随机种子（用于测试）
        
        Args:
            seed: 随机种子
        """
        self._rng = random.Random(seed)
