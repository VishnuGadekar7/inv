import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
from openai import APIConnectionError

from app import orchestrator as ai
from app.mcp_client import connect
from app.services import inventory


def answer(*calls, content=None):
    entries = []
    for i,(name,args) in enumerate(calls):
        function = SimpleNamespace(name=name,arguments=args if isinstance(args,str) else json.dumps(args))
        entries.append(SimpleNamespace(type="function",id=str(i),function=function))
    return SimpleNamespace(content=content,tool_calls=entries)


def test_controlled_llm(monkeypatch):
    asyncio.run(scenarios(monkeypatch))


async def scenarios(monkeypatch):
    async with connect() as session:
        async def run(prompt, *outputs):
            provider = AsyncMock(side_effect=outputs)
            monkeypatch.setattr(ai,"complete",provider)
            result = await ai.chat(prompt,mcp_session=session)
            assert provider.await_count == len(outputs)
            return result

        read = ("get_product_by_sku",dict(sku="LAP-001"))
        final = answer(content="Done")
        result = await run("Stock for LAP-001?",answer(read),final)
        assert result.tool_results[0].result["quantity"] == 18
        assert json.loads(ai.complete.await_args.args[2][-1]["content"])["result"]["sku"]=="LAP-001"
        bad = await run("Invalid",answer(
            ("update_stock",dict(sku="LAP-001",quantity=-1)),
            ("update_stock",'{"sku":"LAP-001","quantity":2,"quantity":4}'),
            ("unsupported",{}), ("search_products",{"extra":True})),final)
        assert len(bad.tool_results)==4 and all(r.status=="rejected" for r in bad.tool_results)
        assert inventory.get_details("LAP-001")["quantity"] == 18
        failure = APIConnectionError(request=httpx.Request("POST","http://localhost"))
        result = await run("Unavailable",failure)
        assert result.status=="error" and not result.tool_results
        multi = await run("Inspect and summarize",answer(read,("get_inventory_summary",{})),final)
        assert multi.status=="success" and multi.tool_results[1].result["units"]==212
        limited = await run("Loop", *[answer(read) for _ in range(6)])
        assert len(limited.tool_results)==5 and "limit" in limited.response
        large = await run("Many",answer(*([read]*13)))
        assert not large.tool_results and "limit" in large.response
        first = ("update_stock",dict(sku="LAP-001",quantity=25))
        second = ("update_stock",dict(sku=" lap-001 ",quantity=99))
        repeated = await run("Set LAP-001 to 25",answer(first),answer(second),final)
        assert [t.status for t in repeated.tool_results]==["success","rejected"]
        assert inventory.get_details("LAP-001")["quantity"]==25
        # Only this transport failure test replaces the SDK call.
        lost = AsyncMock(side_effect=TimeoutError)
        monkeypatch.setattr(session,"call_tool",lost)
        result = await run("Set LAP-001 to 25",answer(first))
        assert result.status=="uncertain" and lost.await_count==1
