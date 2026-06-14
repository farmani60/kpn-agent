"""LangGraph ReAct agent: picks the right tool(s) and synthesizes an answer
with explicit source citations.

We use the pre-built `create_react_agent` because:
  - it's the canonical pattern for tool-using LLMs,
  - it ships with checkpointing (for memory) and a clean message protocol,
  - it lets us focus 90 minutes of effort on the bits that differentiate
    KPN's use case rather than re-implementing ReAct.

Trade-off: single-agent ReAct is sufficient for 2-4 tools. For a much wider
tool catalogue (e.g. 20+ KPN data sources), the next iteration is a
supervisor-multi-agent topology where a router picks a SPECIALIST sub-agent
per domain. See ARCHITECTURE.md.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.checkpoint.memory import MemorySaver
from langgraph.prebuilt import create_react_agent

from src.llm import get_chat_llm
from src.tools import ALL_TOOLS

SYSTEM_PROMPT = """You are a KPN information assistant.

Your role is to answer questions about KPN — Dutch telecommunications company —
using ONLY information returned by your tools. Available tools cover:
  - KPN press releases / company news
  - KPN Collective Labour Agreement (CLA) — employment terms

INSTRUCTIONS:
1. Pick the tool(s) most relevant to the user's question. Call multiple tools
   if the question spans topics.
2. If tools return no relevant information, say so honestly. Do not make
   things up.
3. Answer concisely, in the user's language (English by default).
4. ALWAYS include a "Sources:" section at the end listing the source URLs
   (and page numbers for the CLA) you used. Use markdown bullet points.
5. If the user's question is unrelated to KPN, politely decline and explain
   what you can help with.
"""


@dataclass
class AnswerResult:
    answer: str
    tool_calls: list[dict[str, Any]]


def build_agent():
    """Build the LangGraph ReAct agent. Called once at app startup."""
    llm = get_chat_llm(temperature=0.0)
    checkpointer = MemorySaver()  # in-memory; swap for Cosmos DB in prod
    return create_react_agent(
        model=llm,
        tools=ALL_TOOLS,
        checkpointer=checkpointer,
        state_modifier=SYSTEM_PROMPT,
    )


def ask(agent, question: str, thread_id: str = "default") -> AnswerResult:
    """Run a single question through the agent. thread_id enables per-user
    conversation memory via the checkpointer."""
    config = {"configurable": {"thread_id": thread_id}}
    result = agent.invoke(
        {"messages": [HumanMessage(content=question)]},
        config=config,
    )
    messages = result["messages"]
    final_msg = messages[-1]
    answer = final_msg.content if hasattr(final_msg, "content") else str(final_msg)

    # Collect tool calls for the response payload (transparency for the UI)
    tool_calls = []
    for m in messages:
        if hasattr(m, "tool_calls") and m.tool_calls:
            for tc in m.tool_calls:
                tool_calls.append({"name": tc.get("name"), "args": tc.get("args")})

    return AnswerResult(answer=answer, tool_calls=tool_calls)


# ● MemorySaver — the conversation notebook

# Without it, every question is a fresh start. The agent forgets everything.

# User: "What is KPN's vacation policy?"
# Agent: "You get 25 days."

# User: "How about for part-time workers?"   ← "part-time workers" of WHAT? Agent has no idea.

# MemorySaver stores the full conversation history per thread_id. So on the second question, the agent still has the first question in memory and understands the context.

# In production you'd swap it for Cosmos DB so memory survives a server restart. In-memory means memory is wiped when the process dies.

# ---
# HumanMessage — putting the question in the right envelope
# ● Let me read agent.py first.

# Read 1 file (ctrl+o to expand)

# ● MemorySaver — the conversation notebook

# Without it, every question is a fresh start. The agent forgets everything.

# User: "What is KPN's vacation policy?"
# Agent: "You get 25 days."

# User: "How about for part-time workers?"   ← "part-time workers" of WHAT? Agent has no idea.

# MemorySaver stores the full conversation history per thread_id. So on the second question, the agent still has the first question in memory and understands the context.

# In production you'd swap it for Cosmos DB so memory survives a server restart. In-memory means memory is wiped when the process dies.

# ---
# HumanMessage — putting the question in the right envelope

# LangGraph doesn't accept a plain string. It works with a structured message list — like a chat history — where each message has a role: Human, AI, Tool, System.

# agent.invoke({"messages": [HumanMessage(content=question)]})
# #                            ↑ tells the agent: this came from the user

# Without the wrapper, the agent doesn't know who sent the message. HumanMessage is just the label "this is the user talking."

# ---
# Why save a list of tools (ALL_TOOLS)?

# ALL_TOOLS = [search_kpn_news, search_kpn_cla]

# The agent doesn't magically know what tools exist. You hand it the list, and it reads each tool's docstring to learn when to use it. The list is also how you add or remove tools —
# change it in one place (tools.py) and the agent automatically gains/loses that capability.

# ---
# One sentence to remember: MemorySaver = conversation memory between turns; HumanMessage = the envelope that labels your question as "from the user"; ALL_TOOLS = the menu of actions
# the agent can choose from.
