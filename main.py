"""DiffFlow — Data pipeline change impact analyzer."""
import json
import sys

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import sqlglot
from sqlglot import exp

app = FastAPI(title="DiffFlow API", version="1.0.0",
              description="Quantify the impact of every SQL / ETL change.")


class SQLPair(BaseModel):
    old_sql: str
    new_sql: str


class SQLInput(BaseModel):
    sql: str


def extract_lineage(sql: str) -> dict:
    """Parse SQL and return tables, columns, joins, filters, aggregations."""
    tables, columns, joins, filters, aggs = set(), set(), [], [], set()
    for stmt in sqlglot.parse(sql):
        if not stmt:
            continue
        for t in stmt.find_all(exp.Table):
            if t.name:
                tables.add(t.name)
        for c in stmt.find_all(exp.Column):
            columns.add(f"{c.table}.{c.name}" if c.table else c.name)
        for j in stmt.find_all(exp.Join):
            jt = j.find(exp.Table)
            if jt:
                joins.append(jt.name)
        for w in stmt.find_all(exp.Where):
            filters.append(w.sql())
        for a in stmt.find_all(exp.AggFunc):
            aggs.add(type(a).__name__)
    return {"tables": sorted(tables), "columns": sorted(columns),
            "joins": sorted(joins), "filters": filters,
            "aggregations": sorted(aggs)}


def _diff(old, new, label, sev_add, sev_rm, w_add, w_rm):
    changes, impact = [], 0
    added = set(new) - set(old)
    removed = set(old) - set(new)
    if added:
        changes.append({"type": f"{label}_added", "items": sorted(added), "severity": sev_add})
        impact += len(added) * w_add
    if removed:
        changes.append({"type": f"{label}_removed", "items": sorted(removed), "severity": sev_rm})
        impact += len(removed) * w_rm
    return changes, impact


def analyze_diff(old_sql: str, new_sql: str) -> dict:
    """Compare two SQL statements and return impact report."""
    old, new = extract_lineage(old_sql), extract_lineage(new_sql)
    changes, impact = [], 0
    for label, sa, sr, wa, wr in [
        ("tables", "high", "critical", 20, 30),
        ("columns", "medium", "high", 5, 15),
        ("joins", "high", "critical", 20, 25),
    ]:
        c, i = _diff(old[label], new[label], label, sa, sr, wa, wr)
        changes.extend(c)
        impact += i
    if old["filters"] != new["filters"]:
        changes.append({"type": "filters_changed", "severity": "medium"})
        impact += 10
    if old["aggregations"] != new["aggregations"]:
        changes.append({"type": "aggregations_changed", "severity": "high"})
        impact += 15
    impact = min(impact, 100)
    risk = ("low" if impact < 30 else "medium" if impact < 60
            else "high" if impact < 80 else "critical")
    return {"impact_score": impact, "risk_level": risk, "changes": changes,
            "old_lineage": old, "new_lineage": new}


@app.post("/api/v1/diff")
def api_diff(req: SQLPair):
    try:
        return analyze_diff(req.old_sql, req.new_sql)
    except Exception as e:
        raise HTTPException(400, detail=str(e))


@app.post("/api/v1/lineage")
def api_lineage(req: SQLInput):
    try:
        return extract_lineage(req.sql)
    except Exception as e:
        raise HTTPException(400, detail=str(e))


@app.get("/api/v1/health")
def health():
    return {"status": "ok", "version": "1.0.0"}


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python main.py <old.sql> <new.sql>")
        print("       python main.py lineage <file.sql>")
        sys.exit(1)
    if sys.argv[1] == "lineage":
        with open(sys.argv[2]) as f:
            print(json.dumps(extract_lineage(f.read()), indent=2))
    else:
        with open(sys.argv[1]) as f:
            old = f.read()
        with open(sys.argv[2]) as f:
            new = f.read()
        print(json.dumps(analyze_diff(old, new), indent=2))
