import asyncio
from app.mcp_client import connect
from app.orchestrator.tools import discover
from app.services.inventory import get_details


def test_protocol():
    asyncio.run(check())


async def check():
    async with connect() as session:
        tools = await discover(session)
        cases = {
            "search_products":{"category":"Electronics","status":"available"},
            "get_stock_alerts":{"status":"both"},
            "get_product_by_sku":{"sku":"LAP-001"},
            "get_inventory_summary":{},
            "update_stock":{"sku":"LAP-001","quantity":25},
            "create_product":{"product_name":"Mouse","category":"Electronics",
                              "variants":[dict(sku="MOU-101",quantity=50,price_paise=79900)]}
        }
        assert tools.keys()==cases.keys()
        results = {}
        for name,args in cases.items():
            assert tools[name].annotations.readOnlyHint == (name not in {"create_product","update_stock"})
            reply = await session.call_tool(name,args)
            assert not reply.isError and reply.structuredContent
            results[name] = reply.structuredContent
        assert len(results["search_products"]["variants"]) == 4
        prices = await session.call_tool("search_products", {"min_price_paise":100000,"max_price_paise":300000})
        assert prices.structuredContent["variants"] == [get_details("KEY-001")]
        assert len(results["get_stock_alerts"]["variants"]) == 8
        assert results["get_product_by_sku"]["quantity"] == 18
        assert results["get_inventory_summary"]["units"] == 212
        assert results["update_stock"]["previous_quantity"] == 18
        assert results["create_product"]["variants"] == [get_details("MOU-101")]
        for args in [{"sku":"LAP-001","quantity":-1},{"quantity":1},{"sku":"unknown","quantity":2}]:
            assert (await session.call_tool("update_stock",args)).isError
        assert (await session.call_tool("create_product",cases["create_product"])).isError
        assert get_details("LAP-001")["quantity"] == 25
