"""
后台运行时

V5 核心组件：只负责后台任务。
从 coordinator 中分离出来，职责单一。

管理：
- 世界状态推进
- 主动消息检查
"""

from typing import Optional, Callable, Any
import logging
import asyncio
from datetime import datetime

logger = logging.getLogger(__name__)


class BackgroundRuntime:
    """
    后台运行时
    
    只负责后台任务的调度和执行：
    1. 世界状态定时推进
    2. 主动消息定时检查
    
    不负责：
    - 用户交互
    - 事件订阅
    - 对话编排
    """
    
    def __init__(
        self,
        world_service=None,
        proactive_service=None,
        world_tick_interval: float = 60.0,
        proactive_check_interval: float = 30.0
    ):
        self.world_service = world_service
        self.proactive_service = proactive_service
        self.world_tick_interval = world_tick_interval
        self.proactive_check_interval = proactive_check_interval
        
        self._world_task: Optional[asyncio.Task] = None
        self._proactive_task: Optional[asyncio.Task] = None
        self._is_running = False
        self._world_lock = asyncio.Lock()
        
        self._on_proactive_message: Optional[Callable] = None
    
    def set_proactive_callback(self, callback: Callable) -> None:
        """设置主动消息回调"""
        self._on_proactive_message = callback
    
    async def start(self) -> None:
        """启动后台任务"""
        if self._is_running:
            return
        
        self._is_running = True
        logger.info("BackgroundRuntime 启动")
        
        if self.world_service:
            self._world_task = asyncio.create_task(self._world_ticker())
        
        if self.proactive_service:
            self._proactive_task = asyncio.create_task(self._proactive_checker())
    
    async def stop(self) -> None:
        """停止后台任务"""
        if not self._is_running:
            return
        
        self._is_running = False
        logger.info("BackgroundRuntime 停止")
        
        for task in [self._world_task, self._proactive_task]:
            if task and not task.done():
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass
        
        self._world_task = None
        self._proactive_task = None
    
    async def _world_ticker(self) -> None:
        """世界状态定时推进"""
        while self._is_running:
            try:
                await asyncio.sleep(self.world_tick_interval)
                
                if self.world_service:
                    async with self._world_lock:
                        self.world_service.update_world_state(1.0)
                        logger.debug("世界状态已推进")
                        
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"世界推进失败: {e}")
    
    async def _proactive_checker(self) -> None:
        """主动消息定时检查"""
        while self._is_running:
            try:
                await asyncio.sleep(self.proactive_check_interval)
                
                if self.proactive_service:
                    message = await self.proactive_service.check_and_generate()
                    if message and self._on_proactive_message:
                        await self._on_proactive_message(message)
                        logger.info(f"主动消息触发: {message.message_type}")
                        
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"主动消息检查失败: {e}")
    
    def get_status(self) -> dict:
        """获取运行状态"""
        return {
            "is_running": self._is_running,
            "world_task_active": self._world_task is not None and not self._world_task.done(),
            "proactive_task_active": self._proactive_task is not None and not self._proactive_task.done(),
            "world_tick_interval": self.world_tick_interval,
            "proactive_check_interval": self.proactive_check_interval
        }
