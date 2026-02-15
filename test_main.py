"""Tests for DiffFlow core engine and API."""
from fastapi.testclient import TestClient
from main import app, extract_lineage, analyze_diff

client = TestClient(app)


def test_lineage_basic():
    result = extract_lineage("SELECT id, name FROM users WHERE active = 1")
    assert "users" in result["tables"]
    assert "id" in result["columns"]
    assert "name" in result["columns"]
    assert len(result["filters"]) == 1


def test_lineage_with_join():
    sql = "SELECT u.id, o.total FROM users u JOIN orders o ON u.id = o.user_id"
    result = extract_lineage(sql)
    assert "users" in result["tables"]
    assert "orders" in result["tables"]
    assert "orders" in result["joins"]


def test_lineage_aggregation():
    result = extract_lineage("SELECT COUNT(id), AVG(salary) FROM employees")
    assert "Count" in result["aggregations"]
    assert "Avg" in result["aggregations"]
    assert "employees" in result["tables"]


def test_diff_no_change():
    sql = "SELECT id FROM users"
    result = analyze_diff(sql, sql)
    assert result["impact_score"] == 0
    assert result["risk_level"] == "low"
    assert result["changes"] == []


def test_diff_table_added():
    old = "SELECT id FROM users"
    new = "SELECT u.id, o.total FROM users u JOIN orders o ON u.id = o.user_id"
    result = analyze_diff(old, new)
    assert result["impact_score"] > 0
    types = [c["type"] for c in result["changes"]]
    assert "tables_added" in types


def test_diff_column_removed():
    old = "SELECT id, name, email FROM users"
    new = "SELECT id FROM users"
    result = analyze_diff(old, new)
    types = [c["type"] for c in result["changes"]]
    assert "columns_removed" in types
    removed = next(c for c in result["changes"] if c["type"] == "columns_removed")
    assert "name" in removed["items"]
    assert "email" in removed["items"]


def test_diff_filter_changed():
    old = "SELECT id FROM users WHERE active = 1"
    new = "SELECT id FROM users WHERE active = 0"
    result = analyze_diff(old, new)
    types = [c["type"] for c in result["changes"]]
    assert "filters_changed" in types


def test_diff_aggregation_changed():
    old = "SELECT COUNT(id) FROM users"
    new = "SELECT SUM(amount) FROM users"
    result = analyze_diff(old, new)
    types = [c["type"] for c in result["changes"]]
    assert "aggregations_changed" in types


def test_diff_critical_risk():
    old = "SELECT a.x, b.y, c.z FROM t1 a JOIN t2 b ON a.id=b.id JOIN t3 c ON b.id=c.id"
    new = "SELECT x FROM t4"
    result = analyze_diff(old, new)
    assert result["impact_score"] >= 80
    assert result["risk_level"] in ("high", "critical")


def test_api_diff():
    resp = client.post("/api/v1/diff", json={
        "old_sql": "SELECT id FROM users",
        "new_sql": "SELECT id, name FROM users"
    })
    assert resp.status_code == 200
    data = resp.json()
    assert "impact_score" in data
    assert "changes" in data


def test_api_lineage():
    resp = client.post("/api/v1/lineage", json={
        "sql": "SELECT id FROM users WHERE active = 1"
    })
    assert resp.status_code == 200
    assert "users" in resp.json()["tables"]


def test_api_health():
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"
