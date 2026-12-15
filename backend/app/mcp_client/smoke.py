import asyncio

from . import connect


async def smoke():
    async with connect() as session:
        tools = (await session.list_tools()).tools
        hints = {tool.name: tool.annotations.readOnlyHint for tool in tools}
        print(hints)
        expected = {"search_products": True, "get_stock_alerts": True,
                    "get_product_by_sku": True, "get_inventory_summary": True,
                    "update_stock": False, "create_product": False}
        if hints != expected:
            raise RuntimeError("Unexpected inventory tool list or annotations")
        result = await session.call_tool("get_inventory_summary", {})
        if result.isError or not result.structuredContent:
            raise RuntimeError(result.content)
        print(result.structuredContent)


if __name__ == "__main__":
    asyncio.run(smoke())
