"""
降级响应策略

当 LLM 调用失败时，提供基于情绪状态的降级回复。
"""

from typing import Any, Optional


class FallbackResponder:
    """
    降级响应器
    
    根据 emotional_state 生成合理的降级回复。
    支持多种 fallback 场景：网络失败、本地模型失败、安全审查、空输入等。
    """
    
    def __init__(self, default_message: str = "我理解你的意思。让我思考一下..."):
        """
        初始化降级响应器
        
        Args:
            default_message: 默认回复消息
        """
        self.default_message = default_message
        
        self.emotion_responses = {
            'joy': "看到你这么开心，我也感到很高兴！能分享一下是什么让你这么开心吗？",
            'happy': "看到你这么开心，我也感到很高兴！能分享一下是什么让你这么开心吗？",
            'sadness': "听到你难过我很心疼。能告诉我发生什么事了吗？也许我可以陪你聊聊天，或者帮你想办法。",
            'sad': "听到你难过我很心疼。能告诉我发生什么事了吗？也许我可以陪你聊聊天，或者帮你想办法。",
            'anger': "我理解你的愤怒，让我们冷静下来一起解决问题。发生什么事了？",
            'angry': "我理解你的愤怒，让我们冷静下来一起解决问题。发生什么事了？",
            'fear': "我理解你的担心，让我们一起面对这个问题。",
            'surprise': "看来发生了什么意外的事！能跟我说说吗？",
            'disgust': "我理解你的感受。有什么我可以帮你的吗？",
            'trust': "谢谢你的信任！有什么我可以帮你的吗？",
            'anticipation': "看起来你在期待什么！能跟我分享一下吗？",
            'love': "感受到你的爱意！这真美好。",
            'admiration': "你真让人敬佩！",
            'confusion': "有什么让你困惑的吗？让我帮你理清思路。",
            'curiosity': "你对什么感兴趣呢？让我来帮你探索。",
            'excitement': "看起来你很兴奋！发生什么好事了？",
            'gratitude': "不用客气，能帮到你我很高兴！"
        }
    
    def generate(self, emotional_state: Any, fallback_type: str = "llm_failure") -> str:
        """
        生成降级回复
        
        Args:
            emotional_state: 情绪状态对象
            fallback_type: 降级类型 (llm_failure, network_error, timeout, safety_filter 等)
            
        Returns:
            降级回复文本
        """
        if fallback_type == "empty_input":
            return "你想说点什么呢？我在这里听着。"
        
        if fallback_type == "safety_filter":
            return "我理解你的意思，但这个话题我可能不太适合讨论。我们可以聊点别的吗？"
        
        if emotional_state is None:
            return self.default_message
        
        dominant_emotion = emotional_state.get_dominant_emotion()
        
        if dominant_emotion:
            emotion_type, strength = dominant_emotion
            emotion_name = emotion_type.value if hasattr(emotion_type, 'value') else str(emotion_type)
            
            response = self.emotion_responses.get(emotion_name)
            if response:
                return response
        
        return self.default_message
    
    def generate_network_error(self) -> str:
        """生成网络错误回复"""
        return "抱歉，我遇到了一些网络问题。请稍后再试一次。"
    
    def generate_timeout(self) -> str:
        """生成超时回复"""
        return "抱歉，响应时间有点长。请再试一次。"
    
    def generate_rate_limit(self) -> str:
        """生成限流回复"""
        return "我现在有点忙，请稍等一下再继续我们的对话。"
