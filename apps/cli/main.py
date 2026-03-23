"""
CLI 主入口

正式 CLI 入口,替代 examples/ 目录下的示例文件.
支持 profile 配置和命令行参数.

V7 改进:
- 集成 observability 展示层
- 命令触发式调试(/debug last)
- 不打断正常对话流程
"""

import asyncio
import argparse
import logging
import os
import sys
from typing import Optional

if __package__ is None or __package__ == "":
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from application.factories.agent_factory import build_agent, AgentFactory
from application.orchestration.coordinator import AgentCoordinator
from application.messaging.response_models import AgentResponse
from application.observability import TraceBuilder, CLIExporter

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class CLIInterface:
    """
    CLI 交互界面
    
    功能:
    1. 用户输入处理
    2. 状态显示
    3. 调试命令
    4. 主动消息刷新
    
    V7 改进:
    5. 命令触发式展示层(/debug last)
    6. 保存上一轮上下文用于随时查看
    """
    
    def __init__(self, agent: AgentCoordinator, debug: bool = False, tool_stats: Optional[dict] = None, verbose: bool = False):
        self.agent = agent
        self.debug = debug
        self.verbose = verbose
        self.running = False
        self.tool_stats = tool_stats or {"loaded": 0, "failed": 0, "total": 0}
        self.trace_builder = TraceBuilder()
        self.cli_exporter = CLIExporter(use_color=True, verbose=verbose)
        self._last_response: Optional[AgentResponse] = None
    
    async def start(self) -> None:
        """启动 CLI"""
        await self.agent.start()
        self.running = True
        
        print("\n" + "=" * 50)
        print("AI Emotion Framework V6")
        print("=" * 50)
        print("输入消息与 Agent 对话")
        print("输入 /help 查看帮助")
        print("输入 /quit 或 /exit 退出")
        print("=" * 50)
        
        print(f"\n工具加载: {self.tool_stats['loaded']}/{self.tool_stats['total']} 成功")
        if self.tool_stats['failed'] > 0:
            print(f"警告: {self.tool_stats['failed']} 个工具加载失败")
        print()
        
        await self._main_loop()
    
    async def stop(self) -> None:
        """停止 CLI"""
        self.running = False
        await self.agent.stop()
        print("\n再见!")
    
    async def _main_loop(self) -> None:
        """主循环"""
        while self.running:
            try:
                user_input = await self._get_input()
                
                if not user_input.strip():
                    continue
                
                if user_input.startswith("/"):
                    await self._handle_command(user_input)
                    continue
                
                await self._handle_message(user_input)
                
            except KeyboardInterrupt:
                await self.stop()
                break
            except EOFError:
                await self.stop()
                break
    
    async def _get_input(self) -> str:
        """获取用户输入"""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, lambda: input("你: "))
    
    async def _handle_message(self, user_input: str) -> None:
        """
        处理用户消息
        
        V7: 保存响应但不自动打印调试信息
        """
        try:
            response: AgentResponse = await self.agent.handle_user_input(user_input)
            
            self._last_response = response
            
            print(f"\n小雨: {response.text}\n")
            
        except Exception as e:
            logger.error(f"处理消息失败: {e}")
            print(f"\n[错误] 处理消息失败: {e}\n")
    
    async def _handle_command(self, command: str) -> None:
        """
        处理命令
        
        V7: 支持 /debug last 命令触发式展示
        """
        cmd = command.lower().strip()
        cmd_parts = cmd.split()
        main_cmd = cmd_parts[0] if cmd_parts else ""
        
        if main_cmd in ["/quit", "/exit", "/q"]:
            await self.stop()
        
        elif main_cmd == "/help":
            self._print_help()
        
        elif main_cmd == "/status":
            self._print_status()
        
        elif main_cmd == "/state":
            self._print_agent_state()
        
        elif main_cmd == "/flush":
            await self._flush_pending()
        
        elif main_cmd == "/debug":
            sub_cmd = cmd_parts[1] if len(cmd_parts) > 1 else "toggle"
            
            if sub_cmd == "last":
                self._print_last_trace()
            elif sub_cmd == "summary":
                self._print_last_summary()
            elif sub_cmd == "verbose":
                self.verbose = not self.verbose
                self.cli_exporter = CLIExporter(use_color=True, verbose=self.verbose)
                print(f"详细模式: {'开启' if self.verbose else '关闭'}\n")
            else:
                self.debug = not self.debug
                print(f"调试模式: {'开启' if self.debug else '关闭'}\n")
        
        elif main_cmd == "/tools":
            self._print_tools()
        
        else:
            print(f"未知命令: {command}")
            print("输入 /help 查看帮助\n")
    
    def _print_help(self) -> None:
        """打印帮助"""
        print("\n可用命令:")
        print("  /help           - 显示帮助")
        print("  /status         - 显示系统状态")
        print("  /state          - 显示 Agent 状态")
        print("  /tools          - 显示可用工具")
        print("  /flush          - 刷新待发送消息")
        print("  /debug          - 切换调试模式")
        print("  /debug last     - 显示上一轮完整 trace")
        print("  /debug summary  - 显示上一轮简要总览")
        print("  /debug verbose  - 切换详细输出模式")
        print("  /quit           - 退出程序")
        print()
    
    def _print_status(self) -> None:
        """打印系统状态"""
        state = self.agent.get_agent_state()
        print("\n系统状态:")
        print(f"  运行中: {state['is_running']}")
        print(f"  会话ID: {state['conversation_id']}")
        print(f"  工具: {state['tools_available']}")
        print(f"  NPC管理: {'启用' if state['npc_manager_enabled'] else '禁用'}")
        print(f"  世界内容: {'启用' if state['world_content_enabled'] else '禁用'}")
        print()
    
    def _print_agent_state(self) -> None:
        """打印 Agent 状态"""
        state = self.agent.get_agent_state()
        print("\nAgent 状态:")
        for key, value in state.items():
            print(f"  {key}: {value}")
        print()
    
    def _print_tools(self) -> None:
        """打印可用工具"""
        tools = self.agent.tools
        print("\n可用工具:")
        if not tools:
            print("  (无)")
        else:
            for name, tool in tools.items():
                tool_type = getattr(tool, "tool_type", "unknown")
                description = getattr(tool, "description", "无描述")[:50]
                print(f"  - {name}: [{tool_type}] {description}")
        print(f"\n统计: {self.tool_stats['loaded']}/{self.tool_stats['total']} 成功")
        print()
    
    def _print_last_trace(self) -> None:
        """
        显示上一轮完整 trace
        
        V7: 命令触发式展示
        """
        if not self._last_response:
            print("\n没有上一轮对话记录\n")
            return
        
        turn_context = getattr(self._last_response, "_turn_context", None)
        
        if turn_context:
            view = self.trace_builder.build(turn_context)
            output = self.cli_exporter.export(view)
            print(output)
        else:
            print("\n上一轮对话缺少上下文信息\n")
    
    def _print_last_summary(self) -> None:
        """
        显示上一轮简要总览
        
        V7: 命令触发式展示(简洁版)
        """
        if not self._last_response:
            print("\n没有上一轮对话记录\n")
            return
        
        turn_context = getattr(self._last_response, "_turn_context", None)
        
        if turn_context:
            view = self.trace_builder.build(turn_context)
            output = self.cli_exporter.export_summary(view)
            print("\n" + output + "\n")
        else:
            print("\n上一轮对话缺少上下文信息\n")
    
    async def _flush_pending(self) -> None:
        """刷新待发送消息"""
        messages = self.agent.get_pending_messages()
        if messages:
            print(f"\n待发送消息 ({len(messages)} 条):")
            for msg in messages:
                print(f"  [{msg['message_type']}] {msg['content'][:50]}...")
                await self.agent.mark_message_delivered(msg["id"])
            print()
        else:
            print("\n没有待发送消息\n")


async def main_async(
    profile: str = "default",
    debug: bool = False,
    verbose: bool = False,
    config: Optional[dict] = None
) -> None:
    """异步主函数"""
    logger.info(f"启动 Agent,配置: {profile}")
    
    agent, tool_stats = build_agent(profile=profile, config=config, return_stats=True)
    
    cli = CLIInterface(agent, debug=debug, verbose=verbose, tool_stats=tool_stats)
    await cli.start()


def main() -> None:
    """主入口"""
    parser = argparse.ArgumentParser(description="AI Emotion Framework V7 CLI")
    parser.add_argument(
        "--profile",
        choices=["minimal", "default", "full"],
        default="default",
        help="配置名称"
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="启用调试模式"
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="详细输出模式"
    )
    
    args = parser.parse_args()
    
    asyncio.run(main_async(
        profile=args.profile,
        debug=args.debug,
        verbose=args.verbose
    ))


if __name__ == "__main__":
    main()
