"""
视图模型定义

V7 可观测层核心：
- 定义统一的展示视图模型
- CLI/API/Web 都消费这些模型
- 不直接暴露业务对象

设计原则：
- 视图模型只包含展示需要的字段
- 所有字段都是简单类型（str/int/float/bool/list/dict）
- 提供默认值，避免 None 导致展示异常
"""

from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field


@dataclass
class BrainTraceView:
    """
    单脑展示视图
    
    用于展示单个脑的结论卡片。
    """
    brain_name: str = ""
    display_name: str = ""
    triggered: bool = False
    conclusion: str = ""
    key_fields: Dict[str, Any] = field(default_factory=dict)
    influence_target: List[str] = field(default_factory=list)
    duration_ms: int = 0
    has_error: bool = False
    error_msg: str = ""


@dataclass
class ExecutionTraceView:
    """
    执行展示视图
    
    用于展示工具执行和 NPC 交互结果。
    """
    tools_executed: List[str] = field(default_factory=list)
    tools_failed: List[str] = field(default_factory=list)
    npc_interacted: bool = False
    npc_name: str = ""
    npc_mode: str = ""
    world_content_included: bool = False
    world_content_source: str = ""
    execution_mode: str = "respond_only"
    has_result: bool = False


@dataclass
class ReplyGateView:
    """
    回复门控视图
    
    用于展示最终回复生成时的门控决策。
    """
    world_content_allowed: bool = False
    world_content_reason: str = ""
    world_expand_allowed: bool = False
    world_expand_reason: str = ""
    npc_allowed: bool = False
    npc_reason: str = ""
    tool_result_included: bool = False
    final_style: str = "friendly"
    final_length: str = "medium"
    model_tier: str = "standard"
    fallback_triggered: bool = False
    fallback_reason: str = ""


@dataclass
class PlanDiffView:
    """
    计划对比视图
    
    用于展示 Behavior 原计划 vs Supervisor 裁决 vs 最终计划。
    """
    original_action: str = ""
    original_mode: str = ""
    original_world_expression: str = "suppressed"
    
    supervisor_overridden: bool = False
    override_action: str = ""
    override_world_expression: str = ""
    suppress_tool: bool = False
    suppress_npc: bool = False
    override_reason: str = ""
    
    final_action: str = ""
    final_mode: str = ""
    final_world_expression: str = "suppressed"
    
    candidate_actions: List[str] = field(default_factory=list)
    suppressed_actions: List[str] = field(default_factory=list)
    suppression_reasons: Dict[str, str] = field(default_factory=dict)


@dataclass
class DecisionChainView:
    """
    决策链视图
    
    用于展示因果链：为什么最终回复变成这样。
    """
    steps: List[Dict[str, str]] = field(default_factory=list)
    
    def add_step(self, source: str, effect: str, detail: str = "") -> None:
        self.steps.append({
            "source": source,
            "effect": effect,
            "detail": detail
        })


@dataclass
class TurnTraceView:
    """
    单轮完整展示视图
    
    这是展示层的顶层模型，包含一轮对话的所有展示信息。
    """
    turn_id: str = ""
    phase: str = "initialized"
    
    user_input_summary: str = ""
    user_input_full: str = ""
    
    primary_intent: str = ""
    dominant_brain: str = ""
    final_action: str = ""
    
    has_world_content: bool = False
    has_npc: bool = False
    has_tool: bool = False
    
    model_tier: str = "standard"
    total_duration_ms: int = 0
    has_error: bool = False
    error_msg: str = ""
    
    timeline: List[str] = field(default_factory=list)
    timeline_durations: Dict[str, int] = field(default_factory=dict)
    
    brain_views: List[BrainTraceView] = field(default_factory=list)
    
    plan_diff: PlanDiffView = field(default_factory=PlanDiffView)
    
    execution_view: ExecutionTraceView = field(default_factory=ExecutionTraceView)
    
    reply_gate: ReplyGateView = field(default_factory=ReplyGateView)
    
    decision_chain: DecisionChainView = field(default_factory=DecisionChainView)
    
    final_response: str = ""
    response_source: str = ""
    
    warnings: List[str] = field(default_factory=list)
    
    def get_brain_view(self, brain_name: str) -> Optional[BrainTraceView]:
        for view in self.brain_views:
            if view.brain_name == brain_name:
                return view
        return None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "turn_id": self.turn_id,
            "phase": self.phase,
            "user_input_summary": self.user_input_summary,
            "primary_intent": self.primary_intent,
            "dominant_brain": self.dominant_brain,
            "final_action": self.final_action,
            "has_world_content": self.has_world_content,
            "has_npc": self.has_npc,
            "has_tool": self.has_tool,
            "model_tier": self.model_tier,
            "total_duration_ms": self.total_duration_ms,
            "has_error": self.has_error,
            "error_msg": self.error_msg,
            "timeline": self.timeline,
            "brain_views": [bv.__dict__ for bv in self.brain_views],
            "plan_diff": self.plan_diff.__dict__,
            "execution_view": self.execution_view.__dict__,
            "reply_gate": self.reply_gate.__dict__,
            "decision_chain": {"steps": self.decision_chain.steps},
            "final_response": self.final_response,
            "response_source": self.response_source,
            "warnings": self.warnings
        }
