from pydantic import BaseModel, Field
from typing import List, Optional


class TokenizeRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=5000,
                      description="Tamil text to tokenize")
    apply_sandhi: bool = Field(True, description="Apply sandhi normalization rules")

    model_config = {"json_schema_extra": {
        "example": {"text": "அவன் பள்ளிக்கு செல்கிறான்", "apply_sandhi": True}
    }}


class BatchTokenizeRequest(BaseModel):
    texts: List[str] = Field(..., min_length=1, max_length=100,
                             description="List of Tamil texts (max 100)")
    apply_sandhi: bool = Field(True)


class TokenOut(BaseModel):
    surface:   str
    start:     int
    end:       int
    tag:       str
    sandhi:    bool
    morphemes: List[str]


class TokenizeResponse(BaseModel):
    tokens:        List[TokenOut]
    original:      str
    sandhi_count:  int
    elapsed_ms:    float
    word_count:    int
    unique_tokens: int
    oov_count:     int


class BatchTokenizeResponse(BaseModel):
    results:       List[TokenizeResponse]
    total_elapsed_ms: float
    total_words:   int


class StatsResponse(BaseModel):
    total_requests:  int
    total_words_processed: int
    avg_latency_ms:  float
    uptime_seconds:  float


class HealthResponse(BaseModel):
    status: str
    version: str
