from pathlib import Path
import json
from typing import Any

from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, HTMLResponse

from app.agent_runtime import normalize_thread_id, stream_agent_updates
from app.web import OUTPUT_DIR, load_html_page

router = APIRouter()


def resolve_output_file(file_path: str) -> Path:
    relative_path = Path(str(file_path or "").strip())
    candidate = (OUTPUT_DIR / relative_path).resolve()
    output_root = OUTPUT_DIR.resolve()

    try:
        candidate.relative_to(output_root)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="file not found") from exc

    if not candidate.is_file():
        raise HTTPException(status_code=404, detail="file not found")

    return candidate


@router.get("/", response_class=HTMLResponse)
async def home() -> str:
    return load_html_page()


@router.get("/files/{file_path:path}")
async def download_output_file(file_path: str) -> FileResponse:
    file_on_disk = resolve_output_file(file_path)
    return FileResponse(path=file_on_disk, filename=file_on_disk.name)


@router.websocket("/ws/chat")
async def chat_websocket(websocket: WebSocket) -> None:
    await websocket.accept()

    try:
        while True:
            raw_payload = await websocket.receive_text()
            try:
                data = json.loads(raw_payload)
            except json.JSONDecodeError:
                await websocket.send_json(
                    {"type": "error", "error": "invalid JSON payload"}
                )
                continue

            query = str(data.get("query", "")).strip()
            if not query:
                await websocket.send_json(
                    {"type": "error", "error": "query is required"}
                )
                continue

            thread_id = normalize_thread_id(data.get("thread_id", ""))

            try:
                await stream_agent_updates(websocket, query, thread_id)
            except Exception as exc:
                await websocket.send_json(
                    {"type": "error", "error": f"agent failed: {exc}"}
                )
    except WebSocketDisconnect:
        return
