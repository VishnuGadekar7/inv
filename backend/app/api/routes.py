import asyncio

from fastapi import APIRouter, HTTPException, Request
from fastapi.routing import APIRoute

from .. import orchestrator
from ..schemas.api import Category, ChatRequest, ChatResponse, Error, Summary, Variant
from ..schemas.inventory import Name, Status
from ..services import inventory


class TimedRoute(APIRoute):
    def get_route_handler(self):
        handler = super().get_route_handler()
        seconds = 120 if self.name == "chat" else 10

        async def timed(request):
            async with asyncio.timeout(seconds):
                return await handler(request)

        return timed


router = APIRouter(prefix="/api", route_class=TimedRoute, responses={
    code: {"model": Error} for code in (422, 500, 503, 504)
})


@router.get("/health")
async def health(request: Request) -> dict[str, str]:
    """Check SQLite and the running MCP server without consuming LLM tokens."""
    try:
        await asyncio.gather(asyncio.to_thread(inventory.categories),
                             request.app.state.mcp.send_ping())
    except Exception:
        raise HTTPException(503) from None
    return {"status": "ok"}


@router.get("/inventory")
async def list_inventory(name: Name | None = None, sku: Name | None = None,
                         category: Name | None = None, status: Status | None = None) -> list[Variant]:
    """Filter variants by partial product name, exact SKU, category or stock status."""
    return await asyncio.to_thread(inventory.search, name=name, sku=sku,
                                   category=category, status=status)


@router.get("/inventory/summary")
async def inventory_summary() -> Summary:
    """Counts by stock status and total value in integer paise."""
    return await asyncio.to_thread(inventory.summary)


@router.get("/categories")
async def categories() -> list[Category]:
    return await asyncio.to_thread(inventory.categories)


@router.get("/products/{sku}", responses={404: {"model": Error}})
async def product(sku: Name) -> Variant:
    try:
        return await asyncio.to_thread(inventory.get_details, sku)
    except LookupError:
        raise HTTPException(404) from None


@router.post("/chat")
async def chat(payload: ChatRequest, request: Request) -> ChatResponse:
    """Send a message with chronological history. Check status before repeating any write."""
    result = await orchestrator.chat(payload.message, payload.history,
                                     mcp_session=request.app.state.mcp)
    return ChatResponse(**result.model_dump())
