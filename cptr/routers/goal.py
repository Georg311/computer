"""Goal management API endpoints."""

from __future__ import annotations

import logging
import uuid
from datetime import datetime
from pathlib import Path
from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import BaseModel

from cptr.utils.config import AuthResult, check_access
from cptr.utils.goals import (
    ConflictError,
    GoalRecord,
    GoalStatus,
    GoalStateManager,
    Task,
    TaskStatus,
    GoalLedger,
    GoalBudgetManager,
    GoalRecoveryManager,
    GoalAutoContinueManager,
    GoalScheduler,
    audit_goal,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/goal", tags=["goal"])
COOKIE_NAME = "cptr_session"


def _get_auth(request: Request) -> AuthResult:
    token = request.cookies.get(COOKIE_NAME)
    client_host = request.client.host if request.client else "127.0.0.1"
    auth = check_access(client_host=client_host, jwt_token=token)
    if not auth or not auth.user_id:
        raise HTTPException(status_code=401, detail="authentication required")
    return auth


def _get_user(request: Request) -> str:
    return _get_auth(request).user_id or ""


class GoalCreateRequest(BaseModel):
    description: str  # User's goal description


class TaskCompleteRequest(BaseModel):
    task_id: str
    evidence: str = ""


class TaskCreateRequest(BaseModel):
    goal_id: str | None = None  # If not provided, uses focused goal
    title: str
    description: str = ""


class GoalTweakRequest(BaseModel):
    objective: str | None = None
    token_budget: int | None = None
    sisyphus_mode: bool | None = None
    verification_contract: str | None = None


class RefreshRequest(BaseModel):
    clear_pool: bool = True
    clear_ledger_cache: bool = True


class RepairRequest(BaseModel):
    confirm: bool = False


# ── Core Goal Endpoints ────────────────────────────────────────


def _generate_tasks_sync(objective: str) -> list[dict]:
    """Generate 3-5 tasks from a goal objective using simple parsing.

    Splits the objective into keyword-based tasks and returns them as dicts
    with title and description fields suitable for Task creation.
    """
    # Simple keyword extraction to create actionable tasks
    words = objective.lower().split()
    keywords = [w for w in words if len(w) > 3 and w not in ("this", "that", "with", "from", "have", "will", "been", "been")]

    if not keywords:
        keywords = ["complete", "verify", "document"]

    # Create structured tasks based on objective
    tasks = [
        {
            "title": f"Plan and scope the objective",
            "description": f"Break down the objective '{objective}' into specific, actionable steps with clear success criteria.",
        },
        {
            "title": f"Implement core functionality",
            "description": f"Execute the primary work needed to achieve '{objective}'.",
        },
        {
            "title": f"Review and validate results",
            "description": f"Verify that '{objective}' has been completed successfully and meets all requirements.",
        },
    ]

    # Add a documentation/summary task if the objective is complex
    if len(keywords) > 5:
        tasks.append(
            {
                "title": f"Document and summarize outcomes",
                "description": f"Create a summary of what was accomplished for '{objective}' and note any follow-up actions.",
            }
        )

    # Add a verification step for longer objectives
    if len(keywords) > 8:
        tasks.append(
            {
                "title": f"Final quality check",
                "description": f"Perform a final review to ensure '{objective}' is fully complete and ready for handoff.",
            }
        )

    return tasks


@router.post("/create")
async def create_goal(request: Request, body: GoalCreateRequest):
    """POST /api/goal/create — Create a new goal from user description."""
    _get_user(request)

    state = GoalStateManager()
    state.load_all_active_goals()
    focused = state.get_focused_goal()
    if focused and focused.status == GoalStatus.ACTIVE:
        raise HTTPException(status_code=409, detail="A goal is already in progress")

    goal_id = str(uuid.uuid4())
    draft = GoalRecord(
        id=goal_id,
        objective=body.description.strip(),
        user_id=_get_user(request),
        status=GoalStatus.ACTIVE,
        auto_continue=False,
        sisyphus_mode=False,
    )

    try:
        state.persistence.save_goal_locked(draft)
    except ConflictError as e:
        raise HTTPException(status_code=409, detail=e.message)

    # Generate tasks synchronously and save
    tasks = _generate_tasks_sync(draft.objective)
    task_list = []
    for i, task_data in enumerate(tasks):
        task_id = str(uuid.uuid4())
        task = Task(
            id=task_id,
            title=task_data["title"],
            description=task_data.get("description", ""),
            status=TaskStatus.PENDING,
        )
        task_list.append(task)

    draft.task_list = task_list
    if task_list:
        draft.current_task_id = task_list[0].id
    draft.updated_at = datetime.now().isoformat()

    # Save updated goal with tasks
    try:
        state.persistence.save_goal_locked(draft)
    except ConflictError as e:
        raise HTTPException(status_code=409, detail=e.message)

    # Set this as the focused goal
    state.focused_goal_id = goal_id
    import cptr.utils.goals as _m
    _m._snapshot_focused = goal_id
    _m._unfocus_explicit = False
    state.save_all_goals()
    try:
        state.ledger.append(goal_id, "goal_created", {"objective": draft.objective})
    except Exception as e:
        logger.warning("Failed to log goal_created for %s: %s", goal_id, e)

    return {"goal_id": goal_id, "status": "active", "objective": body.description, "task_count": len(task_list)}


@router.post("/confirm")
async def confirm_goal(request: Request):
    """POST /api/goal/confirm — Confirm draft and request task plan."""
    _get_user(request)

    state = GoalStateManager()
    state.load_all_active_goals()
    goal = state.get_focused_goal()
    if not goal:
        raise HTTPException(status_code=404, detail="No active goal")

    goal.auto_continue = True
    goal.updated_at = datetime.now().isoformat()
    try:
        state.persistence.save_goal_locked(goal)
    except ConflictError as e:
        raise HTTPException(status_code=409, detail=e.message)

    return {
        "status": "confirmed",
        "message": "Generating task plan...",
    }


@router.get("/active")
async def get_active_goal(request: Request):
    """GET /api/goal/active — Get the currently focused goal (for Dashboard)."""
    _get_user(request)

    state = GoalStateManager()
    state.load_all_active_goals()
    goal = state.get_focused_goal()
    if not goal:
        raise HTTPException(status_code=404, detail="No active goal")

    return {
        "id": goal.id,
        "objective": goal.objective,
        "status": goal.status.value,
        "current_task_id": goal.current_task_id,
        "task_list": [
            {
                "id": t.id,
                "title": t.title,
                "status": t.status.value,
                "evidence": t.evidence or "",
            }
            for t in goal.task_list
        ],
    }


@router.post("/pause")
async def pause_goal(request: Request):
    """POST /api/goal/pause — Pause the focused goal."""
    _get_user(request)

    state = GoalStateManager()
    state.load_all_active_goals()
    if not state.get_focused_goal():
        raise HTTPException(status_code=404, detail="No active goal")

    goal = state.goals_by_id[state.focused_goal_id]
    old_status = goal.status.value
    goal.status = GoalStatus.PAUSED
    goal.pause_reason = "User paused"
    goal.updated_at = datetime.now().isoformat()
    try:
        state.persistence.save_goal_locked(goal, ledger=state.ledger)
    except ConflictError as e:
        raise HTTPException(status_code=409, detail=e.message)

    # T2: Log status transition event (save_goal_locked only writes revision_bumped)
    if old_status == "active" and goal.status.value == "paused":
        try:
            state.ledger.append(goal.id, "goal_paused", {"reason": goal.pause_reason})
        except Exception as e:
            logger.warning("Failed to log goal_paused for %s: %s", goal.id, e)

    return {"ok": True, "status": "paused"}


@router.post("/resume")
async def resume_goal(request: Request):
    """POST /api/goal/resume — Resume the focused goal (manual continuation)."""
    _get_user(request)

    state = GoalStateManager()
    state.load_all_active_goals()
    if not state.get_focused_goal():
        raise HTTPException(status_code=404, detail="No active goal")

    goal = state.goals_by_id[state.focused_goal_id]
    old_status = goal.status.value
    goal.status = GoalStatus.ACTIVE
    goal.pause_reason = None
    goal.updated_at = datetime.now().isoformat()
    try:
        state.persistence.save_goal_locked(goal, ledger=state.ledger)
    except ConflictError as e:
        raise HTTPException(status_code=409, detail=e.message)

    # T2: Log status transition event (save_goal_locked only writes revision_bumped)
    if old_status == "paused" and goal.status.value == "active":
        try:
            state.ledger.append(goal.id, "goal_resumed", {})
        except Exception as e:
            logger.warning("Failed to log goal_resumed for %s: %s", goal.id, e)

    pending_tasks = [t for t in goal.task_list if t.status == TaskStatus.PENDING]
    followup = f"[GOAL CONTINUATION] Goal: {goal.objective}\n"
    if pending_tasks:
        next_task = pending_tasks[0]
        followup += f"Next task: {next_task.title}"

    return {"ok": True, "status": "active", "followup": followup}


@router.post("/complete")
async def complete_goal(request: Request):
    """POST /api/goal/complete — Mark the focused goal as complete."""
    _get_user(request)

    state = GoalStateManager()
    state.load_all_active_goals()
    if not state.get_focused_goal():
        raise HTTPException(status_code=404, detail="No active goal")

    goal = state.goals_by_id[state.focused_goal_id]
    old_status = goal.status.value

    pending_tasks = [t for t in goal.task_list if t.status != TaskStatus.COMPLETE and t.status != TaskStatus.SKIPPED]
    if pending_tasks:
        raise HTTPException(status_code=409, detail=f"Cannot complete goal: {len(pending_tasks)} tasks still pending")

    goal.status = GoalStatus.COMPLETE
    goal.updated_at = datetime.now().isoformat()
    state.save_all_goals()

    # T2: Log status transition event (save_all_goals can't detect transitions per-request)
    if old_status == "active" and goal.status.value == "complete":
        try:
            state.ledger.append(goal.id, "goal_complete", {})
        except Exception as e:
            logger.warning("Failed to log goal_complete for %s: %s", goal.id, e)

    return {"ok": True, "status": "complete"}


# ── Task Endpoints ─────────────────────────────────────────────


@router.post("/task/complete")
async def complete_task_with_evidence(request: Request, body: TaskCompleteRequest):
    """POST /api/goal/task/complete — Mark a task as complete with optional evidence."""
    _get_user(request)

    state = GoalStateManager()
    state.load_all_active_goals()
    if not state.get_focused_goal():
        raise HTTPException(status_code=404, detail="No active goal")

    goal = state.goals_by_id[state.focused_goal_id]
    task = next((t for t in goal.task_list if t.id == body.task_id), None)
    if not task:
        raise HTTPException(status_code=404, detail=f"Task {body.task_id} not found")

    task.status = TaskStatus.COMPLETE
    task.completed_at = datetime.now().isoformat()
    task.evidence = body.evidence

    goal.current_task_id = GoalStateManager.find_next_pending_task(goal.task_list, body.task_id)
    goal.updated_at = datetime.now().isoformat()

    state.save_all_goals()

    # T2: Log task completion event
    try:
        state.ledger.append(goal.id, "task_completed", {"task_id": body.task_id, "title": task.title, "evidence": body.evidence})
    except Exception as e:
        logger.warning("Failed to log task_completed for goal %s: %s", goal.id, e)

    return {
        "ok": True,
        "task": task.title,
        "status": task.status.value,
        "next_task_id": goal.current_task_id,
    }


@router.post("/skip-task")
async def skip_task(request: Request, body: TaskCompleteRequest):
    """POST /api/goal/skip-task — Skip a task (mark as skipped)."""
    _get_user(request)

    state = GoalStateManager()
    state.load_all_active_goals()
    if not state.get_focused_goal():
        raise HTTPException(status_code=404, detail="No active goal")

    goal = state.goals_by_id[state.focused_goal_id]
    task = next((t for t in goal.task_list if t.id == body.task_id), None)
    if not task:
        raise HTTPException(status_code=404, detail=f"Task {body.task_id} not found")

    task.status = TaskStatus.SKIPPED
    task.skip_reason = body.evidence
    task.completed_at = datetime.now().isoformat()

    goal.current_task_id = GoalStateManager.find_next_pending_task(goal.task_list, body.task_id)
    goal.updated_at = datetime.now().isoformat()

    state.save_all_goals()

    # T2: Log task skip event
    try:
        state.ledger.append(goal.id, "task_skipped", {"task_id": body.task_id, "title": task.title, "reason": body.evidence})
    except Exception as e:
        logger.warning("Failed to log task_skipped for goal %s: %s", goal.id, e)

    return {
        "ok": True,
        "task": task.title,
        "status": task.status.value,
        "next_task_id": goal.current_task_id,
    }


@router.post("/task/create")
async def create_task(request: Request, body: TaskCreateRequest):
    """POST /api/goal/task/create — Create a new task for a goal."""
    _get_user(request)

    state = GoalStateManager()
    state.load_all_active_goals()

    if body.goal_id and body.goal_id in state.goals_by_id:
        goal = state.goals_by_id[body.goal_id]
    elif state.focused_goal_id and state.focused_goal_id in state.goals_by_id:
        goal = state.goals_by_id[state.focused_goal_id]
    else:
        raise HTTPException(status_code=404, detail="No active goal found")

    task_id = str(uuid.uuid4())
    task = Task(
        id=task_id,
        title=body.title.strip(),
        status=TaskStatus.PENDING,
    )

    goal.task_list.append(task)

    if not goal.current_task_id:
        goal.current_task_id = task_id

    goal.updated_at = datetime.now().isoformat()
    
    # T2: Log task_created event
    state.ledger.append(goal.id, "task_created", {"task_id": task_id, "title": body.title.strip()})
    
    state.save_all_goals()

    return {
        "task_id": task_id,
        "goal_id": goal.id,
        "title": body.title.strip(),
        "status": "pending",
    }


# ── Query Endpoints ────────────────────────────────────────────


@router.get("/all")
async def get_all_goals(request: Request):
    """GET /api/goal/all — Get all goals with full task lists, sorted by status/date."""
    _get_user(request)

    state = GoalStateManager()
    state.load_all_active_goals()

    priority = {GoalStatus.ACTIVE: 0, GoalStatus.PAUSED: 1, GoalStatus.BLOCKED: 2, GoalStatus.COMPLETE: 3}
    sorted_goals = sorted(state.goals_by_id.values(), key=lambda g: (priority.get(g.status, 99), g.created_at or ""))

    return {
        "goals": [
            {
                "id": g.id,
                "objective": g.objective,
                "status": g.status.value,
                "created_at": g.created_at,
                "updated_at": g.updated_at,
                "current_task_id": g.current_task_id,
                "task_list": [
                    {
                        "id": t.id,
                        "title": t.title,
                        "status": t.status.value,
                        "evidence": t.evidence or "",
                    }
                    for t in g.task_list
                ],
            }
            for g in sorted_goals
        ],
    }


@router.get("/list")
async def list_goals(request: Request):
    """GET /api/goal/list — List all active goals (not just focused)."""
    _get_user(request)

    state = GoalStateManager()
    state.load_all_active_goals()

    return {
        "goals": [
            {
                "id": g.id,
                "objective": g.objective,
                "status": g.status.value,
                "created_at": g.created_at,
                "task_count": len(g.task_list),
            }
            for g in state.goals_by_id.values()
        ],
    }


# ── pi-goal-x New Features (specific routes only) ──────────────


@router.post("/task/track-tokens")
async def track_tokens(request: Request):
    """POST /api/goal/task/track-tokens — Track token usage for budget management."""
    _get_user(request)

    state = GoalStateManager()
    state.load_all_active_goals()

    try:
        raw = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON body")

    goal_id = raw.get("goal_id", "")
    usage = int(raw.get("usage", 0)) if isinstance(raw.get("usage"), (int, float)) else 0

    if not goal_id:
        raise HTTPException(status_code=400, detail="goal_id is required")

    goal = state.goals_by_id.get(goal_id)
    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found")

    budget_mgr = GoalBudgetManager()
    exceeded = budget_mgr.track_tokens(goal, usage)
    goal.updated_at = datetime.now().isoformat()
    state.save_all_goals()

    if exceeded:
        ledger = GoalLedger(state.persistence.goal_dir)
        ledger.append(goal_id, "budget_limited", {"usage": usage, "total": goal.token_usage})

    return {
        "ok": True,
        "goal_id": goal.id,
        "token_usage": goal.token_usage,
        "token_budget": goal.token_budget,
        "remaining": budget_mgr.remaining_tokens(goal),
        "budget_exceeded": exceeded,
    }


@router.get("/auto-continue")
async def get_auto_continue(request: Request):
    """GET /api/goal/auto-continue — Check if focused goal should auto-continue.

    Returns scheduler state (next_dispatch, current_backoff) alongside the
    continuation decision. GoalScheduler manages idle backoff and dispatch timing.
    """
    _get_user(request)

    state = GoalStateManager()
    state.load_all_active_goals()

    ac_mgr = GoalAutoContinueManager(state)
    result = ac_mgr.should_continue()

    # Integrate scheduler info for the active goal
    from cptr.env import DATA_DIR
    scheduler = GoalScheduler(Path(DATA_DIR) / "goals")
    
    if result.get("auto_continue") and result.get("next_task_id"):
        goal = state.get_focused_goal()
        if goal:
            # Check if scheduler says dispatch is ready
            can_dispatch = scheduler.should_dispatch(goal.id)
            scheduler_info = scheduler.get_goal_scheduler_info(goal.id)
            
            # If dispatcher should run, record the run and generate followup
            if can_dispatch:
                scheduler.record_run(goal.id)
                result["scheduler_dispatch"] = True
                result["next_dispatch_backoff"] = scheduler_info.get("current_backoff", 30)
                
                # T2: Log scheduler dispatch event
                try:
                    state.ledger.append(goal.id, "scheduler_dispatched", {
                        "dispatch_count": scheduler_info.get("dispatch_count", 1),
                        "backoff_seconds": result["next_dispatch_backoff"],
                    })
                except Exception as e:
                    logger.warning("Failed to log scheduler_dispatched for goal %s: %s", goal.id, e)
                
                # Update followup message with backoff info
                followup_msg = scheduler.get_followup_message(goal)
                if followup_msg:
                    result["followup_message"] = followup_msg
            
            result["scheduler_state"] = {
                "dispatch_count": scheduler_info.get("dispatch_count", 0),
                "current_backoff": scheduler_info.get("current_backoff"),
                "last_dispatch": scheduler_info.get("last_dispatch"),
            }
        else:
            result["scheduler_state"] = {}
    else:
        result["scheduler_state"] = {}

    return result


@router.post("/recover")
async def recover_goals(request: Request):
    """POST /api/goal/recover — Scan and repair corrupt goal files."""
    _get_user(request)

    persistence = GoalStateManager().persistence
    manager = GoalRecoveryManager(persistence)
    result = manager.recover_all()

    return {
        "ok": True,
        "recovered": result.get("recovered", []),
        "skipped": result.get("skipped", []),
    }


# ── Legacy/Deprecated Endpoints (keep for compat) ──────────────


@router.post("/complete-task")
async def complete_task(request: Request, body: GoalCreateRequest):
    """POST /api/goal/complete-task — Mark a task as complete.

    DEPRECATED: Use POST /api/goal/task/complete instead.
    """
    _get_user(request)

    state = GoalStateManager()
    state.load_all_active_goals()
    if not state.get_focused_goal():
        raise HTTPException(status_code=404, detail="No active goal")

    task_id = getattr(body, 'task_id', None) or getattr(body, 'description', '')

    if not task_id:
        raise HTTPException(status_code=400, detail="task_id is required")

    goal = state.goals_by_id[state.focused_goal_id]
    task = next((t for t in goal.task_list if t.id == task_id), None)
    if not task:
        raise HTTPException(status_code=404, detail=f"Task {task_id} not found")

    task.status = TaskStatus.COMPLETE
    task.completed_at = datetime.now().isoformat()

    goal.current_task_id = GoalStateManager.find_next_pending_task(goal.task_list, task_id)
    goal.updated_at = datetime.now().isoformat()

    state.save_all_goals()
    return {
        "ok": True,
        "task": task.title,
        "status": task.status.value,
        "next_task_id": goal.current_task_id,
    }


@router.post("/complete-task-with-tokens")
async def complete_task_with_tokens(request: Request, body: TaskCompleteRequest):
    """POST /api/goal/complete-task — Mark task complete with token tracking.

    DEPRECATED: Use POST /api/goal/task/track-tokens after completion.
    """
    _get_user(request)

    state = GoalStateManager()
    state.load_all_active_goals()
    if not state.get_focused_goal():
        raise HTTPException(status_code=404, detail="No active goal")

    goal = state.goals_by_id[state.focused_goal_id]
    task = next((t for t in goal.task_list if t.id == body.task_id), None)
    if not task:
        raise HTTPException(status_code=404, detail=f"Task {body.task_id} not found")

    # Track tokens (simulated usage per task completion)
    token_usage = len(body.evidence or "") * 10
    budget_mgr = GoalBudgetManager()
    exceeded = budget_mgr.track_tokens(goal, token_usage)
    goal.updated_at = datetime.now().isoformat()
    state.save_all_goals()

    if exceeded:
        goal.status = GoalStatus.PAUSED
        goal.pause_reason = "Budget limit reached"
        ledger = GoalLedger(state.persistence.goal_dir)
        ledger.append(goal.id, "budget_limited", {"usage": token_usage, "total": goal.token_usage})

    task.status = TaskStatus.COMPLETE
    task.completed_at = datetime.now().isoformat()
    task.evidence = body.evidence

    goal.current_task_id = GoalStateManager.find_next_pending_task(goal.task_list, body.task_id)
    goal.updated_at = datetime.now().isoformat()

    state.save_all_goals()

    return {
        "ok": True,
        "task": task.title,
        "status": task.status.value,
        "next_task_id": goal.current_task_id,
        "token_usage": goal.token_usage,
        "budget_exceeded": exceeded,
    }


# ── Catch-All Routes (must be LAST — specific routes above) ─────


@router.get("/ledger/{goal_id}")
async def get_ledger(request: Request, goal_id: str, limit: int = Query(100)):
    """GET /api/goal/ledger/{goal_id} — Read the last N ledger entries."""
    _get_user(request)

    state = GoalStateManager()
    state.load_all_active_goals()

    if goal_id not in state.goals_by_id:
        raise HTTPException(status_code=404, detail="Goal not found")

    ledger = GoalLedger(state.persistence.goal_dir)
    entries = ledger.read_lines(goal_id, limit)

    return {
        "goal_id": goal_id,
        "entries": entries,
        "count": len(entries),
    }


@router.post("/ledger/{goal_id}")
async def append_ledger_entry(request: Request, goal_id: str):
    """POST /api/goal/ledger/{goal_id} — Append an event to the goal ledger."""
    _get_user(request)

    try:
        body = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON body")

    event_type = body.get("event", "goal_created")
    details = body.get("details", {})

    state = GoalStateManager()
    state.load_all_active_goals()

    if goal_id not in state.goals_by_id:
        raise HTTPException(status_code=404, detail="Goal not found")

    ledger = GoalLedger(state.persistence.goal_dir)
    ledger.append(goal_id, event_type, details)

    return {"ok": True, "goal_id": goal_id, "event": event_type}


@router.get("/budget/{goal_id}")
async def get_goal_budget(request: Request, goal_id: str):
    """GET /api/goal/budget/{goal_id} — Check token budget status."""
    _get_user(request)

    state = GoalStateManager()
    state.load_all_active_goals()

    if goal_id not in state.goals_by_id:
        raise HTTPException(status_code=404, detail="Goal not found")

    goal = state.goals_by_id[goal_id]
    budget_mgr = GoalBudgetManager()

    return {
        "goal_id": goal.id,
        "token_budget": goal.token_budget,
        "token_usage": goal.token_usage,
        "remaining": budget_mgr.remaining_tokens(goal),
        "budget_exceeded": budget_mgr.check_budget_exceeded(goal),
    }


@router.post("/audit/{goal_id}")
async def run_goal_audit(request: Request, goal_id: str):
    """POST /api/goal/audit/{goal_id} — Run the completion auditor for a goal."""
    _get_user(request)

    state = GoalStateManager()
    state.load_all_active_goals()

    if goal_id not in state.goals_by_id:
        raise HTTPException(status_code=404, detail="Goal not found")

    audit_result = await audit_goal(goal_id)

    return {
        "ok": True,
        **audit_result,
    }


@router.post("/focus/{goal_id}")
async def focus_goal(request: Request, goal_id: str):
    """POST /api/goal/focus/{goal_id} — Switch the focused goal to another active goal."""
    _get_user(request)

    state = GoalStateManager()
    state.load_all_active_goals()

    if goal_id not in state.goals_by_id:
        raise HTTPException(status_code=404, detail="Goal not found or archived")

    old_focused = state.focused_goal_id
    state.focused_goal_id = goal_id
    import cptr.utils.goals as _m
    _m._snapshot_focused = goal_id
    _m._unfocus_explicit = False
    goal = state.goals_by_id[goal_id]
    goal.updated_at = datetime.now().isoformat()
    state.save_all_goals()

    if old_focused and old_focused != goal_id:
        try:
            ledger = GoalLedger(state.persistence.goal_dir)
            ledger.append(old_focused, "goal_unfocused", {"new_focus": goal_id})
            ledger.append(goal_id, "goal_focused", {"from_goal": old_focused})
        except Exception as e:
            logger.warning("Failed to log focus switch in ledger: %s", e)

    return {
        "ok": True,
        "focused_goal_id": goal.id,
        "objective": goal.objective,
    }


@router.post("/unfocus/{goal_id}")
async def unfocus_goal(request: Request, goal_id: str):
    """POST /api/goal/unfocus — Unfocus the current focused goal (keeps goal active)."""
    _get_user(request)

    state = GoalStateManager()
    state.load_all_active_goals()

    if not state.focused_goal_id or state.focused_goal_id != goal_id:
        raise HTTPException(status_code=404, detail="No focused goal to unfocus")

    old_focused = state.focused_goal_id
    state.focused_goal_id = None
    import cptr.utils.goals as _m
    _m._snapshot_focused = None
    _m._unfocus_explicit = True

    try:
        ledger = GoalLedger(state.persistence.goal_dir)
        ledger.append(old_focused, "goal_unfocused", {})
    except Exception as e:
        logger.warning("Failed to log unfocus in ledger: %s", e)

    # Persist the unfocused state so future loads don't re-focus
    state.save_all_goals()

    return {"ok": True}


@router.get("/{goal_id}")
async def get_goal(request: Request, goal_id: str):
    """GET /api/goal/{goal_id} — Get a specific goal by ID."""
    _get_user(request)

    state = GoalStateManager()
    state.load_all_active_goals()

    if goal_id not in state.goals_by_id:
        raise HTTPException(status_code=404, detail="Goal not found")

    goal = state.goals_by_id[goal_id]
    return {
        "id": goal.id,
        "objective": goal.objective,
        "status": goal.status.value,
        "current_task_id": goal.current_task_id,
        "revision": goal.revision,
        "token_budget": goal.token_budget,
        "token_usage": goal.token_usage,
        "sisyphus_mode": goal.sisyphus_mode,
        "verification_contract": goal.verification_contract,
        "created_at": goal.created_at,
        "updated_at": goal.updated_at,
        "task_list": [
            {
                "id": t.id,
                "title": t.title,
                "description": t.description or "",
                "status": t.status.value,
                "evidence": t.evidence or "",
            }
            for t in goal.task_list
        ],
    }


@router.delete("/{goal_id}")
async def delete_goal(request: Request, goal_id: str):
    """DELETE /api/goal/{goal_id} — Delete a specific goal."""
    _get_user(request)

    state = GoalStateManager()
    state.load_all_active_goals()

    if goal_id not in state.goals_by_id:
        raise HTTPException(status_code=404, detail="Goal not found")

    goal = state.goals_by_id[goal_id]
    if goal.status == GoalStatus.ACTIVE and state.focused_goal_id == goal_id:
        raise HTTPException(status_code=409, detail="Cannot delete active focused goal")

    state.persistence.delete_goal(goal_id)

    return {"ok": True, "deleted": goal_id}


# ── Goal Tweak (pi-goal-x parity) ──────────────────────────────


@router.post("/{goal_id}/tweak")
async def tweak_goal(request: Request, goal_id: str, body: GoalTweakRequest):
    """POST /api/goal/{goal_id}/tweak — Revise objective / budget / mode."""
    _get_user(request)

    state = GoalStateManager()
    state.load_all_active_goals()

    if goal_id not in state.goals_by_id:
        raise HTTPException(status_code=404, detail="Goal not found")

    goal = state.goals_by_id[goal_id]

    changes = {}
    if body.objective is not None and body.objective.strip() and body.objective != goal.objective:
        changes["objective"] = body.objective.strip()
    if body.token_budget is not None and body.token_budget != goal.token_budget:
        if body.token_budget < 0:
            raise HTTPException(status_code=400, detail="token_budget must be >= 0")
        changes["token_budget"] = body.token_budget
    if body.sisyphus_mode is not None and body.sisyphus_mode != goal.sisyphus_mode:
        changes["sisyphus_mode"] = body.sisyphus_mode
    if body.verification_contract is not None and body.verification_contract != goal.verification_contract:
        changes["verification_contract"] = body.verification_contract

    if not changes:
        return {"ok": True, "message": "No changes requested", "revision": goal.revision}

    old = {k: getattr(goal, k) for k in changes}
    for k, v in changes.items():
        setattr(goal, k, v)
    goal.updated_at = datetime.now().isoformat()
    goal.revision += 1

    try:
        state.save_all_goals()
    except ConflictError as e:
        raise HTTPException(status_code=409, detail=str(e))

    state.ledger.append(goal.id, "goal_tweaked", {"changes": changes, "old": old})

    # Evict from focused snapshot so next read sees fresh state
    import cptr.utils.goals as _m
    _m._pool_cache[goal.id] = goal
    if _m._snapshot_focused == goal.id:
        try:
            _m._pool_cache[goal.id] = goal
        except Exception:
            pass

    return {"ok": True, "revision": goal.revision, "changes": changes, "objective": goal.objective, "token_budget": goal.token_budget}


# ── Refresh / Repair (pi-goal-x parity) ───────────────────────


@router.post("/refresh")
async def refresh_goal(request: Request, body: RefreshRequest):
    """POST /api/goal/refresh — Evict in-memory caches and reload pool."""
    _get_user(request)

    import cptr.utils.goals as _m
    saved_snapshot_focused = _m._snapshot_focused
    saved_unfocus_explicit = _m._unfocus_explicit
    saved_pool_copy = dict(_m._pool_cache)
    _m._pool_cache.clear()
    _m._snapshot_focused = None
    if body.clear_ledger_cache:
        try:
            from cptr.utils.goals import GoalLedger
            # ledger cache lives in persistence layer — force reload by clearing persistence cache
            persist = _m.GoalPersistence()
            persist._cache.clear() if hasattr(persist, "_cache") else None
        except Exception:
            pass

    state = GoalStateManager()
    state.load_all_active_goals()

    # Restore the focused/unfocus-explicit state if we had it — refresh only
    # clears caches, it must not forget an explicitly unfocused user.
    if saved_unfocus_explicit:
        _m._unfocus_explicit = True
        _m._snapshot_focused = None
        state.focused_goal_id = None
        _m._pool_cache.clear()
        _m._pool_cache.update(saved_pool_copy)
    elif saved_snapshot_focused:
        _m._snapshot_focused = saved_snapshot_focused
        if saved_snapshot_focused in state.goals_by_id:
            state.focused_goal_id = saved_snapshot_focused

    # Re-save pool snapshot so next cold start uses fresh state
    try:
        active_pool = {gid: g for gid, g in state.goals_by_id.items() if g.status != GoalStatus.COMPLETE}
        state.persistence.save_pool_snapshot_data(active_pool, _m._snapshot_focused)
    except Exception as e:
        logger.warning("Failed to refresh pool snapshot: %s", e)

    return {"ok": True, "goals": len(state.goals_by_id)}


@router.post("/{goal_id}/repair")
async def repair_goal(request: Request, goal_id: str, body: RepairRequest):
    """POST /api/goal/{goal_id}/repair — Repair a single corrupt goal file."""
    _get_user(request)

    if not body.confirm:
        raise HTTPException(status_code=400, detail="confirm=true required — repair overwrites files")

    persistence = GoalStateManager().persistence
    manager = GoalRecoveryManager(persistence)

    # Inspect the specific file
    filepath = persistence.goal_dir / f"goal_{goal_id}.json"
    if not filepath.exists():
        raise HTTPException(status_code=404, detail="Goal file not found")

    try:
        with open(filepath) as f:
            data = json.load(f)
        record_dict = {k: v for k, v in data.items() if k != "version"}
        goal = GoalRecord.from_dict(record_dict)
        # Valid parse — mark ok, no-op
        return {"ok": True, "goal_id": goal_id, "status": "ok", "message": "File already valid"}
    except Exception as e:
        # Repair via regex extraction
        try:
            with open(filepath, "rb") as f:
                raw = f.read().decode("utf-8", errors="replace")
            id_match = re.search(r'"id"\s*:\s*"([^"]+)"', raw)
            objective_match = re.search(r'"objective"\s*:\s*"([^"]+)"', raw)
            if not id_match or not objective_match:
                raise HTTPException(status_code=422, detail=f"Cannot extract id/objective: {e}")
            goal = GoalRecord(id=id_match.group(1), objective=objective_match.group(1))
            persistence.save_goal(goal)
            return {"ok": True, "goal_id": goal.id, "status": "repaired", "original_error": str(e)}
        except HTTPException:
            raise
        except Exception as inner:
            raise HTTPException(status_code=500, detail=f"Repair failed: {inner}")
