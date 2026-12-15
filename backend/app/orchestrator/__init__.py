import asyncio
from contextlib import nullcontext
from time import perf_counter
from mcp import ClientSession
from typing import Literal

from openai import APIError, APITimeoutError, AuthenticationError
from pydantic import BaseModel, TypeAdapter, ValidationError

from ..mcp_client import connect
from .provider import SYSTEM, Message, Settings, complete
from .tools import Execution, definitions, discover, execute

MAX_ROUNDS = 5
MAX_CALLS = 12


class ChatResult(BaseModel):
    response: str
    status: Literal["success", "partial", "error", "uncertain"]
    tool_results: list[Execution]
    duration_ms: int


async def chat(message: str, history: list[Message | dict] | None = None, *,
               mcp_session: ClientSession | None = None) -> ChatResult:
    start = perf_counter()
    records = []

    def finish(text, status="error"):
        if any(r.status == "uncertain" for r in records):
            status = "uncertain"
        elif status == "error" and any(r.status == "success" for r in records):
            status = "partial"
        return ChatResult(response=text, status=status, tool_results=records,
                          duration_ms=round((perf_counter() - start) * 1000))

    try:
        prior = TypeAdapter(list[Message]).validate_python(history or [])
        current = Message(role="user", content=message.strip())
        settings = Settings()
        client = settings.client()
    except (ValidationError, AttributeError):
        return finish("Invalid message, conversation history or configuration.")
    except ValueError as exc:
        return finish(str(exc) if str(exc).startswith("Missing LLM") else "Invalid LLM settings.")

    messages = [{"role": "system", "content": SYSTEM}]
    messages.extend(m.model_dump() for m in [*prior, current])
    attempted = set()
    try:
        connection = connect() if mcp_session is None else nullcontext(mcp_session)
        async with client, connection as session:
            tools = await discover(session)
            functions = definitions(tools)
            for turn in range(MAX_ROUNDS + 1):
                # The last completion can summarize results but cannot dispatch tools.
                try:
                    async with asyncio.timeout(35):
                        answer = await complete(client, settings.llm_model.strip(), messages,
                                                functions if turn < MAX_ROUNDS else [])
                except AuthenticationError:
                    return finish("LLM authentication failed. Check LLM_API_KEY.")
                except (TimeoutError, APITimeoutError):
                    return finish("LLM timed out. Review recorded results before retrying.")
                except (APIError, ValueError, IndexError):
                    return finish("Invalid provider response or request failure. Check model and tool support.")

                calls = answer.tool_calls or []
                if not calls:
                    if not answer.content or not answer.content.strip():
                        return finish("The provider returned an empty response.")
                    status = "success"
                    if any(r.status != "success" for r in records):
                        status = "partial" if any(r.status == "success" for r in records) else "error"
                    return finish(answer.content.strip(), status)

                if len(records) + len(calls) > MAX_CALLS:
                    return finish("Tool call limit reached. Review recorded results.")
                if turn == MAX_ROUNDS:
                    return finish("Tool round limit reached. Review recorded results.")
                if (any(c.type != "function" or not c.id for c in calls)
                        or len({c.id for c in calls}) != len(calls)):
                    return finish("Invalid tool calls from provider.")
                messages.append({
                    "role": "assistant", "content": answer.content,
                    "tool_calls": [{"id": c.id, "type": "function",
                                    "function": {"name": c.function.name,
                                                 "arguments": c.function.arguments}}
                                   for c in calls],
                })
                for call in calls:
                    record = await execute(session, tools, call.function.name,
                                           call.function.arguments, attempted)
                    records.append(record)
                    if record.status == "uncertain":
                        return finish(record.result["error"])
                    messages.append({"role": "tool", "tool_call_id": call.id,
                                     "content": record.model_dump_json()})
    except Exception:
        # SDK task groups can wrap transport errors. Never expose underlying credentials.
        return finish("Inventory session failed. Check recorded results before retrying.")
