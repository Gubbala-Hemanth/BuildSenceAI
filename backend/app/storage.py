from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from pymongo import MongoClient

from .config import settings


class Storage:
    def __init__(self) -> None:
        self.client = None
        self.db = None
        self.memory: dict[str, dict[str, Any]] = {}
        self.projects: dict[str, dict[str, Any]] = {}
        self.idempotency_index: dict[str, str] = {}
        if not settings.demo_mode:
            try:
                self.client = MongoClient(settings.mongodb_uri, serverSelectionTimeoutMS=1500)
                self.db = self.client[settings.mongodb_database]
            except Exception:
                self.client = None
                self.db = None

    def health(self) -> dict[str, Any]:
        if self.db is None:
            return {"connected": False, "mode": "demo"}
        self.client.admin.command("ping")
        return {"connected": True, "mode": "mongodb", "database": settings.mongodb_database}

    # --- Project CRUD (never returns None on create) ---
    def create_project(self, payload: dict[str, Any]) -> dict[str, Any]:
        now = datetime.now(timezone.utc).isoformat()
        project_id = str(uuid4())
        doc = {
            "id": project_id,
            "name": payload["name"],
            "location": payload.get("location", "Site A"),
            "budget_usd": float(payload["budget_usd"]),
            "owner_id": payload.get("owner_id", "demo-user"),
            "status": "active",
            "created_at": now,
            "updated_at": now,
        }
        if self.db is not None:
            self.db.projects.insert_one(dict(doc))
        else:
            self.projects[project_id] = doc
        return dict(doc)

    def list_projects(self) -> list[dict[str, Any]]:
        if self.db is not None:
            return list(self.db.projects.find({}, {"_id": 0}).sort("created_at", -1).limit(50))
        return list(self.projects.values())[::-1]

    def get_project(self, project_id: str) -> dict[str, Any] | None:
        if self.db is not None:
            return self.db.projects.find_one({"id": project_id}, {"_id": 0})
        return self.projects.get(project_id)

    def update_project(self, project_id: str, updates: dict[str, Any]) -> dict[str, Any] | None:
        clean = {k: v for k, v in updates.items() if v is not None}
        clean["updated_at"] = datetime.now(timezone.utc).isoformat()
        if self.db is not None:
            res = self.db.projects.find_one_and_update(
                {"id": project_id},
                {"$set": clean},
                projection={"_id": 0},
                return_document=True,
            )
            return res
        existing = self.projects.get(project_id)
        if not existing:
            return None
        existing.update(clean)
        return dict(existing)

    def delete_project(self, project_id: str) -> bool:
        if self.db is not None:
            res = self.db.projects.delete_one({"id": project_id})
            return res.deleted_count > 0
        return self.projects.pop(project_id, None) is not None

    # --- Workflow Runs & Idempotency ---
    def save_run(self, document: dict[str, Any]) -> str:
        run_id = document.get("id") or str(uuid4())
        document["id"] = run_id
        document.setdefault("created_at", datetime.now(timezone.utc).isoformat())
        if isinstance(document.get("created_at"), datetime):
            document["created_at"] = document["created_at"].isoformat()
        idem_key = document.get("request", {}).get("idempotency_key")
        if self.db is not None:
            self.db.workflow_runs.replace_one({"id": run_id}, document, upsert=True)
            events = [dict(event, run_id=run_id) for event in document.get("audit_events", [])]
            if events:
                self.db.audit_events.insert_many(events)
        else:
            self.memory[run_id] = document
            if idem_key:
                self.idempotency_index[idem_key] = run_id
        return run_id

    def get_run(self, run_id: str) -> dict[str, Any] | None:
        if self.db is not None:
            return self.db.workflow_runs.find_one({"id": run_id}, {"_id": 0})
        return self.memory.get(run_id)

    def get_run_by_idempotency_key(self, key: str) -> dict[str, Any] | None:
        if not key:
            return None
        if self.db is not None:
            return self.db.workflow_runs.find_one({"request.idempotency_key": key}, {"_id": 0})
        run_id = self.idempotency_index.get(key)
        return self.memory.get(run_id) if run_id else None

    def list_runs(self) -> list[dict[str, Any]]:
        if self.db is not None:
            return list(self.db.workflow_runs.find({}, {"_id": 0}).sort("created_at", -1).limit(25))
        return list(self.memory.values())[-25:][::-1]

    def get_cumulative_ai_spend(self) -> float:
        runs = self.list_runs()
        return sum(float(r.get("usage", {}).get("estimated_cost_usd", 0.0)) for r in runs)


storage = Storage()
