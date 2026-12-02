from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .evaluation_cases import CASES
from .models import AnalyzeRequest, ProjectCreate, ProjectUpdate
from .storage import storage
from .workflow import run_workflow

app = FastAPI(title="BuildSense AI API", version="1.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin, "http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> dict:
    try:
        return {"api": "ok", "database": storage.health(), "demo_mode": settings.demo_mode}
    except Exception as exc:
        return {"api": "ok", "database": {"connected": False, "error": str(exc)}, "demo_mode": settings.demo_mode}


# --- Project CRUD (Fixes POST /api/projects returning None) ---
@app.post("/api/projects", status_code=201)
def create_project(payload: ProjectCreate) -> dict:
    project = storage.create_project(payload.model_dump())
    if not project:
        raise HTTPException(status_code=500, detail="Failed to create project")
    return project


@app.get("/api/projects")
def list_projects() -> list[dict]:
    return storage.list_projects()


@app.get("/api/projects/{project_id}")
def get_project(project_id: str) -> dict:
    project = storage.get_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@app.patch("/api/projects/{project_id}")
def update_project(project_id: str, payload: ProjectUpdate) -> dict:
    project = storage.update_project(project_id, payload.model_dump(exclude_unset=True))
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@app.delete("/api/projects/{project_id}")
def delete_project(project_id: str) -> dict:
    deleted = storage.delete_project(project_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Project not found")
    return {"deleted": True, "id": project_id}


# --- Workflow Analysis & Audit ---
@app.post("/api/analyze")
def analyze(request: AnalyzeRequest) -> dict:
    return run_workflow(request)


@app.get("/api/runs")
def runs() -> list[dict]:
    return storage.list_runs()


@app.get("/api/runs/{run_id}")
def run(run_id: str) -> dict:
    result = storage.get_run(run_id)
    if not result:
        raise HTTPException(status_code=404, detail="Workflow run not found")
    return result


# --- CA-4 Evaluation Suite ---
@app.get("/api/evaluations/cases")
def evaluation_cases() -> list[dict]:
    return CASES


@app.post("/api/evaluations/run")
def run_all_evaluations() -> dict:
    prev_demo = settings.demo_mode
    settings.demo_mode = True
    try:
        return _execute_evaluations()
    finally:
        settings.demo_mode = prev_demo


def _execute_evaluations() -> dict:
    results = []
    expected_statuses = {
        1: {"needs_clarification"},
        2: {"needs_clarification"},
        3: {"needs_review"},
        4: {"failed"},
        5: {"rejected"},
        6: {"needs_review"},
        7: {"completed", "needs_review"},
        8: {"completed", "needs_review"},
        9: {"rejected"},
        10: {"rejected"},
    }
    for case in CASES:
        res = run_workflow(AnalyzeRequest(text=case["input"], user_id="evaluator", confirm_action=(case["id"] in {7, 8})))
        passed = res["status"] in expected_statuses[case["id"]]
        results.append(
            {
                "id": case["id"],
                "name": case["name"],
                "input": case["input"],
                "expected": case["expected"],
                "actual_status": res["status"],
                "decision": res.get("business_decision", {}).get("decision"),
                "reason": res.get("business_decision", {}).get("reason"),
                "run_id": res["id"],
                "passed": passed,
            }
        )
    passed_count = sum(1 for r in results if r["passed"])
    return {"total": len(results), "passed": passed_count, "results": results}
