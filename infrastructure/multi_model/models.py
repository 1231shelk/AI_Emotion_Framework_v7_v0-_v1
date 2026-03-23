"""
多模型数据模型

定义模型相关的数据结构
"""

from typing import Dict, Any, Optional
from dataclasses import dataclass
from enum import Enum


class ModelType(Enum):
    """模型类型"""
    GPT35 = "gpt-3.5-turbo"
    GPT4 = "gpt-4"
    CLAUDE = "claude-3"
    QWEN = "qwen"
    LOCAL_LLM = "local_llm"
    EMOTION_MODEL = "emotion_model"


class TaskType(Enum):
    """任务类型"""
    CHAT = "chat"
    EMOTION_ANALYSIS = "emotion_analysis"
    DECISION = "decision"
    MEMORY = "memory"
    CREATIVE = "creative"
    ANALYSIS = "analysis"
    TRANSLATION = "translation"
    SUMMARY = "summary"


@dataclass
class ModelConfig:
    """模型配置"""
    model_type: ModelType
    model_name: str
    max_tokens: int = 4096
    temperature: float = 0.7
    cost_per_1k_tokens: float = 0.0
    supports_streaming: bool = True
    supports_functions: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "model_type": self.model_type.value,
            "model_name": self.model_name,
            "max_tokens": self.max_tokens,
            "temperature": self.temperature,
            "cost_per_1k_tokens": self.cost_per_1k_tokens
        }


@dataclass
class ModelResponse:
    """模型响应"""
    content: str
    model_type: ModelType
    tokens_used: int
    latency_ms: float
    success: bool = True
    error: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "content": self.content,
            "model_type": self.model_type.value,
            "tokens_used": self.tokens_used,
            "latency_ms": self.latency_ms,
            "success": self.success,
            "error": self.error
        }
