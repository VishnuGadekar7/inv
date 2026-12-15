import asyncio

import httpx
from app.main import app
from app.services import inventory


def test_api(monkeypatch):
    asyncio.run(requests(monkeypatch))


async def requests(monkeypatch):
    async with app.router.lifespan_context(app), httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),base_url="http://localhost") as client:
        async def get(path):
            r = await client.get("/api/"+path)
            assert r.status_code==200 and r.headers["x-request-id"]
            return r.json()
        assert (await get("health"))["status"]=="ok"
        assert len(await get("inventory"))==15
        assert len(await get("categories"))==3
        assert (await get("inventory/summary"))["units"]==212
        assert len(await get("inventory?category=Electronics&status=available"))==4
        assert (await get("products/LAP-001"))["quantity"]==18
        invalid = [{},{"message":" "},{"message":"a"*8001},{"message":"q","extra":1}]
        for role,content in [("system","bad"),("assistant","  "),("user","x"*16001)]:
            invalid.append(dict(message="q",history=[dict(role=role,content=content)]))
        for data in invalid:
            response=await client.post("/api/chat",json=data)
            assert response.status_code==422 and response.json()["error"]=="invalid_request"
        assert (await client.get("/api/products/unlisted")).status_code==404
        assert (await client.get("/api/inventory?status=invalid")).status_code==422
        for origin,status in [("http://localhost:5173",200),("https://example.org",400)]:
            r=await client.options("/api/chat",headers={"Origin":origin,"Access-Control-Request-Method":"POST"})
            assert r.status_code==status

        # Exercise request-local state while the SDK session is shared.
        from test_ai import answer
        async def model(client, model, messages, definitions):
            sku = messages[1]["content"]
            await asyncio.sleep(0)
            if messages[-1]["role"] == "tool":
                return answer(content=sku)
            return answer(("get_product_by_sku", {"sku": sku}))

        monkeypatch.setattr("app.orchestrator.complete", model)
        skus = ["KEY-001", "LAP-001"]
        replies = await asyncio.gather(*[
            client.post("/api/chat",json={"message":"How many?", "history":[{"role":"user","content":sku}]})
            for sku in skus])
        for sku,reply in zip(skus,replies):
            data = reply.json()
            assert data["status"] == "success" and data["response"] == sku
            assert data["tool_names"] == ["get_product_by_sku"]
            assert data["tool_results"][0]["result"]["sku"] == sku

        def fail():
            raise RuntimeError("sensitive details")
        monkeypatch.setattr(inventory,"summary",fail)
        r=await client.get("/api/inventory/summary")
        assert r.status_code==500 and "sensitive" not in r.text
