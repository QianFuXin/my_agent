import json
from typing import Any, AsyncGenerator, Dict
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, JSONResponse
from pydantic import BaseModel
from deepagents import create_deep_agent

agent = create_deep_agent(
    model="google_genai:gemma-4-26b-a4b-it",
    system_prompt="You are a helpful research assistant",
    subagents=[
        {
            "name": "researcher",
            "description": "Researches a topic in depth",
            "system_prompt": "You are a thorough researcher.",
        },
    ],
)


def _to_ndjson(data: Dict[str, Any]) -> str:
    return json.dumps(data, ensure_ascii=False) + "\n"


async def stream_agent_events(user_message: str) -> AsyncGenerator[str, None]:

    stream = agent.stream(
        {"messages": [{"role": "user", "content": user_message}]},
        stream_mode=["updates", "messages", "custom"],
        subgraphs=True,
        version="v2",
    )
    try:
        for chunk in stream:
            yield _to_ndjson(str(chunk))
            chunk_type = chunk.get("type")
            if chunk_type == "updates":
                if "AIMessage" in str(chunk.get("data")):
                    yield _to_ndjson(
                        {
                            "type": "result",
                            "data": str(
                                chunk.get("data")
                                .get("model")
                                .get("messages")[-1]
                                .content[-1]
                            ),
                        }
                    )
    except Exception as e:
        yield _to_ndjson(
            {
                "event": "error",
                "error": str(e),
            }
        )


app = FastAPI(title="DeepAgent Streaming API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    message: str


@app.get("/health")
async def health():
    return JSONResponse({"ok": True})


@app.post("/api/agent/stream")
async def agent_stream(req: ChatRequest):
    return StreamingResponse(
        stream_agent_events(req.message),
        media_type="application/x-ndjson",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
