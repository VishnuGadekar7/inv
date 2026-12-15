# AI Inventory Management Agent

Build for a 120-minute evaluation. Phase 7 covers QA and security. Run tests only against isolated temporary databases. Live checks require explicit opt-in and synthetic data.

Run `npm run dev` from frontend on port 5173. The API defaults to http://127.0.0.1:8000. Override with VITE_API_URL in frontend/.env.local if needed. Never put provider credentials in frontend settings.

From backend with the virtual environment active run `python -m uvicorn app.main:app --no-access-log`. Swagger is at /docs. One MCP session per worker is owned by the FastAPI lifespan. Keep conversation and tool execution state local to each request.

Configure LLM_API_KEY, LLM_BASE_URL and LLM_MODEL in the environment or root .env. Use a Chat Completions provider with native tool calling. From backend, call `await app.orchestrator.chat(message, history)` with prior user and assistant messages in chronological order. Never replay an uncertain write. Check the SKU before requesting another change.

## MCP

From `backend/` with the virtual environment active, run `python -m app.mcp_server` for standalone stdio or `python -m app.mcp_client.smoke` to launch a child server, verify tool annotations and read the inventory summary. Reserve server stdout for MCP messages.

## Inventory conventions

- Both backend and MCP processes must import `app.db.session`. It resolves relative SQLite paths against `backend/` regardless of working directory and reads the root .env file.
- From `backend/`, run `python -m app.db.seed` to initialize tables and add missing sample SKUs. Existing SKUs keep their quantities.
- Pass integer paise as `price_paise`. The database stores the same integer in `ProductVariants.price`. Supply an initial quantity for every variant. Defaults are `Standard` for variant name and 10 for reorder level.
- Search uses partial product names and exact SKUs and category names, case insensitive for ASCII. Details and absolute stock updates use SKU.
- Status counts refer to variants. Zero units means out of stock. Positive quantities up to and including the reorder level mean low stock. Higher quantities mean in stock. Available includes both positive groups.

## Requirements

- Support natural-language inventory queries and changes through a real AI chat client.
- Search by product name, SKU, and category.
- Retrieve low-stock and out-of-stock products.
- Retrieve price and quantity.
- Update stock by SKU.
- Create products with variants and initial inventory.
- Use a configurable OpenAI-compatible LLM to interpret requests and invoke actual tools on a custom MCP server.

## Architecture

Frontend → FastAPI → AI Orchestrator → MCP Client → MCP Server → Service → Repository → Database

- `frontend/src` contains React and TypeScript, built with Vite and styled with Tailwind CSS. Keep chat UI in components and HTTP calls in api.
- `backend/app/api` owns FastAPI routes. Use Pydantic in schemas for validated data contracts.
- `orchestrator` manages model calls and tool selection. Keep provider configuration and credentials on the backend.
- `mcp_client` uses the official Python MCP SDK to discover and invoke tools. `mcp_server` exposes explicit inventory operations with FastMCP.
- `services` owns inventory rules. `repositories` owns SQLAlchemy queries. `db` owns SQLite connections, sessions, and models.
- Keep pytest tests under `backend/tests`.

## Development rules

- Keep implementation simple and maintainable.
- Use real implementations, not mocked functionality.
- Never expose credentials. Keep secrets out of client code, logs, and version control.
- Do not allow the LLM to execute arbitrary SQL.
- Avoid unnecessary dependencies and abstractions.
- Use existing modules instead of duplicating logic.
- Keep responses concise and edit files directly.
- Only implement the current requested phase.
- Perform comprehensive testing in the final testing phase.
