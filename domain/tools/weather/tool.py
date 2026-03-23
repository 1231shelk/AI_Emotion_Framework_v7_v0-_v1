"""
天气工具

V6 统一工具协议:
- 所有返回都包含 tool_name 和 source
- 输出字段统一:temperature, weather, humidity, wind
"""

from typing import Dict, Any
from datetime import datetime
import random
import httpx
import logging

from domain.tools.base import BaseTool, ToolResult, ToolType

logger = logging.getLogger(__name__)

class WeatherTool(BaseTool):
    """天气查询工具(接入和风天气API)"""
    
    @property
    def name(self) -> str:
        return "weather"
    
    @property
    def description(self) -> str:
        return "查询指定城市的天气信息"
    
    @property
    def tool_type(self) -> ToolType:
        return ToolType.WEATHER
    
    def __init__(self, api_key: str = None, base_url: str = "https://devapi.qweather.com/v7"):
        self.api_key = api_key
        self.base_url = base_url
        self._use_mock = not api_key
        
        if self._use_mock:
            logger.warning("Weather API key not set, using mock data")
            self._mock_data = {
                "北京": {"temp": 22, "weather": "晴朗", "humidity": 45, "wind": "北风3级"},
                "上海": {"temp": 26, "weather": "多云", "humidity": 60, "wind": "东南风2级"},
                "广州": {"temp": 30, "weather": "阵雨", "humidity": 75, "wind": "南风2级"},
                "深圳": {"temp": 29, "weather": "晴间多云", "humidity": 70, "wind": "东风2级"},
                "成都": {"temp": 24, "weather": "阴天", "humidity": 55, "wind": "微风"},
                "杭州": {"temp": 25, "weather": "晴朗", "humidity": 50, "wind": "东风2级"},
            }
    
    async def execute(self, city: str = "北京", **kwargs) -> ToolResult:
        """
        查询天气
        
        Args:
            city: 城市名称
            
        Returns:
            天气信息
        """
        try:
            weather_data = await self._get_weather_data(city)
            
            return ToolResult(
                success=True,
                data=weather_data,
                tool_name=self.name,
                source="weather_tool"
            )
        except Exception as e:
            ogger.error(f"天气查询失败: {e}")
            return ToolResult(
                success=False,
                data=None,
                error=str(e),
                tool_name=self.name,
                source="weather_tool"
            )
    

    async def _get_weather_data(self, city: str) -> Dict[str, Any]:
        """获取天气数据(真实API或模拟数据)"""
        if self._use_mock:
            return self._get_mock_weather(city)
        
        return await self._get_qweather_data(city)
    
    async def _get_qweather_data(self, city: str) -> Dict[str, Any]:
        """
        调用和风天气API获取真实天气数据
        
        和风天气API文档: https://dev.qweather.com/
        """
        async with httpx.AsyncClient(timeout=10.0) as client:
            # 第一步:通过城市名称获取Location ID
            geo_url = f"{self.base_url}/city/lookup"
            geo_params = {
                "location": city,
                "key": self.api_key
            }
            
            geo_response = await client.get(geo_url, params=geo_params)
            geo_data = geo_response.json()
            
            if geo_data.get("code") != "200" or not geo_data.get("location"):
                raise Exception(f"未找到城市: {city}")
            
            location_id = geo_data["location"][0]["id"]
            
            # 第二步:获取实时天气
            weather_url = f"{self.base_url}/weather/now"
            weather_params = {
                "location": location_id,
                "key": self.api_key
            }
            
            weather_response = await client.get(weather_url, params=weather_params)
            weather_data = weather_response.json()
            
            if weather_data.get("code") != "200":
                raise Exception(f"天气查询失败: {weather_data.get('message', '未知错误')}")
            
            now = weather_data["now"]
            
            # 转换和风天气的天气代码为中文描述
            weather_desc = self._get_weather_description(now.get("text", ""))
            
            return {
                "city": city,
                "temperature": float(now.get("temp", 0)),
                "weather": weather_desc,
                "humidity": int(now.get("humidity", 0)),
                "wind": f"{now.get('windDir', '')}{now.get('windScale', '')}级",
                "update_time": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "suggestion": self._get_suggestion(float(now.get("temp", 0)), weather_desc)
            }
        
    def _get_weather_description(self, qweather_text: str) -> str:
        """和风天气描述转换(直接使用和风天气返回的文本)"""
        return qweather_text if qweather_text else "未知"
            
    
    def _get_mock_weather(self, city: str) -> Dict[str, Any]:
        """获取模拟天气数据"""
        import random
        
        if city in self._mock_data:
            base_data = self._mock_data[city].copy()
        else:
            base_data = {
                "temp": random.randint(15, 35),
                "weather": random.choice(["晴朗", "多云", "阴天", "小雨"]),
                "humidity": random.randint(30, 80),
                "wind": "微风"
            }
        
        temp_variation = random.uniform(-2, 2)
        base_data["temp"] = round(base_data["temp"] + temp_variation, 1)
        
        return {
            "city": city,
            "temperature": base_data["temp"],
            "weather": base_data["weather"],
            "humidity": base_data["humidity"],
            "wind": base_data["wind"],
            "update_time": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "suggestion": self._get_suggestion(base_data["temp"], base_data["weather"])
        }
    
    def _get_suggestion(self, temp: float, weather: str) -> str:
        """生成穿衣建议"""
        suggestions = []
        
        if temp < 10:
            suggestions.append("天气较冷,建议穿厚外套")
        elif temp < 20:
            suggestions.append("天气凉爽,适合穿薄外套")
        elif temp < 28:
            suggestions.append("天气舒适,适合穿长袖或薄衫")
        else:
            suggestions.append("天气炎热,建议穿短袖短裤")
        
        if "雨" in weather:
            suggestions.append("记得带伞")
        elif "晴" in weather or "晴朗" in weather:
            suggestions.append("紫外线较强,注意防晒")
        
        return ";".join(suggestions)
    
    def get_schema(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "type": self.tool_type.value,
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {
                        "type": "string",
                        "description": "要查询的城市名称"
                    }
                },
                "required": ["city"]
            }
        }
