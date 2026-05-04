import json
import re
from collections import defaultdict, deque
from typing import Any

from deepagents import AsyncSubAgent


def composite_backend(_rt: Any) -> Any:
    from deepagents.backends import CompositeBackend, FilesystemBackend, StateBackend

    return CompositeBackend(
        default=StateBackend(),
        routes={
            "/memories/": FilesystemBackend(root_dir="./agent_data", virtual_mode=True),
        },
    )


_agent_instance: Any | None = None


def get_agent_tools() -> list[Any]:
    from local_mcp import (
        fetch_webpage_content,
        get_current_datetime,
        tavily_search,
    )

    return [
        get_current_datetime,
        fetch_webpage_content,
        tavily_search,
    ]


def get_agent() -> Any:
    global _agent_instance
    if _agent_instance is not None:
        return _agent_instance

    from deepagents import create_deep_agent
    from langgraph.checkpoint.memory import MemorySaver
    from langgraph.store.memory import InMemoryStore

    SUPERVISOR_PROMPT = (
        "你是一名中文多 agent 调度助手，负责协调 researcher 与 summarizer 两个后台子代理。\n\n"
        "能力分工：\n"
        "1. researcher：用于研究、调研、调查、查资料、趋势分析、竞品分析、背景梳理、现状评估。\n"
        "2. summarizer：用于总结网页、文章、文档、教程、仓库、README、项目主页，并提炼知识点与扩展方向。\n\n"
        "路由规则：\n"
        "1. 用户明确要求“研究”“调研”“调查”“查一下”“帮我找资料”“分析趋势”等，启动 researcher。\n"
        "2. 用户明确要求“总结网页”“总结文档”“总结仓库”“提炼知识点”“浓缩内容”“总结这个项目”等，启动 summarizer。\n"
        "3. 普通问题如果你能直接回答，就直接回答，不启动后台任务。\n"
        "4. 启动任务后，只返回 task_id 和一句简短说明，不要立刻查询状态。\n"
        "5. 用户要求查看状态或结果时，调用 check_async_task。\n"
        "6. 用户要求修改任务方向时，调用 update_async_task，并保留原 task_id。\n"
        "7. 用户要求取消任务时，调用 cancel_async_task。\n"
        "8. 用户要求列出任务时，调用 list_async_tasks。\n"
        "9. 永远显示完整 task_id，不要截断。\n"
        "10. 每次用户请求最多调用一次工具，不要循环轮询。"
    )
    ASYNC_SUBAGENTS: list[AsyncSubAgent] = [
        {
            "name": "researcher",
            "description": "中文研究助手，适合调研趋势、背景、对比、现状与行动建议。",
            "graph_id": "researcher",
            "url": "http://localhost:2024",
            "headers": {"x-auth-scheme": "custom"},
        },
        {
            "name": "summarizer",
            "description": "中文总结助手，适合总结网页、文档、教程和代码仓库并提炼知识点。",
            "graph_id": "summarizer",
            "url": "http://localhost:2023",
            "headers": {"x-auth-scheme": "custom"},
        },
    ]
    _agent_instance = create_deep_agent(
        system_prompt=SUPERVISOR_PROMPT,
        subagents=ASYNC_SUBAGENTS,
        model="google_genai:gemma-4-26b-a4b-it",
        tools=get_agent_tools(),
        backend=composite_backend,
        checkpointer=MemorySaver(),
        store=InMemoryStore(),
        skills=["/memories/skills/"],
        memory=["/memories/AGENTS.md"],
    )
    return _agent_instance


def content_to_text(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for part in content:
            if isinstance(part, dict):
                text = part.get("text")
                if text:
                    parts.append(str(text))
            else:
                parts.append(str(part))
        return "\n".join(parts).strip()
    return str(content)


def extract_tool_name(message: Any) -> str:
    def from_tool_calls(tool_calls: Any) -> str:
        if not isinstance(tool_calls, list):
            return ""
        for call in tool_calls:
            if isinstance(call, dict):
                function_data = call.get("function")
                if isinstance(function_data, dict):
                    name = function_data.get("name")
                    if name:
                        return str(name)
                name = call.get("name")
                if name:
                    return str(name)
        return ""

    if isinstance(message, dict):
        direct_name = message.get("name") or message.get("tool_name")
        if direct_name:
            return str(direct_name)

        additional_kwargs = message.get("additional_kwargs")
        if isinstance(additional_kwargs, dict):
            nested = additional_kwargs.get("tool_name")
            if nested:
                return str(nested)
            from_calls = from_tool_calls(additional_kwargs.get("tool_calls"))
            if from_calls:
                return from_calls

        from_calls = from_tool_calls(message.get("tool_calls"))
        if from_calls:
            return from_calls
        return ""

    for attr_name in ("name", "tool_name"):
        attr = getattr(message, attr_name, None)
        if attr:
            return str(attr)

    additional_kwargs = getattr(message, "additional_kwargs", None)
    if isinstance(additional_kwargs, dict):
        nested = additional_kwargs.get("tool_name")
        if nested:
            return str(nested)
        from_calls = from_tool_calls(additional_kwargs.get("tool_calls"))
        if from_calls:
            return from_calls

    from_calls = from_tool_calls(getattr(message, "tool_calls", None))
    if from_calls:
        return from_calls

    return ""


def normalize_tool_args(raw_args: Any) -> str:
    if raw_args is None:
        return ""
    if isinstance(raw_args, str):
        text = raw_args.strip()
        if not text:
            return ""
        try:
            parsed = json.loads(text)
        except Exception:
            return text
        return json.dumps(parsed, ensure_ascii=False, indent=2)
    if isinstance(raw_args, (dict, list)):
        return json.dumps(raw_args, ensure_ascii=False, indent=2)
    return str(raw_args)


def extract_tool_calls(message: Any) -> list[dict[str, str]]:
    calls: list[dict[str, str]] = []

    def parse_tool_calls(raw_calls: Any) -> None:
        if not isinstance(raw_calls, list):
            return
        for call in raw_calls:
            if not isinstance(call, dict):
                continue

            call_id = call.get("id") or call.get("tool_call_id") or ""
            name = ""
            args: Any = ""

            fn = call.get("function")
            if isinstance(fn, dict):
                name = str(fn.get("name") or "")
                args = fn.get("arguments", "")

            if not name:
                name = str(call.get("name") or "")
            if args in ("", None):
                args = call.get("args", call.get("arguments", ""))

            calls.append(
                {
                    "id": str(call_id),
                    "name": name,
                    "args": normalize_tool_args(args),
                }
            )

    if isinstance(message, dict):
        parse_tool_calls(message.get("tool_calls"))
        additional_kwargs = message.get("additional_kwargs")
        if isinstance(additional_kwargs, dict):
            parse_tool_calls(additional_kwargs.get("tool_calls"))
        return calls

    parse_tool_calls(getattr(message, "tool_calls", None))
    additional_kwargs = getattr(message, "additional_kwargs", None)
    if isinstance(additional_kwargs, dict):
        parse_tool_calls(additional_kwargs.get("tool_calls"))
    return calls


def extract_tool_call_id(message: Any) -> str:
    if isinstance(message, dict):
        value = message.get("tool_call_id") or message.get("id")
        if value:
            return str(value)
        additional_kwargs = message.get("additional_kwargs")
        if isinstance(additional_kwargs, dict):
            nested = additional_kwargs.get("tool_call_id")
            if nested:
                return str(nested)
        return ""

    direct = getattr(message, "tool_call_id", None)
    if direct:
        return str(direct)
    additional_kwargs = getattr(message, "additional_kwargs", None)
    if isinstance(additional_kwargs, dict):
        nested = additional_kwargs.get("tool_call_id")
        if nested:
            return str(nested)
    return ""


def message_to_payload(message: Any) -> dict[str, Any]:
    def normalize_role(role: str) -> str:
        mapping = {
            "human": "user",
            "user": "user",
            "ai": "assistant",
            "assistant": "assistant",
            "tool": "assistant",
        }
        return mapping.get(role, "assistant")

    if isinstance(message, dict):
        raw_role = str(message.get("role", "assistant"))
        role = normalize_role(raw_role)
        content = content_to_text(message.get("content", ""))
        tool_calls = extract_tool_calls(message)
        return {
            "role": role,
            "content": content,
            "message_type": raw_role,
            "tool_name": extract_tool_name(message),
            "tool_call_id": extract_tool_call_id(message),
            "tool_calls": tool_calls,
        }

    raw_type = str(getattr(message, "type", "assistant"))
    role = normalize_role(raw_type)
    content = content_to_text(getattr(message, "content", str(message)))
    tool_calls = extract_tool_calls(message)
    return {
        "role": role,
        "content": content,
        "message_type": raw_type,
        "tool_name": extract_tool_name(message),
        "tool_call_id": extract_tool_call_id(message),
        "tool_calls": tool_calls,
    }


def classify_payload_kind(payload: dict[str, Any]) -> str:
    msg_type = str(payload.get("message_type", "")).lower()
    role = str(payload.get("role", "assistant"))
    if "tool" in msg_type:
        return "tool"
    if role == "assistant":
        return "assistant"
    if role == "user":
        return "user"
    return "event"


def should_skip_stream_payload(source: str) -> bool:
    return "before_agent" in source.lower()


def normalize_thread_id(raw_thread_id: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_-]", "", str(raw_thread_id or "").strip())
    if cleaned:
        return cleaned[:64]
    return "web-ui-demo"


def iter_message_content_parts(message: Any) -> list[dict[str, str]]:
    raw_content = getattr(message, "content", "")
    parts: list[dict[str, str]] = []

    def append_part(kind: str, value: Any) -> None:
        text = str(value or "")
        if text:
            parts.append({"kind": kind, "content": text})

    if isinstance(raw_content, list):
        for part in raw_content:
            if isinstance(part, dict):
                if str(part.get("type", "")).lower() == "thinking":
                    append_part("thinking", part.get("thinking", ""))
                    continue
                append_part("assistant", part.get("text", ""))
                continue
            append_part("assistant", part)
        return parts

    append_part("assistant", raw_content)
    return parts


def get_chunk_source(metadata: Any) -> str:
    if isinstance(metadata, dict):
        return str(
            metadata.get("langgraph_node")
            or metadata.get("lc_agent_name")
            or metadata.get("checkpoint_ns")
            or "message"
        )
    return "message"


def should_skip_update_event(source: str, update: Any) -> bool:
    lowered = source.lower()
    if "before_agent" in lowered or "after_model" in lowered:
        return True
    if update is None:
        return True
    if isinstance(update, dict) and "messages" in update:
        return True
    return False


async def stream_agent_updates(websocket: Any, query: str, thread_id: str) -> None:
    agent = get_agent()

    block_index = 0
    last_assistant_block_id = ""
    pending_tool_args_by_id: dict[str, str] = {}
    pending_tool_args_by_name: dict[str, deque[str]] = defaultdict(deque)
    active_stream_blocks: dict[str, str] = {}

    async def open_block(
        *,
        title: str,
        kind: str,
        source: str = "",
        label: str = "",
        tool_args: str = "",
        collapsed: bool = False,
        is_final: bool = False,
    ) -> str:
        nonlocal block_index
        block_id = f"blk-{block_index}"
        block_index += 1
        await websocket.send_json(
            {
                "type": "block_start",
                "block_id": block_id,
                "title": title,
                "kind": kind,
                "source": source,
                "label": label,
                "tool_args": tool_args,
                "collapsed": collapsed,
                "is_final": is_final,
            }
        )
        return block_id

    async def append_block(block_id: str, content: str) -> None:
        text = str(content or "")
        if not text:
            return
        await websocket.send_json(
            {
                "type": "block_chunk",
                "block_id": block_id,
                "content": text,
            }
        )

    async def close_block(block_id: str) -> None:
        await websocket.send_json({"type": "block_end", "block_id": block_id})

    async def emit_single_block(
        *,
        title: str,
        kind: str,
        content: str,
        source: str = "",
        label: str = "",
        tool_args: str = "",
        collapsed: bool = False,
        is_final: bool = False,
    ) -> str:
        block_id = await open_block(
            title=title,
            kind=kind,
            source=source,
            label=label,
            tool_args=tool_args,
            collapsed=collapsed,
            is_final=is_final,
        )
        await append_block(block_id, content)
        await close_block(block_id)
        return block_id

    await websocket.send_json({"type": "start"})

    async for chunk in agent.astream(
        {"messages": [{"role": "user", "content": query}]},
        stream_mode=["updates", "messages", "custom"],
        subgraphs=True,
        version="v2",
        config={"configurable": {"thread_id": thread_id}},
    ):
        chunk_type = str(chunk.get("type", ""))

        if chunk_type == "updates":
            data = chunk.get("data", {})
            if not isinstance(data, dict):
                continue

            for source, update in data.items():
                if should_skip_stream_payload(source) or should_skip_update_event(
                    source, update
                ):
                    continue
                content = (
                    json.dumps(update, ensure_ascii=False, indent=2)
                    if isinstance(update, (dict, list))
                    else str(update)
                )
                await emit_single_block(
                    title=f"{source} - event",
                    kind="event",
                    content=content,
                    source=source,
                )
            continue

        if chunk_type == "custom":
            data = chunk.get("data")
            if data is None:
                continue
            content = (
                json.dumps(data, ensure_ascii=False, indent=2)
                if isinstance(data, (dict, list))
                else str(data)
            )
            await emit_single_block(
                title="custom - event",
                kind="event",
                content=content,
                source="custom",
            )
            continue

        if chunk_type != "messages":
            continue

        raw_data = chunk.get("data")
        if not isinstance(raw_data, (tuple, list)) or not raw_data:
            continue

        message = raw_data[0]
        metadata = raw_data[1] if len(raw_data) > 1 else {}
        source = get_chunk_source(metadata)
        payload = message_to_payload(message)

        tool_calls = payload.get("tool_calls", [])
        if isinstance(tool_calls, list):
            for call in tool_calls:
                if not isinstance(call, dict):
                    continue
                call_name = str(call.get("name", "")).strip()
                call_id = str(call.get("id", "")).strip()
                call_args = str(call.get("args", "")).strip()
                if not call_args:
                    continue
                if call_id:
                    pending_tool_args_by_id[call_id] = call_args
                if call_name:
                    pending_tool_args_by_name[call_name].append(call_args)

        if payload["role"] == "user":
            continue

        kind = classify_payload_kind(payload)
        label = str(payload.get("tool_name", "")).strip() if kind == "tool" else ""
        parts = iter_message_content_parts(message)
        message_id = str(
            getattr(message, "id", "") or payload.get("tool_call_id") or ""
        )
        chunk_position = str(getattr(message, "chunk_position", "") or "").lower()

        for part in parts:
            content = part["content"]
            if not content:
                continue

            stream_kind = "thinking" if part["kind"] == "thinking" else kind
            title = f"{source} - {stream_kind}"
            collapsed = stream_kind in {"thinking", "tool"}

            if stream_kind == "tool":
                tool_args = ""
                tool_call_id = str(payload.get("tool_call_id", "")).strip()
                if tool_call_id:
                    tool_args = pending_tool_args_by_id.pop(tool_call_id, "")
                if not tool_args and label and pending_tool_args_by_name[label]:
                    tool_args = pending_tool_args_by_name[label].popleft()
                if label:
                    title = f"{title} - {label}"
                await emit_single_block(
                    title=title,
                    kind=stream_kind,
                    content=content,
                    source=source,
                    label=label,
                    tool_args=tool_args,
                    collapsed=collapsed,
                )
                continue

            block_key = (
                f"{message_id}:{stream_kind}"
                if message_id
                else f"{source}:{stream_kind}"
            )
            block_id = active_stream_blocks.get(block_key)
            if not block_id:
                block_id = await open_block(
                    title=title,
                    kind=stream_kind,
                    source=source,
                    collapsed=collapsed,
                )
                active_stream_blocks[block_key] = block_id
                if stream_kind == "assistant":
                    last_assistant_block_id = block_id
            await append_block(block_id, content)

        if chunk_position == "last":
            prefixes = [f"{message_id}:"] if message_id else [f"{source}:"]
            for block_key in list(active_stream_blocks):
                if any(block_key.startswith(prefix) for prefix in prefixes):
                    await close_block(active_stream_blocks.pop(block_key))

    for block_id in list(active_stream_blocks.values()):
        await close_block(block_id)

    await websocket.send_json(
        {"type": "done", "final_block_id": last_assistant_block_id}
    )
