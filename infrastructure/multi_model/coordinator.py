"""
多模型协调器

实现多模型管理和智能路由
"""

from typing import Dict, Any, List, Optional
from datetime import datetime
import logging
import asyncio
import time

from .models import ModelType, TaskType, ModelConfig, ModelResponse

logger = logging.getLogger(__name__)


class MultiModelCoordinator:
    """
    多模型协调器
    
    核心功能:
    1. 多模型管理：注册和管理多个LLM模型
    2. 智能路由：根据任务类型、复杂度、成本选择最优模型
    3. 负载均衡：平衡各模型的调用频率
    4. 降级策略：主模型不可用时自动切换备用模型
    """
    
    def __init__(self):
        self.models: Dict[ModelType, ModelConfig] = {}
        self.model_clients: Dict[ModelType, Any] = {}
        
        self.routing_rules: Dict[TaskType, List[ModelType]] = {
            TaskType.CHAT: [ModelType.QWEN, ModelType.LOCAL_LLM, ModelType.GPT35],
            TaskType.EMOTION_ANALYSIS: [ModelType.EMOTION_MODEL, ModelType.LOCAL_LLM],
            TaskType.DECISION: [ModelType.QWEN, ModelType.LOCAL_LLM],
            TaskType.MEMORY: [ModelType.LOCAL_LLM, ModelType.QWEN],
            TaskType.CREATIVE: [ModelType.QWEN, ModelType.GPT4],
            TaskType.ANALYSIS: [ModelType.QWEN, ModelType.LOCAL_LLM],
            TaskType.TRANSLATION: [ModelType.QWEN, ModelType.LOCAL_LLM],
            TaskType.SUMMARY: [ModelType.LOCAL_LLM, ModelType.QWEN],
        }
        
        self.model_stats: Dict[ModelType, Dict[str, Any]] = {}
        self.call_history: List[Dict[str, Any]] = []
        
        self.fallback_chain = [
            ModelType.QWEN,
            ModelType.LOCAL_LLM,
            ModelType.GPT35
        ]
        
        logger.info("MultiModelCoordinator initialized")
    
    def register_model(self, config: ModelConfig, client: Any = None) -> None:
        """
        注册模型
        
        Args:
            config: 模型配置
            client: 模型客户端
        """
        self.models[config.model_type] = config
        if client:
            self.model_clients[config.model_type] = client
        
        self.model_stats[config.model_type] = {
            "total_calls": 0,
            "successful_calls": 0,
            "failed_calls": 0,
            "total_tokens": 0,
            "total_latency_ms": 0.0,
            "last_call_time": None
        }
        
        logger.info(f"Registered model: {config.model_type.value}")
    
    def select_model(self, task_type: TaskType, complexity: float = 0.5,
                    budget_constraint: float = None) -> ModelType:
        """
        智能选择最合适的模型
        
        Args:
            task_type: 任务类型
            complexity: 任务复杂度 (0.0-1.0)
            budget_constraint: 预算约束
            
        Returns:
            选择的模型类型
        """
        candidates = self.routing_rules.get(task_type, [])
        
        if not candidates:
            candidates = self.fallback_chain
        
        available_candidates = [
            m for m in candidates
            if m in self.models and m in self.model_clients
        ]
        
        if not available_candidates:
            logger.warning("No available models, using fallback")
            return self.fallback_chain[0]
        
        if complexity > 0.7:
            for model in available_candidates:
                if model in [ModelType.GPT4, ModelType.QWEN]:
                    return model
        
        if budget_constraint:
            for model in available_candidates:
                config = self.models.get(model)
                if config and config.cost_per_1k_tokens <= budget_constraint:
                    return model
        
        min_calls = float('inf')
        selected_model = available_candidates[0]
        
        for model in available_candidates:
            stats = self.model_stats.get(model, {})
            calls = stats.get("total_calls", 0)
            if calls < min_calls:
                min_calls = calls
                selected_model = model
        
        return selected_model
    
    async def execute_task(self, task_type: TaskType, prompt: str,
                          complexity: float = 0.5,
                          model_override: ModelType = None,
                          **kwargs) -> ModelResponse:
        """
        执行任务
        
        Args:
            task_type: 任务类型
            prompt: 输入提示
            complexity: 任务复杂度
            model_override: 指定使用的模型
            
        Returns:
            模型响应
        """
        if model_override:
            model_type = model_override
        else:
            model_type = self.select_model(task_type, complexity)
        
        if model_type not in self.model_clients:
            for fallback in self.fallback_chain:
                if fallback in self.model_clients:
                    model_type = fallback
                    break
            else:
                return ModelResponse(
                    content="",
                    model_type=model_type,
                    tokens_used=0,
                    latency_ms=0,
                    success=False,
                    error="No available models"
                )
        
        start_time = time.time()
        
        try:
            client = self.model_clients[model_type]
            config = self.models[model_type]
            
            if hasattr(client, 'generate'):
                content = await client.generate(prompt, **kwargs)
            elif hasattr(client, 'chat'):
                content = await client.chat(
                    [{"role": "user", "content": prompt}],
                    **kwargs
                )
            elif callable(client):
                content = client(prompt, **kwargs)
            else:
                raise ValueError(f"Invalid client for model {model_type}")
            
            latency_ms = (time.time() - start_time) * 1000
            
            self._update_stats(model_type, True, len(prompt) + len(content), latency_ms)
            
            return ModelResponse(
                content=content,
                model_type=model_type,
                tokens_used=len(prompt) + len(content),
                latency_ms=latency_ms,
                success=True
            )
            
        except Exception as e:
            latency_ms = (time.time() - start_time) * 1000
            self._update_stats(model_type, False, 0, latency_ms)
            
            logger.error(f"Model {model_type} failed: {e}")
            
            return ModelResponse(
                content="",
                model_type=model_type,
                tokens_used=0,
                latency_ms=latency_ms,
                success=False,
                error=str(e)
            )
    
    def _update_stats(self, model_type: ModelType, success: bool,
                     tokens: int, latency_ms: float) -> None:
        """更新模型统计"""
        if model_type not in self.model_stats:
            self.model_stats[model_type] = {
                "total_calls": 0,
                "successful_calls": 0,
                "failed_calls": 0,
                "total_tokens": 0,
                "total_latency_ms": 0.0
            }
        
        stats = self.model_stats[model_type]
        stats["total_calls"] += 1
        stats["total_tokens"] += tokens
        stats["total_latency_ms"] += latency_ms
        stats["last_call_time"] = datetime.now().isoformat()
        
        if success:
            stats["successful_calls"] += 1
        else:
            stats["failed_calls"] += 1
        
        self.call_history.append({
            "model": model_type.value,
            "success": success,
            "tokens": tokens,
            "latency_ms": latency_ms,
            "timestamp": datetime.now().isoformat()
        })
        
        if len(self.call_history) > 1000:
            self.call_history = self.call_history[-1000:]
    
    def get_model_stats(self, model_type: ModelType = None) -> Dict[str, Any]:
        """获取模型统计"""
        if model_type:
            return self.model_stats.get(model_type, {})
        
        return {
            "models": dict(self.model_stats),
            "total_calls": sum(s.get("total_calls", 0) for s in self.model_stats.values()),
            "recent_calls": self.call_history[-10:]
        }
    
    def set_routing_rule(self, task_type: TaskType, models: List[ModelType]) -> None:
        """设置路由规则"""
        self.routing_rules[task_type] = models
        logger.info(f"Updated routing rule for {task_type.value}: {[m.value for m in models]}")
    
    def get_available_models(self) -> List[ModelType]:
        """获取可用模型列表"""
        return list(self.models.keys())
