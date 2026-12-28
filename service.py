"""Synthetic readiness lab. Configuration is read once per process."""
import os

from fastapi import FastAPI
from fastapi.responses import JSONResponse

VERSION = "1.0.0"


def create_app() -> FastAPI:
    ready = os.getenv("LAB_READY", "1") == "1"
    api = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

    @api.get("/health")
    def health() -> JSONResponse:
        return JSONResponse({"status": "ok" if ready else "not_ready"},
                            status_code=200 if ready else 503)

    @api.get("/version")
    def version() -> dict[str, str]:
        return {"version": VERSION}

    return api


app = create_app()
