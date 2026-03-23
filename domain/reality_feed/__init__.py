"""
现实素材模块

提供现实世界素材的采集和管理功能。
这些素材将被转译为虚拟世界内容，不会直接影响 Agent 状态。
"""

from .models import RealitySignal, RealitySignalType
from .service import RealityFeedService

__all__ = [
    "RealitySignal",
    "RealitySignalType",
    "RealityFeedService",
]
