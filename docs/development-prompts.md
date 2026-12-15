# Development prompts

These are the project requests from the development conversation, with whitespace normalized. Historical instructions describe the original sessions only.

## Phase 1 · Foundation

```text
Act as a senior full-stack and AI engineer. Build an AI Inventory Management Agent for a 120-minute evaluation.

The application must allow users to query and manage inventory using natural language through a custom MCP server integrated with an actual AI chat client.

Core requirements:
- Search products by name, SKU and category.
- Retrieve low-stock and out-of-stock products.
- Retrieve product price and quantity.
- Update stock using SKU.
- Create products with variants and initial inventory.
- Interpret natural language using an LLM and invoke actual MCP tools.

Technology stack:
- React, TypeScript, Vite and Tailwind CSS.
- Python, FastAPI, SQLAlchemy, Pydantic and SQLite.
- Official Python MCP SDK with FastMCP.
- Configurable OpenAI-compatible LLM provider.
- Pytest for testing.

Architecture:
Frontend → FastAPI → AI Orchestrator → MCP Client → MCP Server → Service → Repository → Database.

Create a modular project structure with clear separation of responsibilities.

Create AGENTS.md containing the requirements, architecture and these development rules:
- Keep implementation simple and maintainable.
- Use real implementations, not mocked functionality.
- Never expose credentials.
- Do not allow the LLM to execute arbitrary SQL.
- Avoid unnecessary dependencies and abstractions.
- Use existing modules instead of duplicating logic.
- Keep responses concise and edit files directly.
- Only implement the current requested phase.
- Perform comprehensive testing in the final testing phase.

Create the initial project structure, dependency manifests, .gitignore and .env.example.

Do not implement business logic or frontend screens yet.

Finish with a short summary of files created and architectural decisions.
```

## Phase 2 · Inventory

```text
Read AGENTS.md and implement the database, repository and service layers.

Use SQLite and SQLAlchemy with the following exact relational schema:

Categories:
- category_id: primary key
- category_name

Products:
- product_id: primary key
- category_id: foreign key
- product_name
- description

ProductVariants:
- variant_id: primary key
- product_id: foreign key
- sku: unique
- variant_name
- price

Inventory:
- inventory_id: primary key
- variant_id: unique foreign key
- quantity
- reorder_level

Relationships:
- One category has many products.
- One product has many variants.
- One variant has one inventory record.

Business rules:
- Out of stock: quantity = 0.
- Low stock: 0 < quantity <= reorder_level.
- In stock: quantity > reorder_level.
- Available: quantity > 0.

Implement service and repository methods for:
- Searching by name, SKU and category.
- Filtering by stock status.
- Retrieving product details.
- Updating absolute stock quantity.
- Creating products with one or more variants.
- Retrieving inventory summary statistics.

Use database constraints, parameterized queries, foreign key enforcement and transactions. Reject negative prices, negative quantities, duplicate SKUs and invalid categories.

Store monetary values precisely using integer paise internally.

Create an idempotent seed script with at least 15 variants across multiple categories, including Electronics, available products, low-stock products and out-of-stock products.

Ensure LAP-001 exists and MOU-101 does not exist initially.

Use a default reorder level of 10 and variant name Standard when unspecified. Document these assumptions.

Ensure the backend and MCP server use the same absolute database path.

Initialize the database and verify the seeded records.

Do not implement the MCP server or frontend yet. Keep the completion summary short.
```

## Phase 3 · MCP

```text
Read AGENTS.md and inspect the existing database and service layers.

Implement a custom MCP server using the official Python MCP SDK and FastMCP with stdio transport.

Register these tools:
1. search_products
   - Optional name, SKU, category and stock status filters.
2. get_stock_alerts
   - Accept low_stock, out_of_stock or both.
3. get_product_by_sku
   - Return product details, price and stock quantity.
4. update_stock
   - Accept SKU and non-negative quantity.
   - Set the absolute quantity.
   - Return previous and updated quantities.
5. create_product
   - Accept product name, category, description and a list of variants.
   - Each variant includes SKU, variant name, price, initial quantity and reorder level.
   - Create all records within one transaction.
6. get_inventory_summary
   - Return product counts, total units, stock alerts and inventory value.

Requirements:
- Reuse existing services instead of duplicating business logic.
- Use typed arguments and clear tool descriptions so an LLM can understand when to use each tool.
- Return structured results and meaningful errors.
- Distinguish read-only and mutating tools.
- Never expose arbitrary SQL execution.
- Send server logs to stderr, not stdout.
- Make the MCP server independently executable.

Implement an actual MCP client using the official SDK with connection initialization, list_tools, call_tool and cleanup.

Perform a quick protocol smoke check to verify tool discovery and one read-only tool call.

Do not implement the AI orchestration or frontend yet.

Provide a short summary of the registered tools and smoke-check result.
```

## Phase 4 · AI orchestration

```text
Read AGENTS.md and implement the AI client and orchestration layer using the existing MCP client.

Use a configurable OpenAI-compatible LLM provider with native tool calling.

Read LLM_API_KEY, LLM_BASE_URL and LLM_MODEL from environment variables. Never hardcode credentials.

Implement this workflow:
1. Receive a natural-language user message.
2. Discover available tools using MCP list_tools.
3. Convert MCP tool schemas into the LLM provider's tool-calling format.
4. Send the user message and tool definitions to the LLM.
5. Let the LLM select the appropriate tool and arguments.
6. Validate the selected tool and arguments.
7. Execute the tool through MCP call_tool.
8. Return the actual tool result to the LLM.
9. Allow additional tool calls if necessary.
10. Generate a final response grounded in the tool results.

Support conversation history and a maximum of five tool-calling rounds.

The following requests must work naturally:
- Show all low-stock or out-of-stock products.
- List available products in the Electronics category.
- What is the price and stock quantity of SKU LAP-001?
- Update the stock quantity of SKU LAP-001 to 25.
- Add a Wireless Mouse under Electronics with SKU MOU-101, price ₹799, and stock quantity 50.

Also support paraphrased requests rather than matching these exact sentences.

Return the assistant response, structured tool results, tool names, execution status and duration.

Add timeouts, error handling and protection against repeated mutations. Do not automatically retry uncertain write operations.

Do not use keyword-based routing, hardcoded responses or direct calls to MCP tool functions.

The AI must communicate through the actual MCP protocol.

Use a concise system prompt that prevents fabricated inventory data, unauthorized changes and unsupported operations.

If LLM credentials are unavailable, report the blocker instead of simulating successful AI integration.

Implement only this phase and provide a short completion summary.
```

### Live verification follow-up

```text
Yes, I authorize sending synthetic inventory data and MCP tool schemas to Groq for live integration testing.

Use a temporary database and execute all five mandatory natural-language scenarios.

Verify:
- The LLM selects the appropriate MCP tools.
- Tool arguments are correctly extracted from natural language.
- Tools execute through the actual MCP protocol.
- Responses are grounded in real database results.
- Stock updates and product creation persist in the temporary database.

Do not modify the original database or expose API keys in prompts, logs or test reports.

Run each scenario once to minimize API usage. Retry only failed scenarios after fixing the underlying issue.

Report the results in a concise table containing the user prompt, selected MCP tool, execution status and database verification.

Fix any integration issues before completing Phase 4. Leave comprehensive automated testing for Phase 7.
```

## Phase 5 · FastAPI

```text
Read AGENTS.md and integrate the existing services, MCP client and AI orchestrator into FastAPI.

Implement these endpoints:
- GET /api/health
- GET /api/inventory
- GET /api/inventory/summary
- GET /api/categories
- GET /api/products/{sku}
- POST /api/chat

The chat endpoint must accept a message and conversation history and return:
- Assistant response.
- Structured tool results.
- Executed tool names.
- Execution status.
- Execution duration.

All natural-language operations must go through the AI orchestrator and actual MCP client.

Dashboard read endpoints can reuse the existing service layer.

Implement Pydantic validation, consistent error responses, restricted CORS, request timeouts and structured logging.

Manage MCP connection startup and shutdown correctly. Ensure concurrent requests cannot mix conversation histories or tool results.

Do not expose credentials or internal exception details.

Provide Swagger documentation through FastAPI.

Start the backend and perform basic endpoint smoke checks.

Do not implement the frontend yet. Report only important results and blockers.
```

## Phase 6 · Frontend

```text
Read AGENTS.md and inspect the implemented FastAPI endpoints.

Build a professional responsive inventory management frontend using React, TypeScript, Vite and Tailwind CSS.

Use a clean enterprise SaaS design with consistent spacing, readable typography, subtle borders and restrained colors. Avoid excessive gradients and animations.

Create three main sections:

1. Dashboard
- Total products.
- Total stock units.
- Low-stock count.
- Out-of-stock count.
- Inventory value.

2. Inventory
- Product table with name, category, variant, SKU, price, quantity, reorder level and stock status.
- Search and category filters.
- Stock status filters.
- Green, amber and red stock indicators.

3. AI Assistant
- Chat interface connected to POST /api/chat.
- Conversation history.
- Clickable suggestions for all five mandatory sample prompts.
- Structured product tables in responses.
- Stock update cards showing previous and updated quantity.
- Product creation confirmation cards.
- Collapsible MCP execution details showing actual tool names, status and duration.

The AI assistant must accept arbitrary natural-language inventory requests, not only suggested prompts.

Automatically refresh inventory and dashboard statistics after successful mutations.

Implement loading, empty and error states. Prevent duplicate submissions while a request is running.

Use reusable components, typed API responses and centralized API communication.

Do not use fake inventory data, simulated tool execution or hardcoded AI responses.

Keep the interface responsive and prioritize functionality over decorative elements.

Connect the frontend to the real backend and verify the main application loads.

Do not perform comprehensive testing yet. Provide a concise completion summary.
```

## Phase 7 · QA and security

```text
Act as a senior QA and security engineer. Audit the existing application without unnecessarily rewriting working modules.

First review the implementation for:
- SQL injection and unsafe queries.
- Exposed API keys.
- Missing input validation.
- Duplicate SKUs.
- Negative stock or prices.
- Broken foreign key relationships.
- Partial product creation.
- Incorrect stock classification.
- Repeated mutations.
- Unbounded AI tool loops.
- Fake MCP integration.
- Unhandled API and frontend errors.

Fix identified issues.

Then implement and execute tests using a separate temporary SQLite database.

Database and service tests:
- Search by name, SKU and category.
- Available, low-stock and out-of-stock filtering.
- Quantity exactly equal to reorder level.
- Successful stock update.
- Unknown SKU rejection.
- Negative quantity rejection.
- Duplicate SKU rejection.
- Product creation with multiple variants.
- Transaction rollback on failure.
- Seed script idempotency.

MCP tests:
- Start the actual MCP server.
- Connect using the official MCP client.
- Discover tools.
- Invoke every registered tool.
- Verify structured results and invalid argument handling.

AI orchestration tests:
- Tool selection and invocation using a controlled mock LLM.
- Invalid tool arguments.
- Provider failure.
- Multiple tool calls.
- Maximum iteration limit.
- Repeated mutation protection.

API tests:
- Health endpoint.
- Inventory and summary endpoints.
- Chat input validation.
- Error responses.

Run the frontend type checker and production build. Check loading states, filters, chat responses and inventory refresh.

Finally, perform live AI acceptance tests using these prompts:
1. Show all low-stock or out-of-stock products.
2. List available products in the Electronics category.
3. What is the price and stock quantity of SKU LAP-001?
4. Update the stock quantity of SKU LAP-001 to 25.
5. Add a Wireless Mouse under Electronics with SKU MOU-101, price ₹799, and stock quantity 50.

Verify actual database state after mutations.

Also test paraphrased requests, duplicate product creation and ambiguous stock updates.

Fix failures and rerun affected tests.

Create docs/testing.md with actual commands, passed tests, failed tests, skipped tests, live LLM verification and known limitations.

Never fabricate test results. If live AI credentials are unavailable, explicitly mark live integration as unverified.

Keep the final report concise.
```

### Post-QA price-filter report

```text
show me products which lie under price range of 1000 - 3000 rupees
i asked about this, but instead it gave the full checklist with products above the range price
```

## Phase 8 · GitHub submission

```text
Act as a senior software engineer preparing the completed project for GitHub submission.

The implementation and Phase 7 testing are complete. Do not introduce new features, rewrite working code or repeat comprehensive tests.

## Task 1: Final documentation

Create or update README.md with:

- Project overview and problem statement.
- Features and technology stack.
- Mermaid system architecture diagram.
- Mermaid database ER diagram.
- Natural-language to MCP tool execution workflow.
- MCP tools and their responsibilities.
- Installation and startup commands for Windows.
- Environment variable configuration.
- Database initialization instructions.
- All five mandatory demonstration prompts.
- Actual testing results from the Phase 7 QA report.
- Security considerations and known limitations.

Preserve the existing QA report.

Create docs/development-prompts.md containing the actual phase-wise development prompts where available. Do not invent missing historical prompts.

Create docs/development-flow.md explaining the eight development phases and their architectural responsibilities.

Keep documentation concise and professional.

## Task 2: Git repository safety check

Inspect the existing Git status, commit history, branches and remotes.

Verify that the following are excluded from Git:

- .env files containing credentials.
- Groq API keys.
- Local SQLite databases.
- Virtual environments.
- node_modules.
- Build output.
- Python caches.
- Temporary test databases.
- Sensitive logs.

Ensure .env.example contains placeholder values only.

Check staged content and existing Git history for accidentally committed credentials.

Do not print credentials in the terminal or final report.

Do not delete existing commits or rewrite existing Git history.

## Task 3: Create phase-wise commits

Instead of committing the entire project in one commit, organize the existing implementation into logical, phase-wise commits.

Inspect the actual repository structure and selectively stage relevant files for each phase.

Use the following commit sequence:

Phase 1:
chore: initialize project architecture and configuration

Include project configuration, AGENTS.md, dependency manifests, .gitignore, .env.example and initial setup files.

Phase 2:
feat: implement inventory database and business logic

Include database models, schema, seed scripts, repositories, services and inventory validation.

Phase 3:
feat: implement custom MCP server and inventory tools

Include MCP server, tool definitions, MCP client and protocol configuration.

Phase 4:
feat: integrate Groq AI client and MCP tool orchestration

Include LLM provider integration, runtime system prompt, tool discovery, tool selection, tool execution loop and response handling.

Phase 5:
feat: expose inventory and chat APIs using FastAPI

Include API endpoints, application lifecycle, middleware, request validation and error handling.

Phase 6:
feat: build responsive inventory dashboard and AI assistant

Include React components, pages, styling, API integration, inventory filters, chat interface and tool execution visualization.

Phase 7:
test: add integration tests and security improvements

Include automated tests, MCP protocol tests, live AI testing scripts, browser tests and the QA report.

Include security fixes separately only where their changes can be accurately isolated.

Phase 8:
docs: add architecture, setup guide and QA report

Include remaining README documentation, architecture diagrams, development prompts and development-flow documentation.

## Commit rules

- Use selective git add commands instead of git add . for every phase.
- Inspect git diff --cached --stat before each commit.
- Ensure each commit represents a meaningful logical change.
- Maintain dependency order wherever possible.
- Do not create empty commits.
- Do not fabricate intermediate source code or historical changes.
- Do not backdate commits.
- Treat these as retrospective logical commits if implementation was completed before committing.
- If files contain changes from multiple phases, assign them to the most appropriate commit or use selective hunk staging where safe.
- Preserve the final tested implementation exactly.
- Do not rewrite working code merely to create a cleaner commit history.
- If existing commits already cover a phase, preserve them and avoid duplication.

## Task 4: Publish to GitHub

Use the following repository:

https://github.com/saharsh005/Inventory-Management.git

If origin does not exist, execute:

git remote add origin https://github.com/saharsh005/Inventory-Management.git

If origin already exists, verify its URL. Do not overwrite an unrelated remote without confirmation.

Execute:

git branch -M main

Check whether the remote repository already contains commits. If there is conflicting remote history, report the issue instead of force-pushing.

Push using:

git push -u origin main

Do not use force push.

If authentication is required, report the blocker and allow me to authenticate.

## Task 5: Final verification

Execute:

git status
git log --oneline --graph --decorate -15
git remote -v

Verify that:

- All intended files are committed.
- No sensitive files are tracked.
- The working tree is clean.
- The final implementation remains unchanged apart from documentation.
- The push completed successfully.
- The remote main branch contains the intended commits.
- The repository is public, if visibility can be verified.

Do not repeat the full test suite or consume additional Groq API credits.

## Final report

Provide only:

- Commit hashes and messages.
- Documentation created.
- Security verification status.
- GitHub push status.
- Repository URL.
- Any remaining blockers.

Keep responses concise. Execute the tasks directly rather than explaining Git commands unnecessarily.
```
