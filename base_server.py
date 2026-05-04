"""通用异步子代理服务端框架。

封装了 Agent Protocol 服务所需的全部公共基础设施（数据库、线程/运行管理、
FastAPI 路由、后台执行），使新建子代理时只需提供提示词、工具列表等配置即可。

典型用法::

"""

from __future__ import annotations

import asyncio
import json
import sqlite3
import uuid
from contextlib import asynccontextmanager, suppress
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, TypeAlias
from fastapi import FastAPI, HTTPException, Request
from langchain_core.messages import HumanMessage


# ---------------------------------------------------------------------------
# 应用状态容器
# ---------------------------------------------------------------------------


@dataclass
class _AppState:
    """每个 FastAPI 应用独立持有的运行时状态。"""

    db: sqlite3.Connection = field(
        default_factory=lambda: sqlite3.connect(":memory:", check_same_thread=False)
    )
    run_tasks: dict[str, asyncio.Task[None]] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.db.row_factory = sqlite3.Row

    def close(self) -> None:
        self.db.close()


# ---------------------------------------------------------------------------
# 数据库层
# ---------------------------------------------------------------------------


def _utc_now() -> str:
    return datetime.now(UTC).isoformat()


ThreadRecord: TypeAlias = dict[str, Any]
RunRecord: TypeAlias = dict[str, Any]


def _commit(state: _AppState) -> None:
    state.db.commit()


def _execute(
    state: _AppState,
    sql: str,
    parameters: tuple[Any, ...] = (),
) -> sqlite3.Cursor:
    return state.db.execute(sql, parameters)


def _init_db(state: _AppState) -> None:
    state.db.executescript(
        """
        CREATE TABLE IF NOT EXISTS threads (
            thread_id TEXT PRIMARY KEY,
            created_at TEXT NOT NULL,
            messages TEXT NOT NULL DEFAULT '[]',
            values_ TEXT NOT NULL DEFAULT '{}'
        );

        CREATE TABLE IF NOT EXISTS runs (
            run_id TEXT PRIMARY KEY,
            thread_id TEXT NOT NULL REFERENCES threads(thread_id),
            assistant_id TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending',
            created_at TEXT NOT NULL,
            error TEXT
        );
        """
    )
    _commit(state)


def _get_thread(state: _AppState, thread_id: str) -> ThreadRecord | None:
    row = _execute(
        state,
        "SELECT thread_id, created_at, messages, values_ FROM threads WHERE thread_id = ?",
        (thread_id,),
    ).fetchone()
    if row is None:
        return None
    return {
        "thread_id": row["thread_id"],
        "created_at": row["created_at"],
        "messages": json.loads(row["messages"]),
        "values": json.loads(row["values_"]),
    }


def _get_run(state: _AppState, run_id: str) -> RunRecord | None:
    row = _execute(
        state,
        "SELECT run_id, thread_id, assistant_id, status, created_at, error FROM runs WHERE run_id = ?",
        (run_id,),
    ).fetchone()
    return dict(row) if row is not None else None


def _append_thread_message(
    state: _AppState, thread_id: str, role: str, content: str
) -> None:
    row = _execute(
        state,
        "SELECT messages FROM threads WHERE thread_id = ?",
        (thread_id,),
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="线程不存在")

    messages = json.loads(row["messages"])
    messages.append({"role": role, "content": content})

    _execute(
        state,
        "UPDATE threads SET messages = ? WHERE thread_id = ?",
        (json.dumps(messages, ensure_ascii=False), thread_id),
    )
    _commit(state)


def _set_thread_values(
    state: _AppState, thread_id: str, messages: list[dict[str, str]]
) -> None:
    serialized = json.dumps(messages, ensure_ascii=False)
    _execute(
        state,
        "UPDATE threads SET messages = ?, values_ = ? WHERE thread_id = ?",
        (serialized, json.dumps({"messages": messages}, ensure_ascii=False), thread_id),
    )
    _commit(state)


def _set_run_status(
    state: _AppState,
    run_id: str,
    status: str,
    *,
    error: str | None = None,
) -> None:
    _execute(
        state,
        "UPDATE runs SET status = ?, error = ? WHERE run_id = ?",
        (status, error, run_id),
    )
    _commit(state)


def _require_thread(state: _AppState, thread_id: str) -> ThreadRecord:
    thread = _get_thread(state, thread_id)
    if thread is None:
        raise HTTPException(status_code=404, detail="线程不存在")
    return thread


def _require_run(state: _AppState, thread_id: str, run_id: str) -> RunRecord:
    run = _get_run(state, run_id)
    if run is None or run["thread_id"] != thread_id:
        raise HTTPException(status_code=404, detail="运行任务不存在")
    return run


def _extract_user_message(body: dict[str, Any]) -> str:
    messages = (body.get("input") or {}).get("messages") or []
    for message in messages:
        if message.get("role") == "user" and (content := message.get("content")):
            return str(content)
    raise HTTPException(status_code=400, detail="缺少用户输入内容")


# ---------------------------------------------------------------------------
# 后台执行与取消
# ---------------------------------------------------------------------------


def _cancel_background_run(state: _AppState, run_id: str) -> None:
    task = state.run_tasks.pop(run_id, None)
    if task is not None and not task.done():
        task.cancel()


def _cancel_running_runs(state: _AppState, thread_id: str) -> None:
    rows = _execute(
        state,
        "SELECT run_id FROM runs WHERE thread_id = ? AND status = 'running'",
        (thread_id,),
    ).fetchall()

    for row in rows:
        run_id = row["run_id"]
        _cancel_background_run(state, run_id)
        _execute(
            state,
            "UPDATE runs SET status = 'cancelled', error = NULL WHERE run_id = ?",
            (run_id,),
        )

    _execute(
        state,
        "UPDATE threads SET values_ = '{}' WHERE thread_id = ?",
        (thread_id,),
    )
    _commit(state)


async def _execute_run(
    state: _AppState,
    agent: Any,
    run_id: str,
    thread_id: str,
    user_message: str,
) -> None:
    _set_run_status(state, run_id, "running")

    try:
        result = await agent.ainvoke({"messages": [HumanMessage(user_message)]})
        last_message = result["messages"][-1]
        output = (
            last_message.content
            if isinstance(last_message.content, str)
            else json.dumps(last_message.content, ensure_ascii=False)
        )

        thread = _require_thread(state, thread_id)
        messages = thread["messages"]
        messages.append({"role": "assistant", "content": output})
        _set_thread_values(state, thread_id, messages)

        _set_run_status(state, run_id, "success")
    except asyncio.CancelledError:
        _set_run_status(state, run_id, "cancelled")
        raise
    except Exception as exc:  # noqa: BLE001
        _set_run_status(state, run_id, "error", error=str(exc))
    finally:
        state.run_tasks.pop(run_id, None)


# ---------------------------------------------------------------------------
# 核心工厂函数
# ---------------------------------------------------------------------------


def create_agent_app(
    *,
    title: str,
    description: str,
    agent: Any,
    assistant_id: str,
) -> FastAPI:
    """创建一个完整的 Agent Protocol FastAPI 应用。

    Args:
        title: FastAPI 应用标题。
        description: FastAPI 应用描述。
        system_prompt: 代理的系统提示词。
        tools: 代理可使用的工具列表。
        assistant_id: 代理的默认 assistant_id（如 "researcher"、"summarizer"）。

    Returns:
        配置好路由和生命周期的 FastAPI 应用实例。
    """
    state = _AppState()

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        _init_db(state)
        try:
            yield
        finally:
            for run_id in list(state.run_tasks):
                _cancel_background_run(state, run_id)
            for task in tuple(state.run_tasks.values()):
                with suppress(asyncio.CancelledError):
                    await task
            state.close()

    app = FastAPI(title=title, description=description, lifespan=lifespan)

    # ----- 路由 -----

    @app.get("/ok")
    async def health() -> dict[str, bool]:
        return {"ok": True}

    @app.post("/threads")
    async def create_thread() -> dict[str, Any]:
        thread_id = str(uuid.uuid4())
        created_at = _utc_now()

        _execute(
            state,
            "INSERT INTO threads (thread_id, created_at) VALUES (?, ?)",
            (thread_id, created_at),
        )
        _commit(state)

        return {
            "thread_id": thread_id,
            "created_at": created_at,
            "messages": [],
            "values": {},
        }

    @app.post("/threads/{thread_id}/runs")
    async def create_run(thread_id: str, request: Request) -> dict[str, Any]:
        _require_thread(state, thread_id)

        body = await request.json()
        if body.get("multitask_strategy") == "interrupt":
            _cancel_running_runs(state, thread_id)

        user_message = _extract_user_message(body)

        _append_thread_message(state, thread_id, "user", user_message)

        run_id = str(uuid.uuid4())
        created_at = _utc_now()
        aid = body.get("assistant_id") or assistant_id

        _execute(
            state,
            "INSERT INTO runs (run_id, thread_id, assistant_id, created_at) VALUES (?, ?, ?, ?)",
            (run_id, thread_id, aid, created_at),
        )
        _commit(state)

        state.run_tasks[run_id] = asyncio.create_task(
            _execute_run(state, agent, run_id, thread_id, user_message)
        )

        return {
            "run_id": run_id,
            "thread_id": thread_id,
            "assistant_id": aid,
            "status": "pending",
            "created_at": created_at,
            "error": None,
        }

    @app.get("/threads/{thread_id}/runs/{run_id}")
    async def get_run(thread_id: str, run_id: str) -> dict[str, Any]:
        return _require_run(state, thread_id, run_id)

    @app.get("/threads/{thread_id}")
    async def get_thread(thread_id: str) -> dict[str, Any]:
        return _require_thread(state, thread_id)

    @app.post("/threads/{thread_id}/runs/{run_id}/cancel")
    async def cancel_run(thread_id: str, run_id: str) -> dict[str, Any]:
        _require_run(state, thread_id, run_id)

        _cancel_background_run(state, run_id)
        _set_run_status(state, run_id, "cancelled")
        return _require_run(state, thread_id, run_id)

    return app
