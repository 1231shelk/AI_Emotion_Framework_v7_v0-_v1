"""
CLI 调试渲染器

负责在命令行界面输出调试信息，如情绪状态、世界状态等。
"""

from typing import Any, Optional


class DebugRenderer:
    """
    调试渲染器
    
    将内部状态以可读格式输出到命令行。
    """
    
    def __init__(self, enabled: bool = True):
        """
        初始化调试渲染器
        
        Args:
            enabled: 是否启用调试输出
        """
        self.enabled = enabled
    
    def render_emotion_state(self, emotional_state: Any) -> None:
        """
        渲染情绪状态
        
        Args:
            emotional_state: 情绪状态对象
        """
        if not self.enabled or emotional_state is None:
            return
        
        print("\n" + "=" * 50)
        print("📊 情绪分析结果")
        print("=" * 50)
        
        if emotional_state.emotions:
            print("\n🎭 情绪分布:")
            sorted_emotions = sorted(
                emotional_state.emotions.items(),
                key=lambda x: x[1],
                reverse=True
            )
            for emotion_type, strength in sorted_emotions:
                bar_length = int(strength * 20)
                bar = "#" * bar_length + "-" * (20 - bar_length)
                emotion_name = emotion_type.value if hasattr(emotion_type, 'value') else str(emotion_type)
                print(f"  {emotion_name:12} [{bar}] {strength:.3f}")
        
        dominant = emotional_state.get_dominant_emotion()
        if dominant:
            emotion_name = dominant[0].value if hasattr(dominant[0], 'value') else str(dominant[0])
            print(f"\n🎯 主导情绪: {emotion_name} (强度: {dominant[1]:.3f})")
        
        valence = emotional_state.valence
        valence_desc = "积极" if valence > 0 else "消极" if valence < 0 else "中性"
        print(f"\n📈 效价 (Valence): {valence:+.3f} ({valence_desc})")
        
        arousal = emotional_state.arousal
        arousal_desc = "高唤醒" if arousal > 0.5 else "低唤醒"
        print(f"📈 唤醒度 (Arousal): {arousal:.3f} ({arousal_desc})")
        
        print("=" * 50 + "\n")
    
    def render_world_state(self, world_state: Any) -> None:
        """
        渲染世界状态
        
        Args:
            world_state: 世界状态对象
        """
        if not self.enabled or world_state is None:
            return
        
        print("\n" + "-" * 30)
        print("🌍 虚拟世界状态")
        print("-" * 30)
        print(f"  时间: {world_state.time.hour:02d}:{world_state.time.minute:02d}")
        print(f"  地点: {world_state.location.name}")
        print(f"  天气: {world_state.weather.value}")
        print(f"  温度: {world_state.temperature:.1f}°C")
        print(f"  活动: {world_state.activity.value}")
        print(f"  能量: {world_state.energy:.1f}%")
        print(f"  饥饿: {world_state.hunger:.1f}%")
        print("-" * 30 + "\n")
    
    def render_agent_response(self, response: Any) -> None:
        """
        渲染 Agent 响应
        
        Args:
            response: AgentResponse 对象
        """
        if not self.enabled or response is None:
            return
        
        print(f"\n小雨: {response.text}")
        print("-" * 50)
    
    def render_message(self, role: str, content: str) -> None:
        """
        渲染消息
        
        Args:
            role: 角色 (user/agent)
            content: 消息内容
        """
        if not self.enabled:
            return
        
        if role == "user":
            print(f"你: {content}")
        else:
            print(f"小雨: {content}")
            print("-" * 50)
    
    def render_error(self, error: str) -> None:
        """
        渲染错误信息
        
        Args:
            error: 错误信息
        """
        print(f"\n❌ 错误: {error}\n")
    
    def render_info(self, message: str) -> None:
        """
        渲染信息
        
        Args:
            message: 信息内容
        """
        print(f"\nℹ️  {message}\n")
