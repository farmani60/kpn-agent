"""FastAPI surface. Two endpoints: /health and /ask.

The agent is built once at startup via the FastAPI lifespan handler so we don't
pay re-initialisation cost on every request.
"""
from __future__ import annotations

import uuid
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from src.agent import ask, build_agent
from src.logging_setup import configure_logging, get_logger

configure_logging()
log = get_logger("api")

_agent: Any = 

# Interview angle: "I used FastAPI's lifespan handler so the agent and embeddings 
# model are initialized once at boot, not on every request — keeps latency low."


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _agent
    log.info("api.startup")
    _agent = build_agent()
    log.info("api.ready")
    yield
    log.info("api.shutdown")


app = FastAPI(
    title="KPN GenAI Agent",
    version="0.1.0",
    description="Multi-tool GenAI agent answering questions about KPN.",
    lifespan=lifespan,
)


# AskRequest is the bouncer (rejects bad input), AskResponse is the contract (guarantees what you get back).
class AskRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=2000)
    thread_id: str | None = Field(
        default=None,
        description="Optional conversation id for multi-turn memory.",
    )

class AskResponse(BaseModel):
    answer: str
    tool_calls: list[dict[str, Any]]
    thread_id: str


# this method is used by docker to check if the app is live
@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/ask", response_model=AskResponse)
def ask_endpoint(req: AskRequest) -> AskResponse:
    if _agent is None:
        raise HTTPException(status_code=503, detail="Agent not ready")
    thread_id = req.thread_id or str(uuid.uuid4())
    log.info("ask.received", thread_id=thread_id, q_len=len(req.question))
    try:
        result = ask(_agent, req.question, thread_id=thread_id)
    except Exception as e:  # noqa: BLE001
        log.error("ask.failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e)) from e
    log.info("ask.done", thread_id=thread_id, n_tool_calls=len(result.tool_calls))
    return AskResponse(
        answer=result.answer,
        tool_calls=result.tool_calls,
        thread_id=thread_id,
    )
