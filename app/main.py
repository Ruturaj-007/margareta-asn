"""Starts the app: logging, error handlers, API routes and the web page."""
import logging
from pathlib import Path

from fastapi.staticfiles import StaticFiles
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.responses import FileResponse

from app.exception_handlers import register_exception_handlers
from app.routes import margaret

load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

INDEX_PAGE = Path(__file__).parent / "static" / "index.html"

app = FastAPI(title="Margaret: care communication practice", version="1.0.0")
register_exception_handlers(app)
app.include_router(margaret.router)
app.mount("/static", StaticFiles(directory=INDEX_PAGE.parent), name="static")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(INDEX_PAGE)