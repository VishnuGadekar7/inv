"""Chrome smoke checks. Vite must be serving localhost:5173."""
import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import AsyncMock, patch
from urllib.parse import urlsplit

from fastapi.testclient import TestClient
from playwright.sync_api import sync_playwright, expect

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def browser_check(page, client):
    errors = []
    page.on("pageerror",lambda exc: errors.append(str(exc)))
    held = []
    sent = []
    def release():
        for _ in range(100):
            if held:
                return held[0]
            page.wait_for_timeout(50)
        raise AssertionError("Expected an intercepted API request")

    def dispatch(route):
        request = route.request
        path = urlsplit(request.url).path
        if path == "/api/chat":
            sent.append(request.post_data_json)
        response = client.request(request.method, path, content=request.post_data,
                                  headers={"Content-Type":"application/json"})
        route.fulfill(status=response.status_code, body=response.content,
                      headers={"Content-Type":"application/json","Access-Control-Allow-Origin":"http://127.0.0.1:5173"})

    def intercept(route):
        if route.request.url.endswith(("/inventory/summary","/chat")) and len(held)==0:
            held.append(route)
        else:
            dispatch(route)

    # Never send writes to a running backend, even with a custom VITE_API_URL.
    def guard(route):
        if route.request.url.startswith("http://127.0.0.1:8000/api/"):
            intercept(route)
        elif route.request.url.startswith("http://127.0.0.1:5173/") and route.request.method == "GET":
            route.continue_()
        else:
            route.abort()

    page.route("**/*",guard)
    page.goto("http://127.0.0.1:5173/",wait_until="domcontentloaded")
    expect(page.get_by_role("status")).to_be_visible()
    release().abort()
    expect(page.get_by_role("alert")).to_be_visible()
    page.get_by_label("Refresh inventory").click()
    expect(page.get_by_text("212",exact=True)).to_be_visible()
    def nav(name):
        page.locator("nav").get_by_text(name,exact=True).click()
    nav("Inventory")
    page.get_by_label("Category", exact=True).select_option(label="Electronics")
    page.get_by_label("Stock status").select_option("available")
    expect(page.locator("tbody tr")).to_have_count(4)
    page.get_by_label("Search inventory").fill("not present")
    expect(page.get_by_text("No matching products")).to_be_visible()
    page.get_by_label("Search inventory").fill("lap-001")
    expect(page.locator("tbody tr")).to_have_count(1)
    nav("AI Assistant")
    expect(page.locator("aside button")).to_have_count(6)
    held.clear()
    page.locator("aside").get_by_text("Update the stock",exact=False).click()
    with page.expect_request("**/api/chat"):
        page.get_by_label("Send message").click()
    expect(page.get_by_text("Processing your request…")).to_be_visible()
    expect(page.get_by_label("Send message")).to_be_disabled()
    dispatch(release())
    expect(page.locator(".confirmation")).to_contain_text("25 units")
    page.locator("details summary").click()
    expect(page.locator("details code")).to_have_text("update_stock")
    nav("Dashboard")
    expect(page.get_by_text("219",exact=True)).to_be_visible()
    nav("Inventory")
    page.get_by_label("Search inventory").fill("LAP-001")
    expect(page.locator("tbody tr")).to_contain_text("25")
    nav("AI Assistant")
    page.locator("aside").get_by_text("Add a Wireless Mouse",exact=False).click()
    page.get_by_label("Send message").click()
    expect(page.locator(".confirmation").last).to_contain_text("MOU-101")
    expect(page.locator(".answer tbody")).to_contain_text("MOU-101")
    assert len(sent)==2 and len(sent[1]["history"])==2
    nav("Dashboard")
    expect(page.get_by_text("269",exact=True)).to_be_visible()
    page.set_viewport_size({"width":390,"height":844})
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert not errors
    print("PASS loading, error recovery, filters, empty state, chat, history, MCP details, both refreshes and mobile width")


with tempfile.TemporaryDirectory() as folder:
    db = Path(folder,"browser.db")
    os.environ.update(DATABASE_URL="sqlite:///"+db.as_posix(), LLM_API_KEY="unused",
                      LLM_BASE_URL="http://127.0.0.1:1", LLM_MODEL="test")
    from app.db.session import DATABASE_PATH
    from app.db.seed import seed
    from app.main import app
    from test_ai import answer

    assert DATABASE_PATH==db
    seed()
    llm = AsyncMock(side_effect=[
        answer(("update_stock",dict(sku="LAP-001",quantity=25))),answer(content="Updated"),
        answer(("create_product",dict(product_name="Wireless Mouse",category="Electronics",
                variants=[dict(sku="MOU-101",price_paise=79900,quantity=50)]))),answer(content="Created")])
    with patch("app.orchestrator.complete",llm), TestClient(app) as client, sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        try:
            browser_check(browser.new_page(),client)
        finally:
            browser.close()
