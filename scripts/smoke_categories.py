"""分类接口冒烟测试（不经过网络，直接用 TestClient 调 ASGI 应用）。

用法：
    cd ~/mbook-api && PYTHONPATH=. python scripts/smoke_categories.py

只操作用户自建分类，不修改任何系统分类；结束时数据恢复原状。
"""
from fastapi.testclient import TestClient

from app.main import app
from app.security import create_access_token

client = TestClient(app)
headers = {"Authorization": f"Bearer {create_access_token(1)}"}


def out(label: str, resp) -> None:
    print(f"{label:22} {resp.status_code}  {str(resp.json())[:100]}")


resp = client.get("/api/categories?type=expense", headers=headers)
print(f"{'list expense':22} {resp.status_code}  count={len(resp.json())}")

resp = client.post(
    "/api/categories",
    headers=headers,
    json={"name": "冒烟测试", "type": "expense", "icon": "test"},
)
out("create", resp)
cid = resp.json().get("id") if resp.status_code == 201 else None

out(
    "create duplicate",
    client.post(
        "/api/categories",
        headers=headers,
        json={"name": "冒烟测试", "type": "expense"},
    ),
)

if cid:
    out(
        "patch",
        client.patch(
            f"/api/categories/{cid}",
            headers=headers,
            json={"name": "冒烟测试改名"},
        ),
    )
    out(
        "search renamed",
        client.get("/api/categories?type=expense", headers=headers),
    )
    out("delete", client.delete(f"/api/categories/{cid}", headers=headers))

out("patch system cat", client.patch("/api/categories/1", headers=headers, json={"name": "餐饮"}))
out("no token", client.get("/api/categories", headers={}))
