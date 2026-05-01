import asyncio
import webbrowser

import uvicorn

from app.server import app


async def main() -> None:
    config = uvicorn.Config(app, host="127.0.0.1", port=8002, reload=True)
    server = uvicorn.Server(config)
    webbrowser.open("http://127.0.0.1:8002")
    await server.serve()


if __name__ == "__main__":
    asyncio.run(main())
