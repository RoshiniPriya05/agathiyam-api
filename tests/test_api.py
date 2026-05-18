"""
Tests for Agathiyam Tokenizer API.
Run with: pytest tests/ -v
"""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.tokenizer import tokenize, batch_tokenize

client = TestClient(app)


# ---------------------------------------------------------------------------
# Unit tests — tokenizer core
# ---------------------------------------------------------------------------

class TestTokenizerCore:

    def test_basic_tamil_tokenization(self):
        result = tokenize("அவன் பள்ளிக்கு செல்கிறான்")
        assert result.word_count >= 2
        assert len(result.tokens) > 0

    def test_all_tokens_have_surfaces(self):
        result = tokenize("தமிழ் மொழி")
        for tok in result.tokens:
            assert tok.surface, "Token surface must not be empty"

    def test_token_offsets_are_correct(self):
        text = "தமிழ் மொழி"
        result = tokenize(text)
        for tok in result.tokens:
            assert text[tok.start:tok.end] == tok.surface, (
                f"Offset mismatch for token '{tok.surface}'"
            )

    def test_punct_tagged_correctly(self):
        result = tokenize("அவன், அவள்.")
        punct_tags = [t.tag for t in result.tokens if t.surface in ",."]
        assert all(tag == "PUNCT" for tag in punct_tags)

    def test_number_tagged_correctly(self):
        result = tokenize("அவன் 42 பேர்")
        num_tokens = [t for t in result.tokens if t.tag == "NUM"]
        assert len(num_tokens) == 1
        assert num_tokens[0].surface == "42"

    def test_sandhi_disabled(self):
        result = tokenize("தமிழ் மொழி", apply_sandhi=False)
        assert result.sandhi_count == 0

    def test_unique_token_count(self):
        result = tokenize("தமிழ் தமிழ் மொழி")
        assert result.unique_tokens == 2   # தமிழ் appears twice

    def test_elapsed_ms_is_positive(self):
        result = tokenize("அவன் பள்ளிக்கு")
        assert result.elapsed_ms > 0

    def test_empty_word_count_for_punct_only(self):
        result = tokenize("., !")
        assert result.word_count == 0

    def test_batch_tokenize_length(self):
        texts = ["தமிழ் மொழி", "அவன் வந்தான்", "மழை பெய்கிறது"]
        results = batch_tokenize(texts)
        assert len(results) == 3

    def test_morpheme_split_returns_list(self):
        result = tokenize("செல்கிறான்")
        for tok in result.tokens:
            assert isinstance(tok.morphemes, list)
            assert len(tok.morphemes) >= 1


# ---------------------------------------------------------------------------
# API tests
# ---------------------------------------------------------------------------

class TestHealthEndpoint:

    def test_health_ok(self):
        r = client.get("/health")
        assert r.status_code == 200
        assert r.json()["status"] == "ok"

    def test_health_has_version(self):
        r = client.get("/health")
        assert "version" in r.json()


class TestTokenizePost:

    def test_basic_request(self):
        r = client.post("/tokenize", json={"text": "தமிழ் மொழி"})
        assert r.status_code == 200
        data = r.json()
        assert "tokens" in data
        assert data["word_count"] >= 1

    def test_response_schema_fields(self):
        r = client.post("/tokenize", json={"text": "அவன் வந்தான்"})
        data = r.json()
        required = ["tokens", "original", "sandhi_count", "elapsed_ms",
                    "word_count", "unique_tokens", "oov_count"]
        for field in required:
            assert field in data, f"Missing field: {field}"

    def test_token_fields_present(self):
        r = client.post("/tokenize", json={"text": "தமிழ்"})
        tok = r.json()["tokens"][0]
        for field in ["surface", "start", "end", "tag", "sandhi", "morphemes"]:
            assert field in tok

    def test_empty_text_rejected(self):
        r = client.post("/tokenize", json={"text": ""})
        assert r.status_code == 422

    def test_text_too_long_rejected(self):
        r = client.post("/tokenize", json={"text": "அ" * 5001})
        assert r.status_code == 422

    def test_sandhi_false(self):
        r = client.post("/tokenize", json={"text": "தமிழ் மொழி", "apply_sandhi": False})
        assert r.json()["sandhi_count"] == 0

    def test_original_preserved(self):
        text = "அவன் பள்ளிக்கு"
        r = client.post("/tokenize", json={"text": text})
        assert r.json()["original"] == text


class TestTokenizeGet:

    def test_get_endpoint(self):
        r = client.get("/tokenize", params={"text": "தமிழ்"})
        assert r.status_code == 200
        assert r.json()["word_count"] >= 1


class TestBatchEndpoint:

    def test_batch_basic(self):
        r = client.post("/tokenize/batch", json={
            "texts": ["தமிழ் மொழி", "அவன் வந்தான்"]
        })
        assert r.status_code == 200
        data = r.json()
        assert len(data["results"]) == 2

    def test_batch_total_words(self):
        r = client.post("/tokenize/batch", json={
            "texts": ["தமிழ் மொழி", "மழை பெய்கிறது"]
        })
        assert r.json()["total_words"] >= 2

    def test_batch_over_limit(self):
        r = client.post("/tokenize/batch", json={
            "texts": ["தமிழ்"] * 101
        })
        assert r.status_code in (400, 422)   # Pydantic (422) or app guard (400)

    def test_batch_elapsed_present(self):
        r = client.post("/tokenize/batch", json={"texts": ["அவன்"]})
        assert "total_elapsed_ms" in r.json()


class TestStatsEndpoint:

    def test_stats_after_request(self):
        client.post("/tokenize", json={"text": "தமிழ்"})
        r = client.get("/stats")
        assert r.status_code == 200
        data = r.json()
        assert data["total_requests"] >= 1
        assert data["uptime_seconds"] >= 0
