import asyncio
import json
from time import perf_counter
from typing import Literal

from jsonschema import Draft202012Validator
from mcp import ClientSession
from pydantic import BaseModel


class Execution(BaseModel):
    name: str
    status: Literal["success", "error", "rejected", "uncertain"]
    result: dict
    duration_ms: int


async def discover(session: ClientSession):
    tools = {}
    cursor = None
    async with asyncio.timeout(10):
        while True:
            page = await session.list_tools(cursor=cursor)
            tools.update({tool.name: tool for tool in page.tools})
            cursor = page.nextCursor
            if not cursor:
                break
    if not tools:
        raise RuntimeError("No MCP tools available")
    return tools


def definitions(tools):
    return [
        {"type": "function", "function": {
            "name": tool.name, "description": tool.description or "",
            "parameters": {**tool.inputSchema, "additionalProperties": False},
        }}
        for tool in tools.values()
    ]


def unique_fields(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Duplicate argument")
    return obj


def validate(name, raw, tools, attempted):
    if name not in tools:
        raise ValueError("Unknown tool")
    tool = tools[name]
    args = json.loads(raw, object_pairs_hook=unique_fields)
    schema = {**tool.inputSchema, "additionalProperties": False}
    error = next(Draft202012Validator(schema).iter_errors(args), None)
    if error:
        raise ValueError(f"Invalid arguments at {error.json_path}: {error.message}")
    if tool.annotations and tool.annotations.readOnlyHint is True:
        return args, False

    if name == "update_stock":
        items = [args]
    elif name == "create_product":
        items = args["variants"]
    else:
        raise ValueError("Unsupported write operation")
    targets = {item["sku"].strip().casefold() for item in items}
    if "" in targets or len(targets) != len(items) or targets & attempted:
        raise ValueError("Missing or repeated SKU. Only one write per SKU per turn is allowed.")
    # Reserve before dispatch, even if a response is lost.
    attempted.update(targets)
    return args, True


async def execute(session, tools, name, raw, attempted):
    start = perf_counter()

    def record(status, result):
        return Execution(name=name, status=status, result=result,
                         duration_ms=round((perf_counter() - start) * 1000))

    try:
        args, writing = validate(name, raw, tools, attempted)
    except (ValueError, TypeError, KeyError) as exc:
        if isinstance(exc, ValueError) and str(exc).startswith("Invalid arguments at "):
            return record("rejected", {"error": str(exc).split(": ", 1)[0]})
        return record("rejected", {"error": "Unknown tool, invalid arguments or repeated write."})

    try:
        async with asyncio.timeout(15):
            response = await session.call_tool(name, args)
        if response.isError:
            detail = " ".join(c.text for c in response.content if c.type == "text")
            public = next((msg for msg in ("Unknown SKU", "Unknown category", "Duplicate SKU")
                           if detail.strip().endswith(msg)), "Inventory tool failed.")
            return record("error", {"error": public})
        if response.structuredContent is None:
            raise ValueError("Missing structured result")
        return record("success", response.structuredContent)
    except Exception:
        if writing:
            return record("uncertain", {"error": "Write outcome unknown. Verify stock before any further change."})
        return record("error", {"error": "MCP read timed out or failed."})
