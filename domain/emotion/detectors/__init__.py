"""情绪检测器层。

对 transformers 采用软依赖：未安装时不在 import 阶段炸掉整个项目。
"""

__all__ = []

try:
    from domain.emotion.detectors.huggingface_sentiment_detector import HuggingFaceSentimentDetector
    __all__.append("HuggingFaceSentimentDetector")
except Exception:  # pragma: no cover
    HuggingFaceSentimentDetector = None

try:
    from domain.emotion.detectors.deep_learning_detector import DeepLearningEmotionDetector
    __all__.append("DeepLearningEmotionDetector")
except Exception:  # pragma: no cover
    DeepLearningEmotionDetector = None
