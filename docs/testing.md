# Phase 7 QA report

Run on 15 December 2026 with Windows, Python 3.14, Node 24 and Chrome. Every write targeted a temporary SQLite database. The working inventory file had the same SHA-256 before and after testing.

## Reproduction

PowerShell commands from the project root, with dependencies installed. Keep Vite on 127.0.0.1 port 5173 in another terminal for the browser check. Chrome must be installed. The live script requires the root Groq configuration and sends synthetic inventory and tool schemas to the provider.

```powershell
Set-Location frontend
.\node_modules\.bin\tsc.cmd --noEmit
npm.cmd run build
npm.cmd run dev -- --host 127.0.0.1 --strictPort
```

In a second terminal from the root, run the backend checks. The last line reproduces the focused rerun only.

```powershell
Set-Location backend
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest -q --tb=short
.\.venv\Scripts\python.exe tests/browser.py
.\.venv\Scripts\python.exe tests/live.py --groq
.\.venv\Scripts\python.exe tests/live.py --groq --cases 2
```

## Recorded results

- Pytest passed 22 collected cases with zero failures and zero skips on the final run. Several cases group multiple assertions. The suite covers search and literal wildcard handling, availability and reorder boundaries, negative and invalid inputs, unknown SKUs and categories, seed replay, exact large totals, multi-variant transactions, duplicate rollback and SQLite constraints.
- The official SDK started the stdio server, discovered all six tools, checked read/write annotations and invoked each tool. Invalid calls failed and stored data was checked independently.
- Controlled model tests used real MCP for reads and writes. They checked result feedback, malformed and repeated arguments, unknown tools, multiple calls, provider errors, round and batch limits and repeated writes. A separate lost-response check replaced the transport call to force a timeout and verified one attempt.
- ASGI checks passed for health, inventory, summary, categories, SKU lookup, validation, CORS, sanitized errors and concurrent chats sharing one MCP session.
- Chrome passed loading, sync failure and recovery, search, combined filters, empty results, pending submission lock, chat history, tool details, change cards and dashboard refresh from 212 to 219 to 269 units. The updated SKU appeared in inventory. The dashboard fit a 390 px viewport. Browser API requests went through FastAPI TestClient with a controlled model and real MCP.
- Standalone TypeScript checking, the Vite production build and pip dependency checks passed.

## Live acceptance

Groq served `openai/gpt-oss-120b` through POST /api/chat and the actual MCP server. Each case used a fresh conversation. The first run shared one temporary seed across nine cases. Independent read-only SQLite connections checked before and after rows. Assistant text was reviewed against the returned data.

| Request | Tool | Observed result |
| --- | --- | --- |
| Show all low-stock or out-of-stock products. | get_stock_alerts | Passed with 5 low and 3 empty |
| List available products in the Electronics category. | search_products | Failed initially with 2 results. Passed after correction with LAP-001, MOU-001, MON-001 and HUB-001 |
| What is the price and stock quantity of SKU LAP-001? | get_product_by_sku | Passed at ₹54,999 and 18 units |
| Update the stock quantity of SKU LAP-001 to 25. | update_stock | Passed. SQLite changed from 18 to 25 |
| Add a Wireless Mouse under Electronics with SKU MOU-101, price ₹799, and stock quantity 50. | create_product | Passed. SQLite stored 79,900 paise, 50 units and reorder level 10 |
| Which items have completely run out? | get_stock_alerts | Passed with KEY-001, PEN-001 and SHE-001 |
| How many laptops do we have on hand for LAP-001? | get_product_by_sku | Passed with the persisted 25 units |
| Create another Wireless Mouse in Electronics, SKU MOU-101, ₹799, 50 units. | search_products | Detected duplicate and declined creation. No change |
| Change the stock of LAP-001. | None | Asked for quantity. No change |

All nine passed across runs. Only case 2 was rerun. The model instructions now distinguish available stock from quantities above the reorder level. The initial runner and first focused rerun encountered a Windows file lock during cleanup. Explicitly closing the independent readers fixed cleanup and the final focused command exited successfully. The two leftover synthetic databases were removed. The initial browser interceptor also matched a Vite source module. Restricting interception to backend routes fixed the loading check.

## Security review and limitations

SQLAlchemy binds user values. Static connection and transaction statements accept no user input. No arbitrary SQL tool was present. The configured key had zero exact matches in backend application code, tests, frontend source and build output. This check does not cover external logs or repository history.

The audit added history and name limits, duplicate JSON field rejection, a 12-call cap alongside the five-round cap, exact Python aggregation for large unit totals and safer handling of invalid frontend responses.

The API is for trusted local use. It has no user authentication or role enforcement. Model instructions alone cannot guarantee write intent. SKU replay protection applies within one turn, not across independent requests. Verify uncertain writes before resubmission. JavaScript may round totals above its safe integer range. Live model choices can vary. Browser tests used Chrome only. TestClient emitted a Starlette deprecation warning for its httpx integration.
