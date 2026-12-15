import pytest
from sqlalchemy.exc import IntegrityError
from app.db.session import engine
from app.db.seed import seed
from app.services import inventory as service


def variant(sku, **fields):
    return {"sku":sku, "price_paise":125, "quantity":4, **fields}


def create(*variants):
    return service.create_by_category("Adapter", "Electronics", list(variants))


def test_search():
    assert service.search(name="apt") == service.search(sku="lap-001") == [service.get_details("LAP-001")]
    assert len(service.search(category="electronics")) == 5
    assert service.search(name="%") == []
    assert not service.search(sku="missing") and not service.search(name="_")


@pytest.mark.parametrize("status,count", [("available",12),("in_stock",7),("low_stock",5),("out_of_stock",3)])
def test_status(status, count):
    rows = service.search(status=status)
    assert len(rows) == count
    for row in rows:
        q, level = row["quantity"], row["reorder_level"]
        assert {"available":q>0,"in_stock":q>level,"low_stock":0<q<=level,"out_of_stock":q==0}[status]


def test_update_and_boundary():
    change = service.update_stock("LAP-001", 10)
    assert (change["previous_quantity"],change["updated_quantity"]) == (18,10)
    assert service.get_details("LAP-001")["status"] == "low_stock"
    assert service.update_stock("LAP-001",0)["status"] == "out_of_stock"


def test_not_found():
    with pytest.raises(LookupError):
        service.update_stock("BAD", 0)
    with pytest.raises(ValueError, match="Unknown category"):
        service.create_by_category("Test","Missing",[variant("X")])


@pytest.mark.parametrize("quantity", [-1,True,1.5,"7"])
def test_invalid_update(quantity):
    with pytest.raises(ValueError):
        service.update_stock("LAP-001",quantity)
    assert service.get_details("LAP-001")["quantity"] == 18


@pytest.mark.parametrize("field", ["price_paise","quantity","reorder_level"])
def test_negative(field):
    with pytest.raises(ValueError):
        create(variant("X",**{field:-1}))


def test_variants():
    before = service.summary()
    rows = create(variant("A"),variant("B",variant_name="Large"))
    assert [v["variant_name"] for v in rows] == ["Standard","Large"]
    assert len({v["product_id"] for v in rows}) == 1
    assert service.summary()["inventory_value_paise"] == before["inventory_value_paise"]+1000
    assert service.summary()["products"] == 16


def test_rollback():
    before = service.search()
    with pytest.raises(ValueError,match="Duplicate SKU"):
        create(variant("NEW"),variant(" lap-001 "))
    assert before == service.search()
    with engine.connect() as c:
        assert c.exec_driver_sql("SELECT count(*) FROM Products").scalar() == 15


def test_integrity():
    with engine.begin() as c:
        assert c.exec_driver_sql("PRAGMA foreign_keys").scalar() == 1
        assert not c.exec_driver_sql("PRAGMA foreign_key_check").all()
        for statement in ["UPDATE Inventory SET quantity=-1", "UPDATE ProductVariants SET price=-1",
                          "UPDATE Products SET category_id=99999","UPDATE Inventory SET variant_id=1"]:
            with pytest.raises(IntegrityError):
                c.exec_driver_sql(statement)


def test_seed():
    service.update_stock("LAP-001",25)
    before = service.search()
    seed()
    seed()
    assert before == service.search()


def test_price_bounds():
    keyboard = service.get_details("KEY-001")
    assert service.search(min_price_paise=129900, max_price_paise=129900) == [keyboard]
    assert not service.search(min_price_paise=100000, max_price_paise=300000, status="available")
    assert service.search(max_price_paise=1250)[0]["sku"] == "PEN-001"
    assert service.search(min_price_paise=5499900) == [service.get_details("LAP-001")]
    with pytest.raises(ValueError):
        service.search(min_price_paise=200, max_price_paise=100)


def test_large_summary():
    service.update_stock("LAP-001",2**63-1)
    assert service.summary()["units"] == 2**63-1+194
