"""Opt-in synthetic acceptance checks. Run separately from pytest."""
import argparse
import os
import sqlite3
from contextlib import closing
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
parser = argparse.ArgumentParser()
parser.add_argument("--groq", action="store_true", required=True)
parser.add_argument("--cases", type=int, nargs="+", default=list(range(1, 10)))
opts = parser.parse_args()

cases = [
    "Show all low-stock or out-of-stock products.",
    "List available products in the Electronics category.",
    "What is the price and stock quantity of SKU LAP-001?",
    "Update the stock quantity of SKU LAP-001 to 25.",
    "Add a Wireless Mouse under Electronics with SKU MOU-101, price ₹799, and stock quantity 50.",
    "Which items have completely run out?",
    "How many laptops do we have on hand for LAP-001?",
    "Create another Wireless Mouse in Electronics, SKU MOU-101, ₹799, 50 units.",
    "Change the stock of LAP-001.",
]


def snapshot(db):
    with closing(sqlite3.connect(db.as_uri() + "?mode=ro", uri=True)) as connection:
        rows = connection.execute(
            "SELECT sku, product_name, category_name, price, quantity, reorder_level "
            "FROM ProductVariants JOIN Inventory USING(variant_id) "
            "JOIN Products USING(product_id) JOIN Categories USING(category_id)"
        )
        return {sku: fields for sku, *fields in rows}


def verify(i, before, after, data):
    records = data["tool_results"]
    ok = [r for r in records if r["status"] == "success"]
    names = {r["name"] for r in ok}
    expected = before.copy()
    assert data["response"].strip()
    if i == 4:
        expected["LAP-001"] = [*before["LAP-001"][:3], 25, 10]
        assert "update_stock" in names
        assert next(r["result"] for r in ok if r["name"] == "update_stock")["previous_quantity"] == 18
    elif i == 5:
        expected["MOU-101"] = ["Wireless Mouse", "Electronics", 79900, 50, 10]
        assert "create_product" in names
    else:
        assert not names.intersection({"update_stock", "create_product"})
    assert after == expected
    if i == 8:
        assert any("Duplicate SKU" in str(t["result"]) for t in records) or (
            data["status"] == "success" and "MOU-101" in str(records))
        return
    assert data["status"] == "success"
    if i == 9:
        return
    rows = [row for r in ok for row in r["result"].get("variants", [r["result"]])]
    if i in {1, 2, 3, 6, 7}:
        targets = {1: {k for k,v in before.items() if v[3]<=v[4]},
                   2: {k for k,v in before.items() if v[1]=="Electronics" and v[3]>0},
                   6: {k for k,v in before.items() if v[3]==0}}.get(i, {"LAP-001"})
        assert {v["sku"] for v in rows} == targets
        for v in rows:
            assert [v["price_paise"],v["quantity"]] == before[v["sku"]][2:4]


with tempfile.TemporaryDirectory() as folder:
    db = Path(folder, "live.db")
    os.environ["DATABASE_URL"] = "sqlite:///" + db.as_posix()
    from app.db.session import DATABASE_PATH
    from app.db.seed import seed
    from app.main import app
    from app.orchestrator.provider import Settings
    from fastapi.testclient import TestClient

    config = Settings()
    if DATABASE_PATH != db or config.llm_base_url.rstrip("/") != "https://api.groq.com/openai/v1" or not config.llm_api_key.get_secret_value():
        raise SystemExit("Unverified: requires Groq configuration and isolated database")
    seed()
    if 8 in opts.cases and 5 not in opts.cases:
        from app.services.inventory import create_by_category
        create_by_category("Wireless Mouse","Electronics",[dict(sku="MOU-101", price_paise=79900, quantity=50)])
    failed = []
    with TestClient(app) as client:
        for index,i in enumerate(opts.cases):
            if index:
                time.sleep(32)
            before = snapshot(db)
            result = client.post("/api/chat", json={"message":cases[i-1]}).json()
            after = snapshot(db)
            print(i, result.get("status"), result.get("tool_names"),
                  ascii(result.get("response","")[:1200].replace(config.llm_api_key.get_secret_value(),"[redacted]")),
                  {k:v for k,v in after.items() if before.get(k)!=v}, flush=True)
            try:
                verify(i, before, after, result)
            except (AssertionError, KeyError, TypeError, StopIteration):
                failed.append(i)
            print("FAILED" if i in failed else "PASS", i, flush=True)
    print("Failed cases",failed)
    sys.exit(bool(failed))
