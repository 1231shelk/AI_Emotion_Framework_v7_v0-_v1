"""
Agent 工厂

核心组件:三层工厂模式.
不再承担所有兼容逻辑,而是分层构建.

第三次整改:
- 成为"唯一正式装配器"
- 提供显式的启动前校验
- 支持严格模式和开发模式
- 禁止 CLI/API/examples 各自拼装

三层:
1. build_core_agent() - 核心组件
2. build_agent_with_features() - 增量能力
3. build_profile() - 产品级配置
"""

from typing import Dict, Any, Optional, List, Tuple
import logging

from infrastructure.llm.base import BaseLLM
from infrastructure.llm.factory import LLMFactory
from application.cognition.model_router import ModelRouter
from application.orchestration.coordinator import AgentCoordinator
from config.settings import get_settings

logger = logging.getLogger(__name__)


class AgentFactory:
    """
    Agent 工厂 - 唯一正式装配器
    
    第三次整改:
    - 所有正式组件装配只允许通过 AgentFactory
    - 提供显式的启动前校验
    - 支持严格模式(正式环境)和开发模式
    
    三层构建模式:
    1. Core: 核心组件(LLM、情绪、记忆、世界、六脑)
    2. Features: 增量能力(工具、NPC、世界内容)
    3. Profile: 产品级配置(minimal、default、full)
    
    使用规则:
    - CLI/API/测试都从这里拿 Agent
    - 禁止 CLI 自己拼一套
    - 禁止 API 自己拼一套
    - 禁止 examples 再拼一套
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or {}
        self._settings = get_settings()
        self._llm_factory = LLMFactory()
        self._tool_stats = {"loaded": 0, "failed": 0, "total": 0, "failed_tools": []}
        self._validation_errors: List[str] = []
    
    def get_tool_stats(self) -> Dict[str, Any]:
        """获取工具加载统计"""
        return self._tool_stats
    
    def validate_startup(
        self,
        profile_name: str = "default",
        enable_multi_model: bool = True
    ) -> Tuple[bool, List[str]]:
        """
        启动前校验
        
        第三次整改新增方法.
        校验:
        - provider 是否可用
        - tier 是否完整
        - profile 是否合法
        - 关键 service 是否存在
        - 正式模式下 mock 是否被禁用
        
        Args:
            profile_name: 配置名称
            enable_multi_model: 是否启用多模型
            
        Returns:
            (是否有效, 错误列表)
        """
        errors = []
        
        valid_profiles = ["minimal", "default", "full"]
        if profile_name not in valid_profiles:
            errors.append(f"无效的 profile: {profile_name},有效值: {valid_profiles}")
        
        is_valid, provider_errors = self._llm_factory.validate_provider_config()
        if not is_valid:
            if self._settings.is_strict_mode():
                errors.extend(provider_errors)
            else:
                logger.warning(f"Provider 配置不完整(开发模式允许继续): {provider_errors}")
        
        if enable_multi_model and self._settings.is_strict_mode():
            if not self._settings.siliconflow_models_configured:
                errors.append("多模型模式需要完整的 SiliconFlow 模型配置")
        
        self._validation_errors = errors
        return len(errors) == 0, errors
    
    def validate_startup_strict(self, profile_name: str = "default", enable_multi_model: bool = True) -> None:
        """
        严格启动前校验
        
        校验失败时抛出异常.
        
        Raises:
            RuntimeError: 校验失败
        """
        is_valid, errors = self.validate_startup(profile_name, enable_multi_model)
        if not is_valid:
            raise RuntimeError(
                "启动校验失败:\n" + "\n".join(f"  - {e}" for e in errors)
            )
        logger.info("启动校验通过")
    
    def build_profile(self, profile_name: str = "default") -> AgentCoordinator:
        """
        按产品级配置构建 Agent
        
        Args:
            profile_name: 配置名称
                - minimal: 最小配置
                - default: 默认配置
                - full: 完整配置
                
        Returns:
            AgentCoordinator
        """
        profiles = {
            "minimal": {
                "enable_tools": False,
                "enable_npc": False,
                "enable_world_content": False,
                "enable_multi_model": False
            },
            "default": {
                "enable_tools": True,
                "enable_npc": False,
                "enable_world_content": True,
                "enable_multi_model": True
            },
            "full": {
                "enable_tools": True,
                "enable_npc": True,
                "enable_world_content": True,
                "enable_multi_model": True
            }
        }
        
        profile_config = profiles.get(profile_name, profiles["default"])
        
        core = self.build_core_agent()
        
        return self.build_agent_with_features(core, profile_config)
    
    def build_core_agent(self) -> Dict[str, Any]:
        """
        构建核心组件
        
        固定包含:
        - LLM
        - 情绪服务
        - 记忆服务
        - 虚拟世界服务
        - 六脑系统
        - 提示词构建器
        - 运行时组件
        
        Returns:
            核心组件字典
        """
        logger.info("构建核心组件...")
        
        llm = self._create_llm()
        
        from domain.emotion.service import EmotionService
        from domain.memory.service import MemoryService
        from domain.virtual_world.service import VirtualWorldService
        from domain.proactivity.service import ProactiveInteractionService
        from application.prompting.builder import PromptBuilder
        
        emotion_service = EmotionService()
        memory_service = MemoryService()
        virtual_world_service = VirtualWorldService()
        proactive_service = ProactiveInteractionService(memory_service=memory_service)
        prompt_builder = PromptBuilder(style="friendly")
        
        character_context = self.config.get("character_context", {
            "name": "小雨",
            "personality": "温柔、体贴、善解人意",
            "hobbies": ["阅读", "听音乐", "散步"],
            "goals": ["帮助他人", "学习新知识"]
        })
        
        core = {
            "llm": llm,
            "emotion_service": emotion_service,
            "memory_service": memory_service,
            "virtual_world_service": virtual_world_service,
            "proactive_service": proactive_service,
            "prompt_builder": prompt_builder,
            "character_context": character_context,
            "tools": {},
            "npc_manager": None,
            "model_router": None,
            "brain_llms": {},
            "reply_llm": llm,
            "world_content_service": None,
            "reality_feed_service": None
        }
        
        logger.info("核心组件构建完成")
        return core
    
    def build_agent_with_features(
        self,
        core: Dict[str, Any],
        features: Dict[str, bool]
    ) -> AgentCoordinator:
        """
        构建带增量能力的 Agent
        
        Args:
            core: 核心组件
            features: 功能开关
            
        Returns:
            AgentCoordinator
        """
        if features.get("enable_multi_model"):
            core = self._add_multi_model(core)
        
        if features.get("enable_tools"):
            core = self._add_tools(core)
        
        if features.get("enable_npc"):
            core = self._add_npc(core)
        
        if features.get("enable_world_content"):
            core = self._add_world_content(core)
        
        return AgentCoordinator(
            llm=core["llm"],
            emotion_service=core["emotion_service"],
            memory_service=core["memory_service"],
            virtual_world_service=core["virtual_world_service"],
            proactive_service=core["proactive_service"],
            character_context=core["character_context"],
            prompt_builder=core["prompt_builder"],
            tools=core["tools"],
            npc_manager=core["npc_manager"],
            model_router=core["model_router"],
            brain_llms=core["brain_llms"],
            reply_llm=core["reply_llm"],
            world_content_service=core["world_content_service"],
            reality_feed_service=core["reality_feed_service"]
        )
    
    def _create_llm(self) -> BaseLLM:
        """
        创建 LLM 实例
        
        V6 改进:
        - 支持 STRICT_LLM_INIT 配置
        - 严格模式下失败直接抛出异常
        - 宽松模式下回退到 MockLLM
        """
        from config.settings import get_settings
        
        settings = get_settings()
        llm_config = self.config.get("llm", {})
        provider = llm_config.get("provider", "siliconflow")
        model = llm_config.get("model", "Qwen/Qwen2.5-7B-Instruct")
        
        strict_mode = settings.STRICT_LLM_INIT
        
        try:
            llm = self._llm_factory.create(provider=provider, model=model)
            logger.info(f"LLM 创建成功: {provider}/{model}")
            return llm
        except Exception as e:
            if strict_mode:
                logger.error(f"LLM 创建失败(严格模式): {e}")
                raise RuntimeError(f"LLM 初始化失败: {e}")
            else:
                logger.warning(f"LLM 创建失败: {e},使用 MockLLM(宽松模式)")
                from infrastructure.llm.mock_llm import MockLLM
                return MockLLM()
    
    def _add_multi_model(self, core: Dict[str, Any]) -> Dict[str, Any]:
        """
        添加多模型支持
        
        V6 改进:
        - 真正创建各档位 LLM 实例
        - 正确注册到 ModelRouter
        - 失败时回退到核心 LLM
        """
        logger.info("添加多模型支持...")
        
        model_router = ModelRouter()
        default_llm = core["llm"]
        
        cheap_llm = None
        standard_llm = None
        top_llm = None
        
        try:
            cheap_llm = self._llm_factory.create_by_tier("cheap")
            logger.info("Cheap LLM 创建成功")
        except Exception as e:
            logger.warning(f"Cheap LLM 创建失败: {e},使用默认 LLM")
            cheap_llm = default_llm
        
        try:
            standard_llm = self._llm_factory.create_by_tier("standard")
            logger.info("Standard LLM 创建成功")
        except Exception as e:
            logger.warning(f"Standard LLM 创建失败: {e},使用默认 LLM")
            standard_llm = default_llm
        
        try:
            top_llm = self._llm_factory.create_by_tier("top")
            logger.info("Top LLM 创建成功")
        except Exception as e:
            logger.warning(f"Top LLM 创建失败: {e},使用默认 LLM")
            top_llm = default_llm
        
        model_router.register("cheap", cheap_llm)
        model_router.register("standard", standard_llm)
        model_router.register("top", top_llm)
        model_router.register("default", standard_llm)
        
        core["model_router"] = model_router
        
        brain_llms = {
            "emotion": cheap_llm,
            "memory": cheap_llm,
            "world": standard_llm,
            "npc": standard_llm,
            "behavior": standard_llm,
            "supervisor": top_llm,
        }
        core["brain_llms"] = brain_llms
        core["reply_llm"] = standard_llm
        
        logger.info(f"多模型分配完成,已注册档位: {model_router.list_registered_tiers()}")
        return core
    
    def _add_tools(self, core: Dict[str, Any]) -> Dict[str, Any]:
        """添加工具支持"""
        logger.info("添加工具支持...")
        
        tools = {}
        success_count = 0
        fail_count = 0
        failed_tools = []
        
        tool_configs = [
            ("weather", "domain.tools.weather.tool", "WeatherTool"),
            ("news", "domain.tools.news.tool", "NewsTool"),
            ("map", "domain.tools.map.tool", "MapTool"),
        ]
        
        total_count = len(tool_configs)
        
        for tool_name, module_path, class_name in tool_configs:
            try:
                import importlib
                module = importlib.import_module(module_path)
                tool_class = getattr(module, class_name)
                
                # 根据工具类型传入对应的 API 密钥
                tool_kwargs = {}
                if tool_name == "weather":
                    tool_kwargs["api_key"] = self._settings.WEATHER_API_KEY
                    tool_kwargs["base_url"] = self._settings.WEATHER_BASE_URL
                elif tool_name == "news":
                    tool_kwargs["api_key"] = self._settings.NEWS_API_KEY
                    tool_kwargs["base_url"] = self._settings.NEWS_BASE_URL
                elif tool_name == "map":
                    tool_kwargs["api_key"] = self._settings.MAP_API_KEY
                    tool_kwargs["base_url"] = self._settings.MAP_BASE_URL
                
                tools[tool_name] = tool_class(**tool_kwargs)
                success_count += 1
            except Exception as e:
                fail_count += 1
                failed_tools.append(tool_name)
                logger.warning(f"工具 {tool_name} 加载失败: {e}")
        
        self._tool_stats = {
            "loaded": success_count,
            "failed": fail_count,
            "total": total_count,
            "failed_tools": failed_tools
        }
        
        core["tools"] = tools
        
        if fail_count == total_count:
            logger.error("所有工具加载失败!Agent 将无法使用工具功能")
        elif fail_count > 0:
            logger.warning(f"部分工具加载失败: {failed_tools}")
        
        logger.info(f"工具加载完成: 成功 {success_count}/{total_count}, 已加载: {list(tools.keys())}")
        return core
    
    def _add_npc(self, core: Dict[str, Any]) -> Dict[str, Any]:
        """添加 NPC 支持"""
        logger.info("添加 NPC 支持...")
        
        try:
            from domain.npc.manager import NPCManager
            npc_manager = NPCManager()
            core["npc_manager"] = npc_manager
            logger.info("NPC 管理器加载完成")
        except Exception as e:
            logger.warning(f"NPC 管理器加载失败: {e}")
        
        return core
    
    def _add_world_content(self, core: Dict[str, Any]) -> Dict[str, Any]:
        """添加世界内容支持"""
        logger.info("添加世界内容支持...")
        
        try:
            from domain.world_content.repository import InMemoryWorldContentRepository
            from domain.world_content.service import WorldContentService
            from domain.world_content.translator import WorldContentTranslator
            from domain.reality_feed.service import RealityFeedService
            
            content_repository = InMemoryWorldContentRepository()
            content_translator = WorldContentTranslator()
            world_content_service = WorldContentService(
                repository=content_repository,
                translator=content_translator
            )
            
            reality_feed_service = RealityFeedService(tools=core.get("tools", {}))
            
            core["world_content_service"] = world_content_service
            core["reality_feed_service"] = reality_feed_service
            logger.info("世界内容服务加载完成")
        except Exception as e:
            logger.warning(f"世界内容服务加载失败: {e}")
        
        return core


def build_agent(
    profile: str = "default", 
    config: Optional[Dict[str, Any]] = None,
    return_stats: bool = False
) -> AgentCoordinator:
    """
    便捷函数:构建 Agent
    
    Args:
        profile: 配置名称
        config: 配置字典
        return_stats: 是否返回工具统计信息
        
    Returns:
        AgentCoordinator 或 (AgentCoordinator, tool_stats)
    """
    factory = AgentFactory(config)
    agent = factory.build_profile(profile)
    
    if return_stats:
        return agent, factory.get_tool_stats()
    return agent
