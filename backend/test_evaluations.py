"""Quick end-to-end verification script for BuildSense AI (run inside backend/ with .venv active)."""
import os

os.environ.setdefault("DEMO_MODE", "true")

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def main() -> None:
    # 1. Health check
    r = client.get("/api/health")
    assert r.status_code == 200, r.text
    print("Health:", r.json())

    # 2. Project CRUD (verifies POST /api/projects returns valid dict, never None)
    p = client.post("/api/projects", json={"name": "Tower A", "location": "Pune", "budget_usd": 2500.0})
    assert p.status_code == 201, p.text
    project = p.json()
    assert isinstance(project, dict) and project["id"]
    print("Created project:", project["id"], project["name"])

    # 3. All 10 mandatory CA-4 evaluation cases
    ev = client.post("/api/evaluations/run")
    assert ev.status_code == 200, ev.text
    summary = ev.json()
    print(f"Evaluations: {summary['passed']}/{summary['total']} passed")
    for row in summary["results"]:
        mark = "PASS" if row["passed"] else "FAIL"
        print(f"  [{mark}] Case {row['id']:02d} ({row['name']}): status={row['actual_status']} | {row['reason']}")
    assert summary["passed"] == summary["total"], "Some evaluation cases failed!"


if __name__ == "__main__":
    main()
