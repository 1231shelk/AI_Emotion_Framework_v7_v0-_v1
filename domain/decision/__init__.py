"""
决策模块

@LEGACY @DEPRECATED
此模块已废弃，不再使用。

迁移指南：
=========
- ActionType -> application.orchestration.action_types
- 其他类型已删除，请使用 application.schemas 中的新类型

新代码请使用：
    from application.orchestration.action_types import ActionType
    from application.schemas import (
        EmotionInsight,
        MemoryDecision,
        WorldUpdateProposal,
        WorldContentProposal,
        WorldBrainOutput,
        NPCInteractionHint,
        ActionPlanV2,
        SupervisorDecision,
        FallbackDecision,
        ExecutablePlan
    )
"""

import warnings

warnings.warn(
    "domain.decision is deprecated. "
    "Use application.orchestration.action_types and application.schemas instead.",
    DeprecationWarning,
    stacklevel=2
)

from application.orchestration.action_types import ActionType

__all__ = ["ActionType"]
