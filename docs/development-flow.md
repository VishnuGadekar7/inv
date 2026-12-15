# Development flow

The eight commits group the finished files retrospectively by responsibility. They preserve the final source, including later fixes such as inclusive price filters. Their timestamps describe submission preparation.

| Phase | Responsibility | Boundary |
| --- | --- | --- |
| 1 · Foundation | Establish the package layout, development rules, dependencies and environment template. | Keep runtime files and credentials local. |
| 2 · Inventory | Define SQLite relationships, seed data, validation and transactions. | Services own inventory operations. Repositories issue SQLAlchemy queries. |
| 3 · MCP | Publish six typed FastMCP tools and implement discovery and calls over stdio. | The server delegates to services. The client owns protocol setup and cleanup. |
| 4 · AI | Convert MCP schemas to native functions, validate model calls and feed results back into chat. | A configurable provider selects tools. Request-local limits and write guards constrain execution. |
| 5 · HTTP | Expose reads and chat through FastAPI with validation, timeouts, logging and CORS. | Each worker manages one MCP session. Only dashboard reads bypass orchestration. |
| 6 · UI | Build dashboard metrics, inventory filters and conversational controls. | A typed API client supplies live data. Mutations trigger a fresh snapshot. |
| 7 · QA | Exercise the database, real MCP process, controlled model, HTTP handlers, browser and live provider. | Tests isolate writes in temporary databases. See the [recorded results](testing.md). |
| 8 · Submission | Document installation, architecture, prompts and evidence. | Review tracked files, preserve the QA report and publish without rewriting history. |
