"""
现实素材数据模型

@DEPRECATED
此文件已废弃，仅作为兼容导入保留。

正式定义位置：
    from application.schemas import RealitySignal, RealitySignalType

第二次整改：
- RealitySignal 已移至 application/schemas/reality.py
- 此文件仅保留向后兼容导入
"""

from application.schemas.reality import (
    RealitySignal,
    RealitySignalType,
    WeatherSignal,
    NewsSignal,
    HolidaySignal,
    TimeSignal
)

__all__ = [
    "RealitySignal",
    "RealitySignalType",
    "WeatherSignal",
    "NewsSignal",
    "HolidaySignal",
    "TimeSignal"
]
