"""
世界内容模块

提供虚拟世界资讯内容的存储、检索和管理功能。
包括公告、传闻、天气播报、世界简报等。
"""

from .models import ContentType, WorldContentItem, WorldContentSnapshot
from .repository import InMemoryWorldContentRepository
from .translator import WorldContentTranslator
from .service import WorldContentService

__all__ = [
    "ContentType",
    "WorldContentItem",
    "WorldContentSnapshot",
    "InMemoryWorldContentRepository",
    "WorldContentTranslator",
    "WorldContentService",
]
