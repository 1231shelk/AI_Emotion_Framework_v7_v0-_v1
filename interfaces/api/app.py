"""
HTTP API 层

版本：使用 factory 和 Coordinator。

提供 REST API 接口：
- GET /health - 健康检查
- POST /chat - 对话接口
- GET /agent/state - Agent 状态
- GET /agent/pending - 待发送消息

改进：
- 使用 View Model 解耦 API 响应与内部数据结构
"""

from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import logging

from config.settings import get_settings, validate_startup
from application.factories.agent_factory import build_agent
from interfaces.api.view_models import ChatResponseView, AgentStateView

logger = logging.getLogger(__name__)

app = FastAPI(
    title="AI Emotion Framework API",
    description="情感智能 Agent API 服务",
    version="1.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

agent_instance = None


class ChatRequest(BaseModel):
    user_input: str
    session_id: Optional[str] = None
    llm_type: Optional[str] = None
    full_mode: bool = False


class ChatResponse(BaseModel):
    reply: str
    emotional_state: Optional[Dict[str, Any]] = None
    world_state: Optional[Dict[str, Any]] = None
    pending_count: int = 0


class HealthResponse(BaseModel):
    status: str
    llm_types: List[str]
    config_status: Dict[str, Any]


def get_agent():
    global agent_instance
    if agent_instance is None:
        settings = get_settings()
        llm_type = settings.get_available_llm_types()[0] if settings.get_available_llm_types() else None
        try:
            validate_startup(llm_type)
        except RuntimeError as e:
            raise HTTPException(status_code=503, detail=str(e))
        agent_instance = build_agent(config={"llm": {"provider": llm_type}})
    return agent_instance


@app.on_event("startup")
async def startup_event():
    settings = get_settings()
    logger.info(f"API 服务启动，可用 LLM 类型: {settings.get_available_llm_types()}")


@app.on_event("shutdown")
async def shutdown_event():
    global agent_instance
    if agent_instance:
        await agent_instance.stop()


@app.get("/health", response_model=HealthResponse)
async def health_check():
    settings = get_settings()
    return HealthResponse(
        status="healthy",
        llm_types=settings.get_available_llm_types(),
        config_status=settings.get_status()
    )


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest, agent = Depends(get_agent)):
    try:
        response = await agent.handle_user_input(request.user_input)
        pending = agent.get_pending_messages(limit=10)
        
        view = ChatResponseView.from_agent_response(response, pending_count=len(pending))
        
        return ChatResponse(
            reply=view.reply,
            emotional_state=view.emotional_state.to_dict() if view.emotional_state else None,
            world_state=view.world_state.to_dict() if view.world_state else None,
            pending_count=view.pending_count
        )
    except Exception as e:
        logger.error(f"Chat error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/agent/state")
async def get_agent_state(agent = Depends(get_agent)):
    state = agent.get_agent_state()
    view = AgentStateView.from_agent_state(state)
    return view.to_dict()


@app.get("/agent/pending")
async def get_pending_messages(limit: int = 10, agent = Depends(get_agent)):
    messages = agent.get_pending_messages(limit=limit)
    return {"count": len(messages), "messages": messages}


@app.post("/agent/mark-delivered/{message_id}")
async def mark_delivered(message_id: str, agent = Depends(get_agent)):
    success = await agent.mark_message_delivered(message_id)
    if not success:
        raise HTTPException(status_code=404, detail="Message not found")
    return {"success": True, "message_id": message_id}
