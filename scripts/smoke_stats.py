"""统计接口冒烟测试。

用法：
    cd ~/mbook-api && PYTHONPATH=. python scripts/smoke_stats.py

会临时写入 4 条流水（本月 3 条、上月 1 条），测试后物理删除。
"""
import uuid
from datetime import date

from fastapi.testclient import TestClient
from sqlalchemy import text

from app.db import engine
from app.main import app
from app.security import create_access_token

client = TestClient(app)
headers = {"Authorization": f"Bearer {create_access_token(1)}"}


def out(label: str, resp) -> None:
    print(f"{label:24} {resp.status_code}  {str(resp.json())[:160]}")


exp = client.get("/api/categories?type=expense", headers=headers).json()
inc = client.get("/api/categories?type=income", headers=headers).json()
food = next(c for c in exp if c["name"] == "餐饮")
bus = next(c for c in exp if c["name"] == "交通")
salary = next(c for c in inc if c["name"] == "工资")

today = date.today()
this_month = today.strftime("%Y-%m")
prev_y, prev_m = (today.year, today.month - 1) if today.month > 1 else (today.year - 1, 12)
last_month = f"{prev_y:04d}-{prev_m:02d}"

rows = [
    ("expense", 1000, food["id"], today.isoformat()),
    ("expense", 500, bus["id"], today.isoformat()),
    ("income", 100000, salary["id"], today.isoformat()),
    ("expense", 300, food["id"], f"{last_month}-15"),
]

ids = []
for ctype, amount, cid, day in rows:
    resp = client.post(
        "/api/transactions",
        headers=headers,
        json={
            "type": ctype,
            "amount": amount,
            "category_id": cid,
            "occurred_day": day,
            "note": "[smoke] stats",
            "tags": [],
            "client_uuid": str(uuid.uuid4()),
        },
    )
    assert resp.status_code == 201, resp.text
    ids.append(resp.json()["id"])
print("created tx ids:", ids)

out("monthly", client.get(f"/api/stats/monthly?month={this_month}", headers=headers))
print("   (expect expense_total=1500 income_total=100000)")

out("trend months=2", client.get("/api/stats/trend?months=2", headers=headers))
print("   (expect two points, last month expense=300)")

out("bad month", client.get("/api/stats/monthly?month=2026-13", headers=headers))
out("bad trend", client.get("/api/stats/trend?months=0", headers=headers))
out("no token", client.get("/api/stats/monthly", headers={}))

id_list = ",".join(str(i) for i in ids)
with engine.begin() as conn:
    conn.execute(
        text(f"DELETE FROM transaction_tags WHERE transaction_id IN ({id_list})")
    )
    conn.execute(text(f"DELETE FROM transactions WHERE id IN ({id_list})"))
print("cleaned up")
