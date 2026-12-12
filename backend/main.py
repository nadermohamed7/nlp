"""Local Phase 4 API. Start from project root: python -m uvicorn backend.main:app."""
from contextlib import asynccontextmanager
import logging
from typing import Any, Literal

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, field_validator
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException as StarletteHTTPException

from .api_runtime import RagRuntime
from .rag.config import Config

logger = logging.getLogger(__name__)
VITE_ORIGIN = "http://localhost:3000"
MAX_QUESTION_LENGTH = 2000
Language = Literal["ar-EG", "ar-MSA", "en"]
ReplyLanguage = Literal["auto", "ar-EG", "ar-MSA", "en"]
Status = Literal["smalltalk", "answered", "partial", "clarification", "unsupported", "unavailable"]
DEMO_NOTICE = "عرض خيالي غير مرتبط بشركة حقيقية؛ لا توجد مدفوعات أو خدمة دعم فعلية."


class ContextTurn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    policy_ids: list[str] = Field(default_factory=list, max_length=8)
    fact_ids: list[str] = Field(default_factory=list, max_length=8)

    @field_validator('policy_ids', 'fact_ids')
    @classmethod
    def bounded_ids(cls, value):
        if any(len(i) > 100 for i in value):
            raise ValueError('reference IDs must be at most 100 characters')
        return value


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question: str = Field(strict=True, min_length=1, max_length=MAX_QUESTION_LENGTH)
    reply_language: ReplyLanguage = "auto"
    context: list[ContextTurn] = Field(default_factory=list, max_length=4)

    @field_validator("question")
    @classmethod
    def not_blank(cls, value):
        if not value.strip():
            raise ValueError("question must contain non-whitespace text")
        return value  # Preserve the original text; the RAG layer normalizes retrieval copies.


class Source(BaseModel):
    id: str
    source: dict[str, Any]


class ChatResponse(BaseModel):
    answer: str
    abstained: bool
    reason: str
    sources: list[Source]
    retrieved_ids: list[str]
    fact_ids: list[str]
    status: Status
    partial: bool
    missing: list[str]
    language: Language
    detected_language: str
    dir: Literal["rtl", "ltr"]
    mock: Literal[True]
    data_kind: Literal["fictional_demo"]
    company_name: str
    notice: str


def create_app(config=None, *, runtime_factory=RagRuntime):
    @asynccontextmanager
    async def lifespan(app):
        app.state.pipeline = runtime_factory(config or Config.from_env())
        await run_in_threadpool(app.state.pipeline.initialize)
        yield

    app = FastAPI(title="Fictional Food Delivery Demo API", version="0.2.0",
                  description="Local academic demo only; no real orders, payments, refunds, or support service.",
                  lifespan=lifespan)
    app.add_middleware(CORSMiddleware, allow_origins=[VITE_ORIGIN], allow_credentials=False,
                       allow_methods=["GET", "POST"], allow_headers=["Content-Type"],
                       expose_headers=["X-Demo-Notice", "X-Data-Kind"])

    @app.middleware("http")
    async def fictional_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Demo-Notice"] = "Fictional academic demo; not a real company."
        response.headers["X-Data-Kind"] = "fictional_demo"
        return response

    def error_body(request, detail, **extra):
        runtime = getattr(request.app.state, "pipeline", None)
        language = "ar-EG"
        notice = runtime.corpus.notice(language) if runtime else DEMO_NOTICE
        return {"detail": detail, "mock": True, "data_kind": "fictional_demo",
                "notice": notice, "language": language, "dir": "rtl", **extra}

    @app.exception_handler(RequestValidationError)
    async def invalid_request(request: Request, exc: RequestValidationError):
        errors = [{"location": list(e["loc"]), "message": e["msg"], "type": e["type"]} for e in exc.errors()]
        return JSONResponse(status_code=422, content=error_body(
            request, f"Send JSON with a question string of 1–{MAX_QUESTION_LENGTH} characters and an optional reply_language of auto, ar-EG, ar-MSA or en.",
            errors=errors))

    @app.exception_handler(StarletteHTTPException)
    async def http_error(request: Request, exc: StarletteHTTPException):
        return JSONResponse(status_code=exc.status_code, content=error_body(request, exc.detail), headers=exc.headers)

    @app.exception_handler(Exception)
    async def unexpected_error(request: Request, exc: Exception):
        logger.error("Unexpected API failure (%s)", type(exc).__name__)
        return JSONResponse(status_code=500, content=error_body(request, "Unexpected local API error; inspect the server log."))

    @app.get("/api/health")
    @app.get("/health")
    def health(request: Request):
        return request.app.state.pipeline.health()

    @app.post("/api/chat", response_model=ChatResponse)
    def chat(body: ChatRequest, request: Request):
        from .rag.routing import validate_context
        pipeline = request.app.state.pipeline
        context = [turn.model_dump() for turn in body.context]
        try:
            validate_context(context, pipeline.catalog)
        except ValueError:
            raise StarletteHTTPException(status_code=422, detail='Invalid active-corpus context references')
        if context:
            return pipeline.chat(body.question, body.reply_language, context=context)
        return pipeline.chat(body.question, body.reply_language)

    return app


app = create_app()
