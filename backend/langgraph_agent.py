import json
import os
import re
from typing import Callable, cast

from langgraph.graph import END, StateGraph

from config import get_groq_client
from schemas import InteractionState
from tools.edit_interaction import edit_interaction_tool
from tools.followup_tool import followup_tool
from tools.log_interaction import log_interaction_tool
from tools.sentiment_tool import sentiment_tool
from tools.summarize_interaction import summarize_tool
from utils import _json_from_llm


client = get_groq_client()


def detect_intent(state: InteractionState) -> InteractionState:
    """
    LLM-based router that decides which tool should run.
    """
    message = state.last_user_message or ""
    prompt = f"""
You are an intent classifier for an AI-First CRM.
Decide which high-level intent the user has.

Valid intents (lowercase):
- "log"        : log a new interaction from free text
- "edit"       : make corrections/updates to existing fields
- "summarize"  : summarize the current interaction
- "followup"   : suggest follow-up actions
- "sentiment"  : (re)analyze sentiment only

Return ONLY a JSON object like:
{{"intent": "log"}}

User message:
{message}
""".strip()

    res = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.0,
    )
    data = _json_from_llm(res.choices[0].message.content)
    intent = (data.get("intent") or "").strip().lower()
    if intent not in {"log", "edit", "summarize", "followup", "sentiment"}:
        intent = "log"

    state.intent = intent
    return state


def _intent_selector(state: InteractionState) -> str:
    return (state.intent or "log").lower()


workflow = StateGraph(InteractionState)

workflow.add_node("router", detect_intent)
workflow.add_node("log", log_interaction_tool)
workflow.add_node("edit", edit_interaction_tool)
workflow.add_node("summarize", summarize_tool)
workflow.add_node("followup", followup_tool)
workflow.add_node("sentiment", sentiment_tool)

workflow.set_entry_point("router")

workflow.add_conditional_edges(
    "router",
    cast(Callable[[InteractionState], str], _intent_selector),
    {
        "log": "log",
        "edit": "edit",
        "summarize": "summarize",
        "followup": "followup",
        "sentiment": "sentiment",
    },
)

for node in ["log", "edit", "summarize", "followup", "sentiment"]:
    workflow.add_edge(node, END)

agent = workflow.compile()
