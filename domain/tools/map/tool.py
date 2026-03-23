"""
地图工具

V6 统一工具协议:
- 所有返回都包含 tool_name 和 source
- 输出字段统一:location, coordinates, route, distance
"""

from typing import Dict, Any, List
import httpx
import logging

from domain.tools.base import BaseTool, ToolResult, ToolType


logger = logging.getLogger(__name__)


class MapTool(BaseTool):
    """地图查询工具(接入高德地图API)"""
    
    @property
    def name(self) -> str:
        return "map"
    
    @property
    def description(self) -> str:
        return "查询位置、规划路线"
    
    @property
    def tool_type(self) -> ToolType:
        return ToolType.MAP
    
    def __init__(self, api_key: str = None, base_url: str = "https://restapi.amap.com/v3"):
        self.api_key = api_key
        self.base_url = base_url
        self._use_mock = not api_key
        
        if self._use_mock:
            logger.warning("Map API key not set, using mock data")
            self._cities = {
                "北京": {"lat": 39.9042, "lng": 116.4074},
                "上海": {"lat": 31.2304, "lng": 121.4737},
                "广州": {"lat": 23.1291, "lng": 113.2644},
                "深圳": {"lat": 22.5431, "lng": 114.0579},
            }
            self._pois = {
                "北京大学": {"lat": 39.9929, "lng": 116.3104},
                "天安门": {"lat": 39.9087, "lng": 116.3975},
                "外滩": {"lat": 31.2304, "lng": 121.4737},
                "东方明珠": {"lat": 31.2397, "lng": 121.4998},
            }
    
    async def execute(self, action: str = "search", **kwargs) -> ToolResult:
        """
        执行地图操作
        
        Args:
            action: 操作类型(search/route/poi)
            **kwargs: 操作参数
            
        Returns:
            地图信息
        """
        
        try:
            if action == "search":
                location = kwargs.get("location", "北京")
                data = await self._search_location(location)
            elif action == "route":
                origin = kwargs.get("origin", "北京")
                destination = kwargs.get("destination", "上海")
                data = await self._plan_route(origin, destination)
            elif action == "poi":
                keyword = kwargs.get("keyword", "餐厅")
                location = kwargs.get("location", "北京")
                data = await self._search_poi(keyword, location)
            else:
                raise Exception(f"未知操作: {action}")
            
            return ToolResult(
                success=True,
                data=data,
                tool_name=self.name,
                source="map_tool"
            )
        except Exception as e:
            logger.error(f"地图操作失败: {e}")
            return ToolResult(
                success=False,
                data=None,
                error=str(e),
                tool_name=self.name,
                source="map_tool"
            )
    
    async def _search_location(self, location: str) -> Dict[str, Any]:
        """搜索位置"""
        if self._use_mock:
            return self._mock_search_location(location)
        return await self._amap_search_location(location)
    
    async def _amap_search_location(self, location: str) -> Dict[str, Any]:
        """调用高德地图API搜索位置"""
        async with httpx.AsyncClient(timeout=10.0) as client:
            url = f"{self.base_url}/geocode/geo"
            params = {
                "address": location,
                "key": self.api_key,
                "output": "json"
            }
            
            response = await client.get(url, params=params)
            data = response.json()
            
            if data.get("status") != "1" or not data.get("geocodes"):
                raise Exception(f"未找到位置: {location}")
            
            geocode = data["geocodes"][0]
            lng, lat = map(float, geocode["location"].split(","))
            
            return {
                "location": location,
                "coordinates": {
                    "latitude": lat,
                    "longitude": lng
                },
                "address": geocode.get("formatted_address", location),
                "adcode": geocode.get("adcode", "")
            }
    
    async def _plan_route(self, origin: str, destination: str) -> Dict[str, Any]:
        if self._use_mock:
            return self._mock_plan_route(origin, destination)
        return await self._amap_plan_route(origin, destination)
    
    async def _amap_plan_route(self, origin: str, destination: str) -> Dict[str, Any]:
        """调用高德地图API规划路线"""
        async with httpx.AsyncClient(timeout=10.0) as client:
            # 先获取起点和终点坐标
            origin_data = await self._amap_search_location(origin)
            dest_data = await self._amap_search_location(destination)
            
            origin_loc = f"{origin_data['coordinates']['longitude']},{origin_data['coordinates']['latitude']}"
            dest_loc = f"{dest_data['coordinates']['longitude']},{dest_data['coordinates']['latitude']}"
            
            # 调用路径规划API
            url = f"{self.base_url}/direction/driving"
            params = {
                "origin": origin_loc,
                "destination": dest_loc,
                "key": self.api_key,
                "output": "json"
            }
            
            response = await client.get(url, params=params)
            data = response.json()
            
            if data.get("status") != "1" or not data.get("route"):
                raise Exception("路线规划失败")
            
            route = data["route"]
            first_path = route.get("paths", [{}])[0]
            
            distance = int(first_path.get("distance", 0))
            duration = int(first_path.get("duration", 0))
            
            return {
                "origin": origin,
                "destination": destination,
                "distance": distance,
                "distance_text": f"{distance/1000:.1f}公里",
                "duration": duration,
                "duration_text": f"{duration//60}分钟",
                "route": "驾车推荐路线",
                "toll": first_path.get("tolls", 0),
                "toll_distance": first_path.get("toll_distance", 0)
            }
    
    async def _search_poi(self, keyword: str, location: str) -> Dict[str, Any]:
        """搜索POI"""
        if self._use_mock:
            return self._mock_search_poi(keyword, location)
        return await self._amap_search_poi(keyword, location)
    
    async def _amap_search_poi(self, keyword: str, location: str) -> Dict[str, Any]:
        """调用高德地图API搜索POI"""
        async with httpx.AsyncClient(timeout=10.0) as client:
            # 获取位置坐标
            loc_data = await self._amap_search_location(location)
            location_param = f"{loc_data['coordinates']['longitude']},{loc_data['coordinates']['latitude']}"
            
            url = f"{self.base_url}/place/around"
            params = {
                "keywords": keyword,
                "location": location_param,
                "key": self.api_key,
                "output": "json",
                "radius": 2000,
                "offset": 10
            }
            
            response = await client.get(url, params=params)
            data = response.json()
            
            if data.get("status") != "1":
                raise Exception("POI搜索失败")
            
            pois = data.get("pois", [])
            results = []
            
            for poi in pois[:10]:
                lng, lat = map(float, poi["location"].split(","))
                results.append({
                    "name": poi.get("name", ""),
                    "address": poi.get("address", ""),
                    "coordinates": {
                        "latitude": lat,
                        "longitude": lng
                    },
                    "distance": int(poi.get("distance", 0)),
                    "type": poi.get("type", "")
                })
            
            return {
                "keyword": keyword,
                "center_location": location,
                "results": results,
                "count": len(results)
            }
    
    def _mock_search_location(self, location: str) -> Dict[str, Any]:
        """模拟位置搜索"""
        import math
        
        if location in self._cities:
            coords = self._cities[location]
        else:
            coords = {"lat": 39.9042 + (hash(location) % 100 - 50) / 1000,
                     "lng": 116.4074 + (hash(location) % 100 - 50) / 1000}
        
        return {
            "location": location,
            "coordinates": {
                "latitude": coords["lat"],
                "longitude": coords["lng"]
            },
            "address": location
        }
    
    def _mock_plan_route(self, origin: str, destination: str) -> Dict[str, Any]:
        """模拟路线规划"""
        import math
        
        orig_data = self._mock_search_location(origin)
        dest_data = self._mock_search_location(destination)
        
        lat1, lng1 = orig_data["coordinates"]["latitude"], orig_data["coordinates"]["longitude"]
        lat2, lng2 = dest_data["coordinates"]["latitude"], dest_data["coordinates"]["longitude"]
        
        dx = (lng2 - lng1) * 111 * math.cos((lat1 + lat2) / 2 * math.pi / 180)
        dy = (lat2 - lat1) * 111
        distance = int(math.sqrt(dx*dx + dy*dy) * 1000)
        
        duration = int(distance / 1000 / 50 * 60)
        
        return {
            "origin": origin,
            "destination": destination,
            "distance": distance,
            "distance_text": f"{distance/1000:.1f}公里",
            "duration": duration,
            "duration_text": f"{duration}分钟",
            "route": "推荐路线"
        }
    
    def _mock_search_poi(self, keyword: str, location: str) -> Dict[str, Any]:
        """模拟POI搜索"""
        import random
        
        loc_data = self._mock_search_location(location)
        
        results = []
        for i in range(5):
            offset_lat = (random.random() - 0.5) * 0.02
            offset_lng = (random.random() - 0.5) * 0.02
            
            results.append({
                "name": f"{keyword} {i+1}",
                "address": f"{location}附近的{keyword}",
                "coordinates": {
                    "latitude": loc_data["coordinates"]["latitude"] + offset_lat,
                    "longitude": loc_data["coordinates"]["longitude"] + offset_lng
                },
                "distance": random.randint(100, 1000)
            })
        
        return {
            "keyword": keyword,
            "center_location": location,
            "results": results,
            "count": len(results)
        }
    
    def get_schema(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "type": self.tool_type.value,
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "description": "操作类型",
                        "enum": ["search", "route", "poi"]
                    },
                    "location": {
                        "type": "string",
                        "description": "位置名称(用于search)"
                    },
                    "origin": {
                        "type": "string",
                        "description": "起点(用于route)"
                    },
                    "destination": {
                        "type": "string",
                        "description": "终点(用于route)"
                    },
                    "keyword": {
                        "type": "string",
                        "description": "POI关键词(用于poi操作)"
                    }
                },
                "required": ["action"]
            }
        }
