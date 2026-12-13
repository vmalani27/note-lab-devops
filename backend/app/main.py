import logging
from typing import Any

import psycopg
from fastapi import FastAPI, HTTPException, Path, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator

from . import db
from .config import MAX_NOTE_LENGTH, MAX_NOTES_LIST

logger = logging.getLogger("notes_api")

app = FastAPI(title="notes-lab API", docs_url=None, redoc_url=None, openapi_url=None)


class NoteCreate(BaseModel):
    content: str = Field(..., min_length=1, max_length=MAX_NOTE_LENGTH)

    @field_validator("content")
    @classmethod
    def strip_and_validate(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Note content cannot be blank")
        return cleaned


def _serialize_note(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": row["id"],
        "content": row["content"],
        "created_at": row["created_at"].isoformat(),
    }


@app.exception_handler(RequestValidationError)
async def validation_error_handler(_request: Request, _exc: RequestValidationError) -> JSONResponse:
    # Return a generic message without echoing user input.
    return JSONResponse(status_code=422, content={"error": "Invalid request"})


@app.exception_handler(HTTPException)
async def http_error_handler(_request: Request, exc: HTTPException) -> JSONResponse:
    message = exc.detail if isinstance(exc.detail, str) else "Request failed"
    return JSONResponse(status_code=exc.status_code, content={"error": message})


@app.exception_handler(psycopg.Error)
async def database_error_handler(_request: Request, exc: psycopg.Error) -> JSONResponse:
    # Log only the exception class name so connection details never hit logs or responses.
    logger.error("Database operation failed: %s", type(exc).__name__)
    return JSONResponse(status_code=503, content={"error": "Database unavailable"})


@app.exception_handler(Exception)
async def unhandled_error_handler(_request: Request, exc: Exception) -> JSONResponse:
    logger.error("Unhandled server error: %s", type(exc).__name__)
    return JSONResponse(status_code=500, content={"error": "Internal server error"})


@app.get("/api/health")
def health() -> dict[str, str]:
    db.check_health()
    return {"status": "ok"}


@app.get("/api/notes")
def get_notes(limit: int = Query(default=MAX_NOTES_LIST, ge=1, le=MAX_NOTES_LIST)) -> dict[str, list[dict[str, Any]]]:
    rows = db.list_notes(limit=limit)
    return {"notes": [_serialize_note(row) for row in rows]}


@app.post("/api/notes", status_code=201)
def add_note(payload: NoteCreate) -> dict[str, dict[str, Any]]:
    row = db.create_note(payload.content)
    return {"note": _serialize_note(row)}


@app.delete("/api/notes/{note_id}")
def remove_note(note_id: int = Path(..., ge=1)) -> dict[str, bool]:
    deleted = db.delete_note(note_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Note not found")
    return {"deleted": True}
