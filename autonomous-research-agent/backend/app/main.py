"""FastAPI application. Run with: uvicorn backend.app.main:app --reload"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from backend.app.api.routes import router
from backend.app.config import get_settings, load_env_file

load_env_file()
logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
logging.getLogger("httpx2").setLevel(logging.WARNING)
logging.getLogger("httpx").setLevel(logging.WARNING)


@asynccontextmanager
async def lifespan(app: FastAPI):
    missing = get_settings().missing_keys()
    if missing:
        logging.getLogger(__name__).warning(
            "Missing in .env: %s. /health works, research requests will fail.", ", ".join(missing)
        )
    yield


app = FastAPI(title="Autonomous AI Web Research Agent", version="1.0.0", lifespan=lifespan)
app.include_router(router)
