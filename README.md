# DiffFlow 🔄

> Data pipeline change impact analyzer — preview & quantify every ETL change before deployment.

**DiffFlow** parses SQL queries with [SQLGlot](https://github.com/tobymao/sqlglot), extracts column-level lineage, and produces a quantified impact report when you modify a query. Integrate into CI/CD to catch breaking changes before production.

## 🚀 Quick Start

```bash
pip install -r requirements.txt
```

### CLI

```bash
# Diff two SQL files
python main.py old.sql new.sql

# Extract lineage
python main.py lineage query.sql
```

### API Server

```bash
uvicorn main:app --port 8000
# Interactive docs at http://localhost:8000/docs

curl -X POST http://localhost:8000/api/v1/diff \
  -H "Content-Type: application/json" \
  -d '{"old_sql": "SELECT id FROM users", "new_sql": "SELECT id, name FROM users JOIN orders o ON users.id = o.uid"}'
```

### Example Output

```json
{
  "impact_score": 45,
  "risk_level": "medium",
  "changes": [
    {"type": "tables_added", "items": ["orders"], "severity": "high"},
    {"type": "columns_added", "items": ["name"], "severity": "medium"}
  ]
}
```

## 📊 Why Pay for DiffFlow?

Every broken ETL costs **hours of debugging** and **data trust erosion**:

- ❌ A removed column breaks 5 downstream dashboards → DiffFlow flags **critical** in your PR
- ❌ A changed JOIN doubles row count → DiffFlow detects join changes with **high** severity
- ❌ A filter tweak silently drops 40% of data → DiffFlow quantifies filter impact

**ROI**: One prevented data incident saves 4-8 engineer-hours ($400-$800+). DiffFlow Pro costs $29/mo.

## 💰 Pricing

| Feature | Free | Pro $29/mo | Enterprise $199/mo |
|---|---|---|---|
| SQL diff analysis | ✅ | ✅ | ✅ |
| Lineage extraction | ✅ | ✅ | ✅ |
| CLI | ✅ | ✅ | ✅ |
| REST API | 100 req/day | Unlimited | Unlimited |
| dbt project scanning | — | ✅ | ✅ |
| Batch multi-file analysis | — | ✅ | ✅ |
| GitHub PR comment bot | — | ✅ | ✅ |
| CI/CD GitHub Action | — | ✅ | ✅ |
| Webhook notifications | — | ✅ | ✅ |
| Historical tracking | — | 30 days | Unlimited |
| Self-hosted deployment | — | — | ✅ |
| SSO / SAML | — | — | ✅ |
| SLA & priority support | — | — | ✅ |
| Custom severity rules | — | — | ✅ |

## 🧪 Tests

```bash
pytest test_main.py -v
```

## 🏗️ Tech Stack

- **SQLGlot** — Zero-dependency SQL parsing (no DB needed)
- **FastAPI** — REST API with auto-generated OpenAPI docs
- **Python 3.10+**

## License

MIT — Free for personal & open-source. Commercial features require Pro/Enterprise license key.
