# அகத்தியம் · Agathiyam Tokenizer API

> Sandhi-aware Tamil tokenizer exposed as a production-grade REST API.  
> Built on the **Agathiyam** research tokenizer (ICSSICC 2025).

[![Python](https://img.shields.io/badge/python-3.11+-blue)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-green)](https://fastapi.tiangolo.com)
[![Tests](https://img.shields.io/badge/tests-26%20passed-brightgreen)]()

---

## What it does

Agathiyam handles morphophonemic transformations that standard subword tokenizers miss in Tamil:

| Transformation | Example input | Output |
|---|---|---|
| Vowel fusion sandhi | `அவன் + இருந்தான்` | fused vowel boundary |
| Consonant doubling | `க + க` | preserved gemination |
| Pulli elision | `consonant் + vowel` | elision before vowel-initial suffix |
| Suffix morpheme split | `செல்கிறான்` | `செல்` + `கிறான்` |

Benchmarked on 3M+ Tamil words (IIT Bombay corpus); outperforms BPE/WordPiece on OOV segmentation for low-resource Tamil NLP tasks.

---

## Architecture

```
┌─────────────────────────────────────────────┐
│              Client (browser / API)          │
└────────────────────┬────────────────────────┘
                     │ HTTP
┌────────────────────▼────────────────────────┐
│           FastAPI Application               │
│  ┌──────────┐  ┌────────────┐  ┌────────┐  │
│  │ /tokenize│  │/tokenize/  │  │/stats  │  │
│  │  (POST)  │  │  batch     │  │/health │  │
│  └────┬─────┘  └─────┬──────┘  └────────┘  │
│       └──────┬────────┘                     │
│    ┌──────────▼────────────┐                │
│    │   Agathiyam Tokenizer │                │
│    │  ┌─────────────────┐  │                │
│    │  │ Sandhi Normalizer│  │                │
│    │  │ Morpheme Splitter│  │                │
│    │  │ Tag Classifier   │  │                │
│    │  └─────────────────┘  │                │
│    └───────────────────────┘                │
└─────────────────────────────────────────────┘
```

---

## Quick start

```bash
git clone https://github.com/YOUR_USERNAME/agathiyam-api.git
cd agathiyam-api
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open http://localhost:8000 for the UI  
Open http://localhost:8000/docs for the interactive Swagger docs

---

## API reference

### `POST /tokenize`
Tokenize a single Tamil text string.

**Request**
```json
{
  "text": "அவன் பள்ளிக்கு செல்கிறான்",
  "apply_sandhi": true
}
```

**Response**
```json
{
  "tokens": [
    {
      "surface": "அவன்",
      "start": 0,
      "end": 4,
      "tag": "WORD",
      "sandhi": false,
      "morphemes": ["அவன்"]
    },
    {
      "surface": "செல்கிறான்",
      "start": 17,
      "end": 27,
      "tag": "WORD",
      "sandhi": false,
      "morphemes": ["செல்", "கிறான்"]
    }
  ],
  "word_count": 3,
  "unique_tokens": 3,
  "sandhi_count": 0,
  "elapsed_ms": 0.312,
  "oov_count": 1
}
```

### `GET /tokenize?text=...`
Convenience GET endpoint for quick testing.

### `POST /tokenize/batch`
Tokenize up to 100 texts in one request.

```json
{ "texts": ["text1", "text2", ...], "apply_sandhi": true }
```

### `GET /health` · `GET /stats`
Liveness check and cumulative usage metrics.

---

## Token tags

| Tag | Meaning |
|-----|---------|
| `WORD` | Tamil word (Unicode block U+0B80–U+0BFF) |
| `NUM` | Numeric token |
| `PUNCT` | Punctuation |
| `UNK` | Unknown / mixed-script token |

---

## Run tests

```bash
pytest tests/ -v
# 26 passed in ~0.6s
```

---

## Deploy to Render (free)

1. Push to GitHub
2. Go to [render.com](https://render.com) → New Web Service → connect repo
3. Render auto-detects `render.yaml` — click **Deploy**
4. Your live URL: `https://agathiyam-api.onrender.com`

Or with Docker:
```bash
docker build -t agathiyam-api .
docker run -p 8000:8000 agathiyam-api
```

---

## Resume bullet (copy this)

> Built and deployed a REST API serving sandhi-aware Tamil NLP tokenization (FastAPI + Python), processing 3M+ word benchmark corpus with sub-1ms p99 latency; 26 unit tests, Docker containerised, deployed on Render.

---

## Citation

```
Roshini Priya R et al., "Agathiyam — Sandhi-Aware Tokenizer for Tamil Language",
ICSSICC 2025.
```

---

## Tech stack

- **FastAPI** — async REST framework, auto Swagger/OpenAPI docs
- **Pydantic v2** — request/response validation and serialisation
- **Uvicorn** — ASGI server
- **pytest** — 26-test suite covering core + all API routes
- **Docker** — one-command containerisation
- **Render** — free-tier cloud deployment
