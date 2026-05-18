"""
Agathiyam API — Sandhi-aware Tamil Tokenizer as a REST service.
"""

import time
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from app.tokenizer import tokenize, batch_tokenize
from app.schemas import (
    TokenizeRequest, TokenizeResponse,
    BatchTokenizeRequest, BatchTokenizeResponse,
    TokenOut, StatsResponse, HealthResponse,
)

# ---------------------------------------------------------------------------
# In-memory stats (reset on restart — good enough for demo)
# ---------------------------------------------------------------------------
_stats = {
    "total_requests": 0,
    "total_words": 0,
    "total_latency_ms": 0.0,
    "start_time": time.time(),
}

VERSION = "1.0.0"


@asynccontextmanager
async def lifespan(app: FastAPI):
    _stats["start_time"] = time.time()
    yield


app = FastAPI(
    title="Agathiyam Tokenizer API",
    description=(
        "Sandhi-aware Tamil tokenizer exposing morphophonemic segmentation "
        "via a REST interface. Built on the Agathiyam research tokenizer."
    ),
    version=VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def _result_to_response(result) -> TokenizeResponse:
    return TokenizeResponse(
        tokens=[TokenOut(**t.__dict__) for t in result.tokens],
        original=result.original,
        sandhi_count=result.sandhi_count,
        elapsed_ms=result.elapsed_ms,
        word_count=result.word_count,
        unique_tokens=result.unique_tokens,
        oov_count=result.oov_count,
    )


def _update_stats(result):
    _stats["total_requests"] += 1
    _stats["total_words"] += result.word_count
    _stats["total_latency_ms"] += result.elapsed_ms


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.get("/health", response_model=HealthResponse, tags=["meta"])
def health():
    """Liveness check."""
    return HealthResponse(status="ok", version=VERSION)


@app.get("/stats", response_model=StatsResponse, tags=["meta"])
def stats():
    """Cumulative usage statistics since last restart."""
    n = _stats["total_requests"] or 1
    return StatsResponse(
        total_requests=_stats["total_requests"],
        total_words_processed=_stats["total_words"],
        avg_latency_ms=round(_stats["total_latency_ms"] / n, 3),
        uptime_seconds=round(time.time() - _stats["start_time"], 1),
    )


@app.post("/tokenize", response_model=TokenizeResponse, tags=["tokenize"])
def tokenize_text(req: TokenizeRequest):
    """
    Tokenize a single Tamil text string.

    - Applies sandhi normalisation rules by default.
    - Returns per-token morpheme splits, tags, and character offsets.
    """
    result = tokenize(req.text, req.apply_sandhi)
    _update_stats(result)
    return _result_to_response(result)


@app.post("/tokenize/batch", response_model=BatchTokenizeResponse, tags=["tokenize"])
def tokenize_batch(req: BatchTokenizeRequest):
    """
    Tokenize up to 100 Tamil texts in one call.
    """
    if len(req.texts) > 100:
        raise HTTPException(status_code=400, detail="Max 100 texts per batch.")

    t0 = time.perf_counter()
    results = batch_tokenize(req.texts, req.apply_sandhi)
    elapsed = (time.perf_counter() - t0) * 1000

    responses = []
    total_words = 0
    for r in results:
        _update_stats(r)
        total_words += r.word_count
        responses.append(_result_to_response(r))

    return BatchTokenizeResponse(
        results=responses,
        total_elapsed_ms=round(elapsed, 3),
        total_words=total_words,
    )


@app.get("/tokenize", response_model=TokenizeResponse, tags=["tokenize"])
def tokenize_get(
    text: Annotated[str, Query(min_length=1, max_length=5000,
                               description="Tamil text to tokenize")],
    apply_sandhi: bool = True,
):
    """GET convenience endpoint — tokenize via query param."""
    result = tokenize(text, apply_sandhi)
    _update_stats(result)
    return _result_to_response(result)


# ---------------------------------------------------------------------------
# Serve frontend (index.html + static assets)
# ---------------------------------------------------------------------------
import os
if os.path.exists("frontend"):
    app.mount("/static", StaticFiles(directory="frontend/static"), name="static")

    @app.get("/", include_in_schema=False)
    def serve_ui():
        return FileResponse("frontend/index.html")
