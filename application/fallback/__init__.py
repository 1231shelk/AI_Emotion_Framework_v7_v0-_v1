"""
降级响应层

负责失败时的兜底响应。
"""

from application.fallback.responder import FallbackResponder

__all__ = ["FallbackResponder"]
