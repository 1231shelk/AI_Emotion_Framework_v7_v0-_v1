"""
虚拟世界规则

定义世界状态变化的规则和常量。
"""

from typing import Dict, Any
from domain.virtual_world.state import ActivityType, WeatherType, LocationType, Location


ENERGY_MIN = 0.0
ENERGY_MAX = 100.0
HUNGER_MIN = 0.0
HUNGER_MAX = 100.0
TEMPERATURE_MIN = 0.0
TEMPERATURE_MAX = 40.0

ENERGY_DECAY_RATE = 0.1
HUNGER_INCREASE_RATE = 0.2
TEMPERATURE_CHANGE_RANGE = 0.5

WEATHER_CHANGE_PROBABILITY = 0.01
EVENT_COOLDOWN_SECONDS = 300
MAX_RECENT_EVENTS = 20

LOW_ENERGY_THRESHOLD = 20.0
HIGH_HUNGER_THRESHOLD = 80.0


ACTION_IMPACTS: Dict[str, Dict[str, float]] = {
    "rest": {"energy": 15.0, "hunger": 5.0},
    "eat": {"hunger": -40.0, "energy": 5.0},
    "exercise": {"energy": -10.0, "hunger": 15.0},
    "socialize": {"energy": -5.0, "hunger": 5.0},
    "study": {"energy": -8.0, "hunger": 3.0},
    "walk": {"energy": -3.0, "hunger": 2.0}
}

LOCATION_ENERGY_COST = 5.0


def get_default_locations() -> Dict[LocationType, Location]:
    """
    获取所有默认位置
    
    Returns:
        位置字典
    """
    return {
        LocationType.DORMITORY: Location(
            name="宿舍",
            description="安静的休息场所",
            activities=[ActivityType.RESTING, ActivityType.STUDYING, ActivityType.SOCIALIZING],
            location_type=LocationType.DORMITORY
        ),
        LocationType.CLASSROOM: Location(
            name="教室",
            description="学习的地方",
            activities=[ActivityType.STUDYING, ActivityType.SOCIALIZING],
            location_type=LocationType.CLASSROOM
        ),
        LocationType.LIBRARY: Location(
            name="图书馆",
            description="安静的学习场所",
            activities=[ActivityType.STUDYING, ActivityType.RESTING],
            location_type=LocationType.LIBRARY
        ),
        LocationType.CAFETERIA: Location(
            name="食堂",
            description="吃饭的地方",
            activities=[ActivityType.EATING, ActivityType.SOCIALIZING],
            location_type=LocationType.CAFETERIA
        ),
        LocationType.PARK: Location(
            name="公园",
            description="户外活动场所",
            activities=[ActivityType.WALKING, ActivityType.EXERCISING, ActivityType.SOCIALIZING],
            location_type=LocationType.PARK
        )
    }


def clamp_energy(value: float) -> float:
    """
    将能量值限制在有效范围内
    
    Args:
        value: 原始值
        
    Returns:
        限制后的值
    """
    return max(ENERGY_MIN, min(ENERGY_MAX, value))


def clamp_hunger(value: float) -> float:
    """
    将饥饿值限制在有效范围内
    
    Args:
        value: 原始值
        
    Returns:
        限制后的值
    """
    return max(HUNGER_MIN, min(HUNGER_MAX, value))


def clamp_temperature(value: float) -> float:
    """
    将温度限制在有效范围内
    
    Args:
        value: 原始值
        
    Returns:
        限制后的值
    """
    return max(TEMPERATURE_MIN, min(TEMPERATURE_MAX, value))


def get_activity_for_state(energy: float, hunger: float, current_activity: ActivityType) -> ActivityType:
    """
    根据状态获取建议的活动
    
    Args:
        energy: 能量值
        hunger: 饥饿值
        current_activity: 当前活动
        
    Returns:
        建议的活动
    """
    if energy < LOW_ENERGY_THRESHOLD:
        return ActivityType.RESTING
    elif hunger > HIGH_HUNGER_THRESHOLD:
        return ActivityType.EATING
    return current_activity
