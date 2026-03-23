"""
主动交互服务

V5 核心组件：主动消息候选生成。
"""

from typing import Dict, Any, Optional
from dataclasses import dataclass
from datetime import datetime
import logging
import random

from domain.proactivity.models import ProactiveMessage, TriggerType

logger = logging.getLogger(__name__)


@dataclass
class ProactiveMessageCandidate:
    """主动消息候选（仅候选，不直接发送）"""
    id: str
    trigger_type: str
    suggested_content: str
    priority: int
    cooldown_key: str
    cooldown_seconds: int
    reason: str
    timestamp: datetime = None

    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()


class ProactiveInteractionService:
    """主动交互服务。

    兼容说明：
    - 新接口：check_and_generate_candidate()
    - 旧接口：check_and_generate()，返回 ProactiveMessage
    - 允许注入 memory_service，但当前版本不依赖它，保留参数仅为兼容旧工厂代码。
    """

    GREETINGS = [
        "最近怎么样？有什么想聊的吗？",
        "今天心情如何？",
        "有什么我可以帮你的吗？",
        "好久没聊了，最近还好吗？"
    ]

    REMINDERS = [
        "记得按时吃饭哦~",
        "不要太累了，注意休息",
        "天气变凉了，记得加衣服"
    ]

    def __init__(self, memory_service=None):
        self.memory_service = memory_service
        self.last_interaction_time = datetime.now().timestamp()
        self._candidate_counter = 0
        self._cooldown_registry: Dict[str, float] = {}

    def update_last_interaction(self) -> None:
        self.last_interaction_time = datetime.now().timestamp()

    async def check_and_generate_candidate(self) -> Optional[ProactiveMessageCandidate]:
        current_time = datetime.now().timestamp()
        elapsed = current_time - self.last_interaction_time

        if elapsed < 300:
            return None

        if random.random() > 0.3:
            return None

        self._candidate_counter += 1

        if elapsed > 3600:
            suggested_content = random.choice(self.GREETINGS)
            trigger_type = "long_silence"
            cooldown_key = f"proactive_{trigger_type}"
            cooldown_seconds = 7200
            reason = f"用户已沉默 {int(elapsed / 60)} 分钟"
        else:
            suggested_content = random.choice(self.REMINDERS)
            trigger_type = "reminder"
            cooldown_key = f"proactive_{trigger_type}"
            cooldown_seconds = 3600
            reason = "定时提醒"

        if self.is_in_cooldown(cooldown_key, cooldown_seconds):
            return None

        candidate = ProactiveMessageCandidate(
            id=f"candidate_{self._candidate_counter}",
            trigger_type=trigger_type,
            suggested_content=suggested_content,
            priority=5 if elapsed > 3600 else 3,
            cooldown_key=cooldown_key,
            cooldown_seconds=cooldown_seconds,
            reason=reason,
        )
        self.register_cooldown(cooldown_key)
        return candidate

    async def check_and_generate(self) -> Optional[ProactiveMessage]:
        """兼容旧后台运行时接口，返回旧版 ProactiveMessage。"""
        candidate = await self.check_and_generate_candidate()
        if not candidate:
            return None
        trigger = TriggerType.TIME if candidate.trigger_type == 'reminder' else TriggerType.IDLE
        return ProactiveMessage(
            content=candidate.suggested_content,
            trigger_type=trigger,
            priority=candidate.priority,
            timestamp=candidate.timestamp.timestamp(),
        )

    def is_in_cooldown(self, cooldown_key: str, cooldown_seconds: int = 3600) -> bool:
        if cooldown_key not in self._cooldown_registry:
            return False
        last_time = self._cooldown_registry[cooldown_key]
        return (datetime.now().timestamp() - last_time) < cooldown_seconds

    def register_cooldown(self, cooldown_key: str) -> None:
        self._cooldown_registry[cooldown_key] = datetime.now().timestamp()

    def get_stats(self) -> Dict[str, Any]:
        return {
            "last_interaction": self.last_interaction_time,
            "candidate_counter": self._candidate_counter,
            "active_cooldowns": len(self._cooldown_registry)
        }
