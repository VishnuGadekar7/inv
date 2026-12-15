# Stockroom · AI inventory management

Stockroom helps an inventory team find products, review shortages and record stock changes without switching between spreadsheets and a database console. The dashboard provides an overview. The assistant takes natural-language requests and shows the records and MCP calls behind its answers.

- Search by name, SKU, category or stock status. Chat also supports inclusive price ranges.
- Monitor product and unit totals, inventory value and stock alerts.
- Set an absolute quantity by SKU or create a product with multiple variants in one transaction.
- Inspect tool names, outcomes and timings. Successful writes refresh the dashboard and inventory list.

## Architecture

```mermaid
flowchart LR
    UI[React · TypeScript · Tailwind · Vite] -->|HTTP| API[FastAPI · Pydantic]
    API -->|Chat| AI[Python orchestrator]
    AI <-->|Native tool calling| LLM[Groq or compatible provider]
    AI --> Client[MCP SDK client]
    Client <-->|stdio| Server[FastMCP server]
    Server --> Service[Inventory service]
    API -->|Dashboard reads| Service
    Service --> Repo[SQLAlchemy repository]
    Repo --> DB[(SQLite)]
```

FastAPI starts a server subprocess through the official Python MCP SDK for each worker. For each chat request, the orchestrator discovers tools with `list_tools`, converts their schemas to OpenAI function definitions and sends them with the conversation to the configured model. It validates the model's selection and arguments, invokes `call_tool` and returns the actual results to the model. The UI receives the answer, structured results and execution metadata. Conversation state stays local to each request.

| MCP tool | Responsibility |
| --- | --- |
| `search_products` | Combine product, SKU, category, stock and price filters |
| `get_stock_alerts` | Return low stock, out of stock or both |
| `get_product_by_sku` | Read a variant's price, quantity and details |
| `get_inventory_summary` | Aggregate counts, units and inventory value |
| `update_stock` | Write an absolute count and return previous and updated quantities |
| `create_product` | Write a product and all variants in an existing category |

## Data model

```mermaid
erDiagram
    Categories ||--o{ Products : contains
    Products ||--|{ ProductVariants : has
    ProductVariants ||--|| Inventory : tracks
    Categories {
        int category_id PK
        string category_name UK
    }
    Products {
        int product_id PK
        int category_id FK
        string product_name
        string description
    }
    ProductVariants {
        int variant_id PK
        int product_id FK
        string sku UK
        string variant_name
        int price
    }
    Inventory {
        int inventory_id PK
        int variant_id FK,UK
        int quantity
        int reorder_level
    }
```

Prices are integer paise (100 per rupee). Variant names default to `Standard` and reorder levels to 10. Zero units means out of stock. Positive quantities up to and including the reorder level are low stock. Higher counts are in stock. Available includes both positive groups.

## Windows quick start

Use PowerShell with Git, Python 3.11+ and Node.js 22.12+ with npm. The evaluation used Python 3.14 and Node 24.

```powershell
git clone https://github.com/saharsh005/Inventory-Management.git
Set-Location Inventory-Management
Copy-Item .env.example .env
notepad .env
```

On a fresh checkout, configure these root `.env` values. Existing shell variables take precedence.

| Variable | Purpose |
| --- | --- |
| `LLM_API_KEY` | Private backend key for chat. Obtain a [Groq key](https://console.groq.com/keys) or use your provider's key. |
| `LLM_BASE_URL` | OpenAI-compatible endpoint, e.g. `https://api.groq.com/openai/v1` |
| `LLM_MODEL` | Model with native tool calling, tested with `openai/gpt-oss-120b` |
| `DATABASE_URL` | `sqlite:///inventory.db` resolves to `backend/inventory.db` for both processes |

Start the backend from the repository root. The seed command creates tables and adds missing sample SKUs without resetting existing counts.

```powershell
Set-Location backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[test,browser]"
.\.venv\Scripts\python.exe -m app.db.seed
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

In a second terminal from the repository root, start the frontend.

```powershell
Set-Location frontend
npm.cmd ci
npm.cmd run dev -- --host 127.0.0.1 --strictPort
```

Open [Stockroom](http://127.0.0.1:5173/), [Swagger](http://127.0.0.1:8000/docs) or [health](http://127.0.0.1:8000/api/health). The optional `frontend/.env.local` setting `VITE_API_URL` overrides the backend origin. Keep secrets out of all frontend settings. For standalone protocol diagnostics run `.\.venv\Scripts\python.exe -m app.mcp_client.smoke` from `backend`.

## Demo

Start with a freshly seeded database. The last two prompts persist changes. Reseeding preserves them.

1. Show all low-stock or out-of-stock products.
2. List available products in the Electronics category.
3. What is the price and stock quantity of SKU LAP-001?
4. Update the stock quantity of SKU LAP-001 to 25.
5. Add a Wireless Mouse under Electronics with SKU MOU-101, price ₹799, and stock quantity 50.

## Verification and limits

The [Phase 7 QA report](docs/testing.md) records **22 pytest cases passed, zero failed or skipped** and **9 live scenarios passed across runs** after correcting the available-stock filter. Chrome checks, TypeScript, the production build and dependency checks passed. A subsequent price-range regression check brought the suite to 23 passing cases. Live scripts use synthetic data and consume provider quota.

SQLAlchemy binds values and SQLite enforces foreign keys and uniqueness. The model has no arbitrary SQL tool. Chat sends conversation content, tool definitions and relevant inventory results to the provider. Use approved data only.

This local evaluation app has no authentication or role enforcement. Keep it on a trusted machine. Each turn allows five tool rounds and up to 12 calls. Write protection is per SKU per turn. Verify uncertain changes before resubmitting. Model choices can vary, and very large totals may exceed JavaScript's safe integer precision.

See [development flow](docs/development-flow.md) and [development prompts](docs/development-prompts.md).
