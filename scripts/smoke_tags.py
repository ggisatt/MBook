"""标签接口冒烟测试。

用法：
    cd ~/mbook-api && PYTHONPATH=. python scripts/smoke_tags.py
"""
from fastapi.testclient import TestClient

from app.main import app
from app.security import create_access_token

client = TestClient(app)
headers = {"Authorization": f"Bearer {create_access_token(1)}"}


def out(label: str, resp) -> None:
    print(f"{label:22} {resp.status_code}  {str(resp.json())[:100]}")


resp = client.get("/api/tags", headers=headers)
print(f"{'list':22} {resp.status_code}  count={len(resp.json())}")

resp = client.post("/api/tags", headers=headers, json={"name": "冒烟标签"})
out("create", resp)
tid = resp.json().get("id") if resp.status_code == 201 else None

out("create duplicate", client.post("/api/tags", headers=headers, json={"name": "冒烟标签"}))
out("create blank", client.post("/api/tags", headers=headers, json={"name": "   "}))

resp = client.get("/api/tags", headers=headers)
print(f"{'list after create':22} {resp.status_code}  count={len(resp.json())}")

if tid:
    out("delete", client.delete(f"/api/tags/{tid}", headers=headers))

resp = client.get("/api/tags", headers=headers)
print(f"{'list after delete':22} {resp.status_code}  count={len(resp.json())}")

out("delete missing", client.delete("/api/tags/999999", headers=headers))
out("no token", client.get("/api/tags", headers={}))
