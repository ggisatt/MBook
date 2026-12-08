"""流水接口冒烟测试。

用法：
    cd ~/mbook-api && PYTHONPATH=. python scripts/smoke_transactions.py

测试结束后会物理删除本次创建的记录。
"""
import uuid
from datetime import date, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import text

from app.db import engine
from app.main import app
from app.security import create_access_token

client = TestClient(app)
headers = {"Authorization": f"Bearer {create_access_token(1)}"}


def out(label: str, resp) -> None:
    body = resp.json()
    print(f"{label:26} {resp.status_code}  {str(body)[:110]}")


cats_exp = client.get("/api/categories?type=expense", headers=headers).json()
cats_inc = client.get("/api/categories?type=income", headers=headers).json()
exp_cat = next(c for c in cats_exp if c["name"] == "餐饮")
inc_cat = cats_inc[0]

tags = client.get("/api/tags", headers=headers).json()
tag_id = tags[0]["id"] if tags else None
tag_ids = [tag_id] if tag_id else []

day = date.today() - timedelta(days=1)
u = str(uuid.uuid4())

payload = {
    "type": "expense",
    "amount": 1234,
    "category_id": exp_cat["id"],
    "occurred_day": day.isoformat(),
    "note": "[smoke] 测试流水",
    "tags": tag_ids,
    "client_uuid": u,
}

resp = client.post("/api/transactions", headers=headers, json=payload)
out("create", resp)
tid = resp.json().get("id")

resp = client.post("/api/transactions", headers=headers, json=payload)
out("create again (idempotent)", resp)
print("   same id:", resp.json().get("id") == tid)

out(
    "amount=0",
    client.post(
        "/api/transactions",
        headers=headers,
        json={**payload, "client_uuid": str(uuid.uuid4()), "amount": 0},
    ),
)
out(
    "type mismatch",
    client.post(
        "/api/transactions",
        headers=headers,
        json={**payload, "client_uuid": str(uuid.uuid4()), "category_id": inc_cat["id"]},
    ),
)
out(
    "bad tag",
    client.post(
        "/api/transactions",
        headers=headers,
        json={**payload, "client_uuid": str(uuid.uuid4()), "tags": [999999]},
    ),
)

out("get", client.get(f"/api/transactions/{tid}", headers=headers))

resp = client.get(f"/api/transactions?month={day.strftime('%Y-%m')}", headers=headers)
out("list by month", resp)
print("   count:", len(resp.json()["items"]))

out("list cursor", client.get("/api/transactions?limit=2", headers=headers))

resp = client.get("/api/transactions?page=1&size=2", headers=headers)
out("list page mode", resp)
print("   total:", resp.json()["total"])

out(
    "patch amount",
    client.patch(f"/api/transactions/{tid}", headers=headers, json={"amount": 4321}),
)
if tag_id:
    resp = client.get(f"/api/transactions?tag_id={tag_id}", headers=headers)
    out("filter by tag", resp)
    print("   count:", len(resp.json()["items"]))

out("delete", client.delete(f"/api/transactions/{tid}", headers=headers))
out("delete again", client.delete(f"/api/transactions/{tid}", headers=headers))
out("get after delete", client.get(f"/api/transactions/{tid}", headers=headers))
out("no token", client.get("/api/transactions", headers={}))

with engine.begin() as conn:
    conn.execute(
        text("DELETE FROM transaction_tags WHERE transaction_id = :t"), {"t": tid}
    )
    conn.execute(text("DELETE FROM transactions WHERE id = :t"), {"t": tid})
print("cleaned up test rows")
