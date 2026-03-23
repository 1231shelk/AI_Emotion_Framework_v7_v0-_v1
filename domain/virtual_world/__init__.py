"""
虚拟世界模块

V5 核心组件：世界状态管理。
"""

from .service import VirtualWorldService, WorldState, WorldEvent, Weather, Location

__all__ = [
    "VirtualWorldService",
    "WorldState",
    "WorldEvent",
    "Weather",
    "Location"
]
