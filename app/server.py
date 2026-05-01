from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.routes import router
from app.web import STATIC_DIR

app = FastAPI(title="Deep Agent Web UI", version="0.2.0")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
app.include_router(router)
