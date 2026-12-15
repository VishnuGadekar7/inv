<div align="center">

<a id="top"></a>
<img src="docs/media/banner.png" alt="Stockroom AI Inventory Management project banner" width="100%">

<h3>A production-minded inventory assistant that turns plain-English requests into validated MCP tool calls and transactional database operations.</h3>

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-TypeScript-61DAFB?logo=react&logoColor=black)
![MCP](https://img.shields.io/badge/MCP-FastMCP-6E56CF)
![SQLite](https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white)
![Tests](https://img.shields.io/badge/pytest-23%20passing-brightgreen)

[System design](#system-design) · [Prompt engineering](#prompt-engineering) · [Demo](#demo) · [Quick start](#quick-start) · [Testing](#testing) · [Roadmap](#limits-and-roadmap)

</div>

---

<details open>
<summary><b>Explore this README</b></summary>

| Section | What you'll find |
| --- | --- |
| [System design](#system-design) | Problem, architecture, data model, contracts, trade-offs, reliability and roadmap |
| [Prompt engineering](#prompt-engineering) | Prompt strategy and iteration notes |
| [Demo](#demo) | Visual walkthrough and five recruiter-ready scenarios |
| [Quick start](#quick-start) | Local setup for Windows and the MCP server |
| [Testing](#testing) | Automated, integration and end-to-end verification |
| [Limits and roadmap](#limits-and-roadmap) | Known constraints and production next steps |

</details>

<table>
<tr>
<td width="25%" align="center"><b>Natural language</b><br>Ask in plain English</td>
<td width="25%" align="center"><b>Typed tools</b><br>Six narrow MCP operations</td>
<td width="25%" align="center"><b>Safe writes</b><br>Validation and transactions</td>
<td width="25%" align="center"><b>Visible execution</b><br>Inspect every tool call</td>
</tr>
</table>

---

## System design

### 1. Problem and goals

Stockroom gives a single inventory operator a conversational interface for finding products, reviewing shortages, checking prices and quantities, updating stock, and creating products with variants. It demonstrates how a language model can safely participate in a real business workflow without receiving arbitrary database access.

**Goals**

- Interpret natural-language inventory requests.
- Expose a narrow, typed MCP tool surface.
- Keep business rules deterministic and independent of the model.
- Preserve database integrity for every read and write.
- Make tool execution visible so users can verify what the assistant did.

**Non-goals**

- Authentication or authorization.
- A multi-user or multi-tenant system.
- A general-purpose SQL or shell interface for the model.
- A production deployment or distributed architecture.
- Replacing the database with a vector store or using an LLM as the source of truth.

This repository is intentionally a local, single-user evaluation system. The architecture creates a clear path to a production system without adding premature infrastructure.

### 2. Architecture

<details open>
<summary><b>View the request flow</b></summary>

```mermaid
flowchart LR
    U[User] --> C[Claude Desktop or web chat]
    C -->|Natural-language request| L[LLM]
    L -->|Tool call| S[MCP server<br/>stdio + JSON-RPC]
    S -->|Validated operation| B[Inventory business rules]
    B -->|Parameterized query| D[(SQLite)]
    D --> B
    B --> S
    S --> L
    L --> C
    C --> U
```

The primary implementation uses a React frontend, FastAPI backend, Python MCP SDK client, FastMCP server, service layer, SQLAlchemy repository and SQLite. Claude Desktop can use the same MCP server directly over stdio.

</details>

<details>
<summary><b>View the implementation architecture</b></summary>

```mermaid
flowchart LR
    UI[React · TypeScript] -->|HTTP| API[FastAPI]
    API --> ORCH[AI orchestrator]
    ORCH <-->|Tool calling| LLM[OpenAI-compatible LLM]
    ORCH --> CLIENT[MCP SDK client]
    CLIENT <-->|stdio · JSON-RPC| SERVER[FastMCP server]
    SERVER --> SERVICE[Inventory service]
    API --> SERVICE
    SERVICE --> REPO[SQLAlchemy repository]
    REPO --> DB[(SQLite)]
```

</details>

#### One request, end to end

<details open>
<summary><b>Follow an update from user intent to database commit</b></summary>

```mermaid
sequenceDiagram
    actor User
    participant Client as Claude Desktop / Web UI
    participant LLM as LLM
    participant MCP as MCP server
    participant Rules as Inventory service
    participant DB as SQLite

    User->>Client: "Update LAP-001 to 25"
    Client->>LLM: Request + available tool schemas
    LLM-->>Client: update_stock(sku="LAP-001", quantity=25)
    Client->>MCP: tools/call update_stock
    MCP->>Rules: validate and apply stock update
    Rules->>DB: BEGIN transaction
    DB-->>Rules: previous quantity
    Rules->>DB: UPDATE inventory quantity
    DB-->>Rules: committed result
    Rules-->>MCP: previous and updated quantities
    MCP-->>Client: structured tool result
    Client->>LLM: Tool result
    LLM-->>Client: "LAP-001 now has 25 units."
    Client-->>User: Answer with verifiable execution details
```

</details>

### 3. Component responsibilities

| Component | Responsibility |
| --- | --- |
| **Client / UI** | Collects user intent, presents tool schemas to the model, invokes MCP tools and renders the response. It interprets language but does not own inventory policy. |
| **LLM** | Converts natural language into a tool call and explains a validated result. It cannot execute SQL or call an undeclared tool. |
| **MCP server** | Defines typed, discoverable operations and translates MCP requests into service calls. |
| **Inventory service** | Owns validation, stock-status rules, price handling and transaction boundaries. |
| **Repository** | Builds parameterized SQLAlchemy queries and maps database rows to application results. |
| **SQLite** | Enforces relationships, uniqueness and non-negative quantity constraints; it is the source of truth. |

This separation keeps model behavior replaceable, business rules testable and persistence concerns isolated.

### 4. Data model

<details open>
<summary><b>Explore the entity relationships</b></summary>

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
        int price_paise
    }
    Inventory {
        int inventory_id PK
        int variant_id FK "UNIQUE"
        int quantity
        int reorder_level
    }
```

</details>

- **One-to-many:** one category contains many products; one product has many variants.
- **One-to-one:** each variant has exactly one inventory record. The unique foreign key on `Inventory.variant_id` enforces this relationship.
- **Why separate inventory:** product and variant metadata can change independently from stock quantities. This keeps stock writes narrowly scoped and creates a natural extension point for warehouse-specific inventory rows later.

Prices are integer paise to avoid floating-point rounding. Stock status is derived from quantity and reorder level:

| Status | Rule |
| --- | --- |
| Out of stock | `quantity = 0` |
| Low stock | `0 < quantity <= reorder_level` |
| In stock | `quantity > reorder_level` |
| Available | `quantity > 0` |

### 5. Tool contract design

The server exposes a small set of coarse-grained operations. Each tool has a typed input schema, structured output and MCP annotations describing whether it reads, writes or creates data.

<details open>
<summary><b>View all tool contracts</b></summary>

| Tool | Input | Output |
| --- | --- | --- |
| `search_products` | Optional name, exact SKU, category, status and inclusive price bounds in paise | `{ "variants": [...] }` |
| `get_stock_alerts` | Optional `low_stock`, `out_of_stock` or `both` | `{ "variants": [...] }` |
| `get_product_by_sku` | Exact SKU | Product, variant, price, quantity and status |
| `get_inventory_summary` | No arguments | Product, variant, unit, availability and alert counts plus total value |
| `update_stock` | Exact SKU and non-negative absolute quantity | Previous quantity, updated quantity and current status |
| `create_product` | Product name, existing category, description and one or more variants | `{ "variants": [...] }` |

</details>

The implementation currently has six tools. A four-tool API would be equally valid for a smaller demo—for example, search, inspect, mutate stock and create products—but splitting reads by intent keeps the generated schemas focused and the UI easier to explain. A coarse tool surface reduces prompt complexity, limits the model's choices and makes authorization and auditing easier than exposing many fine-grained operations. The model receives a stable contract rather than a flexible SQL API.

### 6. Key decisions and trade-offs

| Decision | Alternative | Rationale |
| --- | --- | --- |
| **SQLite** | PostgreSQL | Zero setup and a portable demo database; repository boundaries permit a later PostgreSQL migration. |
| **stdio transport** | HTTP/SSE | Claude Desktop and local MCP clients use stdio directly, with no server or network configuration for the demo. |
| **Raw SQLAlchemy queries** | Full ORM abstraction | Keeps the code small and gives explicit control over joins and aggregate queries at this scale. |
| **Rules in the server** | Rules in the prompt | Deterministic validation and stock calculations do not depend on model compliance. |
| **Absolute stock updates** | Relative increments | "Set to 25" is idempotent and safer to retry than "add 5". |
| **Typed MCP tools** | Arbitrary SQL tool | The model can only perform approved operations with validated arguments. |

### 7. Reliability and security

- SQLAlchemy binds values rather than interpolating user input.
- Pydantic and MCP schemas validate types, ranges and required fields.
- Database constraints enforce positive prices, non-negative quantities, unique SKUs and valid relationships.
- SQLite foreign-key enforcement protects referential integrity.
- Stock updates and product creation use transactions; partial writes are rolled back on failure.
- MCP server logging uses stderr so stdout remains reserved for JSON-RPC messages.
- Tool annotations identify read-only, destructive and idempotent operations.
- The model never receives arbitrary SQL execution capabilities.

The main residual risk is an LLM interpreting ambiguous language as a destructive write. The system mitigates this with absolute updates, narrow schemas, confirmation-visible results and an explicit retry policy: uncertain writes should not be replayed without checking the current SKU.

### 8. Scalability roadmap

| Area | Next step |
| --- | --- |
| Data layer | Move from SQLite to PostgreSQL with migrations and connection pooling. |
| Transport | Add an authenticated HTTP/SSE or Streamable HTTP MCP server. |
| Auditability | Record actor, SKU, before/after quantity, timestamp and request ID for every stock change. |
| Querying | Add cursor-based pagination and stable ordering for large result sets. |
| Performance | Index `sku`, category, status-related fields and common filter combinations. |
| Inventory model | Add warehouses and stock per warehouse while preserving variant-level metadata. |
| Operations | Add low-stock alerts, scheduled notifications and configurable thresholds. |
| Access control | Add authentication, role-based permissions and write approvals. |

### 9. Testing strategy

Tests are isolated from live data and run against temporary SQLite databases.

| Level | Coverage |
| --- | --- |
| Unit | Validation, status calculation, search filters, stock updates and product creation |
| Repository | Relationships, constraints, uniqueness and transaction behavior |
| MCP contract | Tool discovery, schemas, annotations and structured responses |
| Integration | FastAPI routes, orchestrator tool selection and MCP subprocess communication |
| End-to-end | The five demo prompts below, with database state verified after writes |

**End-to-end checklist**

| # | Prompt | Expected result |
| --- | --- | --- |
| 1 | Show all low-stock or out-of-stock products. | `get_stock_alerts` returns only alert states. |
| 2 | List available products in the Electronics category. | `search_products` filters category and positive stock. |
| 3 | What is the price and stock quantity of SKU LAP-001? | `get_product_by_sku` returns the exact variant. |
| 4 | Update the stock quantity of SKU LAP-001 to 25. | `update_stock` returns the previous and updated quantity. |
| 5 | Add a Wireless Mouse under Electronics with SKU MOU-101, price ₹799 and stock quantity 50. | The product, variant and inventory row are created atomically. |

[Back to top](#top)

---

## Prompt engineering

<!-- TODO: Add your prompt-engineering narrative, prompt templates, tool-selection examples and iteration notes here. -->

_This section is intentionally reserved for the prompt-engineering content you will add._

[Back to top](#top)

---

## Demo

<div align="center">

<img src="docs/media/dash3.jpg" alt="Stockroom dashboard with inventory value, stock totals and alerts" width="900">

</div>

<table>
<tr>
<td width="50%" align="center">
<img src="docs/media/dash1.jpg" alt="Stockroom AI assistant using MCP tools" width="100%">
<br><b>Conversational inventory</b>
</td>
<td width="50%" align="center">
<img src="docs/media/dash2.jpg" alt="Stockroom inventory table with stock statuses" width="100%">
<br><b>Searchable inventory</b>
</td>
</tr>
</table>

<details open>
<summary><b>Run the five-step recruiter demo</b></summary>

| Step | Prompt | What to show |
| --- | --- | --- |
| 1 | "Show all low-stock or out-of-stock products." | Alert filtering and a read-only MCP call |
| 2 | "List available products in the Electronics category." | Combined category and availability filters |
| 3 | "What is the price and stock quantity of SKU LAP-001?" | Exact-SKU lookup and structured output |
| 4 | "Update the stock quantity of SKU LAP-001 to 25." | Validation, transaction and before/after quantities |
| 5 | "Add a Wireless Mouse under Electronics with SKU MOU-101, price 799 and stock 50." | Atomic product, variant and inventory creation |

</details>

The final two prompts persist changes; the seed command preserves existing quantities. Add a 20-40 second demo recording at `docs/media/demo.gif` when the visual walkthrough is ready.

[Back to top](#top)

---

## Quick start

**Requirements:** Git, Python 3.11+, Node.js 22.12+ with npm.

### 1. Clone and configure

```powershell
git clone https://github.com/saharsh005/Inventory-Management.git
Set-Location Inventory-Management
Copy-Item .env.example .env
notepad .env
```

Set these values in the root `.env`. Existing shell variables take precedence.

| Variable | Purpose |
| --- | --- |
| `LLM_API_KEY` | Private backend API key |
| `LLM_BASE_URL` | OpenAI-compatible endpoint |
| `LLM_MODEL` | Model with native tool calling |
| `DATABASE_URL` | SQLite URL; `sqlite:///inventory.db` resolves to `backend/inventory.db` |

Never put provider credentials in frontend settings.

### 2. Start the backend

```powershell
Set-Location backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[test,browser]"
.\.venv\Scripts\python.exe -m app.db.seed
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

### 3. Start the frontend

In a second terminal from the repository root:

```powershell
Set-Location frontend
npm.cmd ci
npm.cmd run dev -- --host 127.0.0.1 --strictPort
```

### 4. Open the application

| What | URL |
| --- | --- |
| Application | http://127.0.0.1:5173/ |
| Swagger | http://127.0.0.1:8000/docs |
| Health check | http://127.0.0.1:8000/api/health |

For standalone MCP protocol diagnostics, run `python -m app.mcp_client.smoke` from `backend`.

<details>
<summary><b>Optional: configure Claude Desktop</b></summary>

Add the server to `claude_desktop_config.json` using absolute paths, then fully quit and restart Claude Desktop.

```json
{
  "mcpServers": {
    "stockroom": {
      "command": "<absolute path to backend/.venv/python>",
      "args": ["-m", "app.mcp_server"]
    }
  }
}
```

The working directory must be the `backend` directory so the module and database path resolve correctly.

</details>

[Back to top](#top)

---

## Project structure

```text
Inventory-Management/
├── backend/
│   ├── app/
│   │   ├── api/              FastAPI routes and schemas
│   │   ├── db/               models, session, repository and seed
│   │   ├── mcp_client/       MCP SDK client
│   │   ├── mcp_server/       FastMCP tool definitions
│   │   ├── services/         inventory rules and transactions
│   │   └── orchestrator.py   model and tool-call loop
│   └── tests/
├── frontend/                 React + TypeScript + Tailwind UI
├── docs/                     QA, development flow and prompts
├── .env.example
└── AGENTS.md
```

---

## Testing

| Check | Result |
| --- | --- |
| pytest | **23 passing**, 0 failed, 0 skipped |
| Live scenarios | **9 passed** across runs |
| Frontend | TypeScript, production build and dependency checks passed |
| Browser | Chrome checks passed |

```powershell
Set-Location backend
python -m pytest
```

Full report: [docs/testing.md](docs/testing.md)

[Back to top](#top)

---

## Limits and roadmap

| Area | Current state |
| --- | --- |
| Authentication | None; intended for a trusted local environment |
| Concurrency | Local single-user evaluation |
| Deployment | Local development only |
| Model behavior | Results may vary; uncertain writes require verification |
| Numeric precision | Very large totals may exceed JavaScript safe integer precision |

The detailed scalability roadmap appears in [System design](#8-scalability-roadmap).

[Back to top](#top)

---

## More documentation

- [Phase 7 QA report](docs/testing.md)
- [Development flow](docs/development-flow.md)
- [Development prompts](docs/development-prompts.md)

---

<div align="center">

Built by [@saharsh005](https://github.com/saharsh005) for the AI-Native Product Engineer challenge.

</div>
