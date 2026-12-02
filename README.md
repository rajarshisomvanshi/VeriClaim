<div align="center">

# VeriClaim

**Evidence-based verification of AI-generated answers, claim by claim.**

[![Live demo](https://img.shields.io/badge/Live%20demo-open-6366f1?style=for-the-badge)](https://manufacturers-behalf-diesel-karl.trycloudflare.com)
[![API docs](https://img.shields.io/badge/API-Swagger-0b0d14?style=for-the-badge)](https://manufacturers-behalf-diesel-karl.trycloudflare.com/api/v1/docs)

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.165-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)
![TypeScript](https://img.shields.io/badge/TypeScript-5.9-3178C6?logo=typescript&logoColor=white)
![Tailwind CSS](https://img.shields.io/badge/Tailwind-4-06B6D4?logo=tailwindcss&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)
[![CI](https://github.com/rajarshisomvanshi/VeriClaim/actions/workflows/ci.yml/badge.svg)](https://github.com/rajarshisomvanshi/VeriClaim/actions/workflows/ci.yml)
![Tests](https://img.shields.io/badge/tests-58%20passing-34d399)

</div>

VeriClaim checks an AI-generated answer against a reference document and labels each claim **SUPPORTED**,
**CONTRADICTED**, **UNSUPPORTED** or **UNCERTAIN**. Every verdict comes with the evidence sentences, the checks that
were run, and a plain-language explanation.

All the logic is deterministic Python. It needs no LLM, no paid API and no API keys, and it works offline once
dependencies are installed.

## Live demo

**https://manufacturers-behalf-diesel-karl.trycloudflare.com**

> This is a temporary Cloudflare quick tunnel, available until **12 December 2026**. If the link stops working,
> run the app locally with one Docker command (see [Quickstart](#quickstart)).

On the **Examples** tab, load one of the three built-in cases and press **Verify answer**. You can also paste your
own policy text, or upload a `.txt` or `.pdf` file.

## Screenshots

| Verification report | Mobile |
|---|---|
| <img src="docs/screenshots/results.png" alt="Verification report with claim verdicts, evidence and checks" width="100%"> | <img src="docs/screenshots/mobile.png" alt="Mobile layout" width="260"> |

| Workspace | Built-in examples |
|---|---|
| <img src="docs/screenshots/workspace.png" alt="Reference document and AI answer workspace" width="100%"> | <img src="docs/screenshots/examples.png" alt="Example cases" width="100%"> |

## Quickstart

The only requirement is [Docker](https://docs.docker.com/get-docker/) with Compose v2: Docker Desktop, or Docker
Engine with the compose plugin.

```bash
git clone https://github.com/rajarshisomvanshi/VeriClaim.git
cd VeriClaim
docker compose up --build
```

When both containers report `healthy` (about a minute on the first build), open:

- **App:** http://localhost:5173
- **API docs (Swagger):** http://localhost:8000/api/v1/docs

You don't need a `.env` file or any keys. Every setting has a working default. To customise, run
`cp .env.example .env` and edit it.

| Problem | Fix |
|---|---|
| `port is already allocated` / `address already in use` | Another app is using 5173 or 8000. Run `FRONTEND_PORT=5180 BACKEND_PORT=8010 docker compose up --build`, or set those values in `.env`. |
| The page loads but shows "API offline" | Check `docker compose ps`. The backend must be `healthy`, and `docker compose logs backend` shows why if it isn't. |
| Stop / remove | Run `docker compose down`. |

---

## Problem statement

AI support assistants answer customer questions using company policy documents. They sometimes state things the
policy never says (for example, "you can return items within 60 days") or confidently contradict it (for example,
"digital subscriptions are refundable"). VeriClaim makes those statements visible before they reach a customer,
and it shows the evidence behind each verdict so a person can check it.

## Features

- **Claim extraction**: sentence splitting that handles abbreviations, decimals and bullet lists, splits compound
  clauses (`;`, `, but`, `, and` + new clause) and skips filler ("Hope this helps!") and questions.
- **Evidence retrieval**: TF‑IDF cosine similarity plus weighted term coverage over the reference sentences.
- **Verification rules**:
  - Negation: explicit cues (`not`, `never`, `n't`, `without`…) and negating prefixes (`non-refundable`,
    `unavailable`).
  - Antonym pairs (`allowed`/`prohibited`, `free`/`charged`, `mandatory`/`optional`…).
  - Numbers: durations normalised to days (`one month` = `30 days`, `48 hours` = `2 days`), business days,
    money, percentages, dates, years and counted nouns (`3 devices`).
  - Limits: "within 30 days" in the claim and "no refunds after 30 days" in the reference are read as describing
    the same limit, not as a contradiction.
  - Conditions: if the reference says "free for orders over $50", the claim "free for all orders" is UNCERTAIN.
  - Subject guard: "Gift cards are not refundable" does **not** contradict "Refunds are available".
  - If the reference sentences disagree with each other, the verdict is UNCERTAIN.
  - Off-topic detection: claims about things the document never mentions are UNSUPPORTED and flagged.
- **Missing-fact detection** (optional): list required facts and VeriClaim reports which ones the answer leaves out.
  An omission is reported as an omission, not as a false claim.
- **Inputs**: pasted text, `.txt` upload or `.pdf` upload, with validation of type, size, empty input and
  corrupt or encrypted PDFs.
- **Frontend**: a dark, minimal workspace with a summary, filters, expandable evidence and checks, built-in
  examples, toasts, copy and download of the JSON, a reset button, an API status light and a responsive layout.
- **Ops**: typed environment configuration that fails fast, Docker Compose with health checks, non-root
  containers, and the browser talks to the API on the same origin.

## Architecture

```
Browser ──► Frontend (React; Vite dev server or nginx in Docker)
              │  same-origin /api/v1/*  (proxied)
              ▼
           FastAPI backend
              api/v1/endpoints     HTTP only: parse the request, call a service, return a schema
                   │
              services/            use cases: input validation, document parsing, examples
                   │
              engine/              pure NLP domain logic (no FastAPI imports)
                 verifier.py ─┬─ extractor.py               answer → claims
                              ├─ preprocessor.py            tokens, stems, negation cues, quantities
                              ├─ evidence_retriever.py      TF-IDF + coverage ranking
                              ├─ contradiction_detector.py  polarity + numeric comparison
                              └─ scoring.py                 heuristic confidence
              core/                config, logging, middleware, exceptions (cross-cutting)
              schemas/             Pydantic request/response models
```

Dependencies only point downwards. The engine knows nothing about HTTP, so it can be unit-tested or reused (for
example in a CLI or batch job) without the API.

### How a verdict is decided

For each claim, the top three reference sentences are assessed. *Coverage* is the weighted share of the claim's
content terms that appear in a sentence. Generic policy words such as "customer", "request" and "offer" count
less.

| Condition (best candidate) | Verdict |
|---|---|
| Strong topic match (coverage ≥ 0.6), same subject, opposite polarity | CONTRADICTED |
| Strong topic match, same kind of number with a different value | CONTRADICTED |
| Strong topic match, same polarity, every claimed number matched, no omitted condition | SUPPORTED |
| Strong match but the claimed number is absent, or the reference adds a condition | UNCERTAIN |
| Partial match (0.35–0.6), or the reference sentences disagree with each other | UNCERTAIN |
| Nothing relevant in the document | UNSUPPORTED |

High similarity alone never produces SUPPORTED. For example, "processed within **2** business days" has a
similarity of 0.75 with "processed within **5** business days", and it is marked CONTRADICTED.

**Confidence** is a heuristic score for how strong the evidence is. It is built from coverage, similarity and
whether a numeric or negation rule fired. It is capped at 0.95, and UNCERTAIN is capped at 0.6. It is **not** a
calibrated probability.

## Tech stack

- **Backend**: Python 3.11+ (tested on 3.13 in Docker and 3.14 locally), FastAPI, Pydantic v2,
  pydantic-settings, Uvicorn, scikit-learn (TF‑IDF only), pypdf, Pytest.
- **Frontend**: React 19, Vite 8, TypeScript 5.9, Tailwind CSS 4, Framer Motion, Lucide icons. Fonts are
  self-hosted, so the UI works offline.
- **Infrastructure**: Docker and Docker Compose. The frontend container is nginx-unprivileged and serves the
  static build and proxies the API.

## Folder structure

```
VeriClaim/
├── .env.example                 # all configuration, documented
├── docker-compose.yml
├── Makefile                     # make setup | test | lint | up | down ...
├── .editorconfig
├── .github/workflows/ci.yml     # lint + tests + docker build
├── backend/
│   ├── pyproject.toml           # dependencies, pytest and ruff configuration
│   ├── Dockerfile
│   ├── app/
│   │   ├── main.py              # application factory (create_app) + entrypoint
│   │   ├── core/                # cross-cutting infrastructure
│   │   │   ├── config.py        #   typed settings, fail-fast validation
│   │   │   ├── logging_config.py#   request-id tagging + in-memory log buffer
│   │   │   ├── middleware.py    #   CORS, request id, access logging
│   │   │   └── exceptions.py    #   typed errors + centralised handlers
│   │   ├── api/
│   │   │   ├── deps.py          # shared dependencies (settings, services, logs auth)
│   │   │   └── v1/
│   │   │       ├── router.py    # aggregates v1 routers
│   │   │       └── endpoints/   # system.py, examples.py, verification.py, logs.py
│   │   ├── schemas/             # verification.py, system.py, logs.py (Pydantic models)
│   │   ├── services/            # verification_service.py, document_parser.py, example_service.py
│   │   ├── engine/              # extractor, preprocessor, evidence_retriever,
│   │   │                        # contradiction_detector, verifier, scoring
│   │   └── data/examples.json   # the 3 required examples (also test fixtures)
│   └── tests/
│       ├── conftest.py, helpers.py
│       ├── unit/engine/         # extractor + verifier rules
│       ├── unit/services/       # document parsing, input validation
│       └── integration/api/     # HTTP tests: system, verify, logs
└── frontend/
    ├── package.json, eslint.config.js, tsconfig.json, vite.config.ts
    ├── nginx/default.conf.template
    ├── Dockerfile
    └── src/
        ├── main.tsx
        ├── app/App.tsx                  # shell: navigation + page switching
        ├── features/                    # one folder per feature
        │   ├── verification/
        │   │   ├── VerifyPage.tsx
        │   │   ├── components/          # DocumentPanel, AnswerPanel, PanelShell, ResultsView,
        │   │   │                        # ClaimCard, VerdictBadge, ConfidenceMeter
        │   │   └── hooks/useVerification.ts
        │   ├── examples/                # ExamplesPage + hooks/useExamples.ts
        │   └── about/AboutPage.tsx
        ├── components/
        │   ├── layout/                  # Navbar, Logo, Footer
        │   └── ui/                      # Toaster + toast-context
        ├── hooks/                       # useApiStatus, usePublicConfig
        ├── lib/
        │   ├── api/                     # client.ts (HTTP), vericlaim.ts (typed endpoints)
        │   └── format.ts
        ├── constants/verdicts.ts        # verdict display metadata
        ├── types/api.ts                 # API response types
        └── styles/index.css             # Tailwind theme tokens
```

Imports use the `@/` alias for `src/`.

## Configuration

Every setting comes from environment variables. Copy the template first:

```bash
cp .env.example .env
```

| Variable | Default | Purpose |
|---|---|---|
| `APP_NAME`, `APP_ENV`, `APP_VERSION` | VeriClaim / development / 1.0.0 | Shown by `/health`. `APP_ENV` must be development, staging, production or test. |
| `BACKEND_HOST`, `BACKEND_PORT` | 0.0.0.0 / 8000 | Uvicorn bind address. Also the published Docker port. |
| `FRONTEND_HOST`, `FRONTEND_PORT` | 0.0.0.0 / 5173 | Vite dev server, or nginx in Docker. |
| `API_PREFIX` | /api/v1 | Route prefix. Also used for the Vite proxy and the nginx proxy. |
| `CORS_ORIGINS` | http://localhost:5173 | Comma-separated list. Only needed when the browser calls the API from another origin. |
| `MAX_UPLOAD_SIZE_MB`, `MAX_DOCUMENT_CHARACTERS`, `MAX_ANSWER_CHARACTERS` | 10 / 100000 / 20000 | Input limits. Also applied by nginx through `client_max_body_size`. `MAX_UPLOAD_SIZE_MB` must be a whole number. |
| `LOG_LEVEL` | INFO | Console log level. |
| `LOG_BUFFER_LEVEL`, `LOG_BUFFER_SIZE` | DEBUG / 2000 | Level and size of the in-memory buffer served by `/logs`. |
| `LOGS_API_ENABLED`, `LOGS_API_TOKEN` | true / *(empty)* | Turn `/logs` on or off. When a token is set, callers must send `X-Logs-Token`. |
| `VITE_API_BASE_URL` | /api/v1 | **Browser-facing** API base, set at build time. Keep it relative so requests go to the same origin. |

If a value is invalid, the backend stops at startup with a clear message, for example:

```
Invalid VeriClaim configuration:
  - APP_ENV: Input should be 'development', 'staging', 'production' or 'test'
  - BACKEND_PORT: Input should be less than or equal to 65535
```

**Why the API URL is relative:** the browser always calls `/api/v1/...` on the page's own origin. In development,
Vite proxies those calls to `http://localhost:$BACKEND_PORT`. In Docker, nginx proxies them to the internal
hostname `backend`. That hostname is used only from container to container and never by the browser. The same
build therefore works on any host or port without CORS.

## Running locally (without Docker)

Prerequisites: Python 3.11+ and Node 20+.

With make:

```bash
make setup        # creates .env, backend venv (pip install -e ".[dev]"), npm ci
make backend      # API on $BACKEND_HOST:$BACKEND_PORT, Swagger at /api/v1/docs
make frontend     # second terminal: http://localhost:$FRONTEND_PORT
```

Without make:

```bash
cp .env.example .env
cd backend && python3 -m venv .venv && .venv/bin/pip install -e ".[dev]" && .venv/bin/python -m app.main
cd frontend && npm ci && npm run dev
```

## Running with Docker

Prerequisites: Docker with the Compose v2 plugin.

```bash
cp .env.example .env      # optional: compose has the same defaults built in
docker compose up --build
```

- App: `http://localhost:${FRONTEND_PORT}` (default 5173)
- API and Swagger: `http://localhost:${BACKEND_PORT}/api/v1/docs` (default 8000)

The backend has a health check, and the frontend starts only after the backend reports healthy. Both containers
run as non-root users. If a port is already in use on your machine, change `FRONTEND_PORT` or `BACKEND_PORT` in
`.env`. Nothing else needs to be edited.

Stop with `docker compose down`.

## Sharing a temporary public URL

`docker-compose.tunnel.yml` is an optional overlay. It adds a Cloudflare quick tunnel that serves the app at a
random `https://*.trycloudflare.com` address. No Cloudflare account is needed.

```bash
# Set LOGS_API_TOKEN in .env first: /logs returns claim text from users' requests.
docker compose -f docker-compose.yml -f docker-compose.tunnel.yml up -d --build
docker compose -f docker-compose.yml -f docker-compose.tunnel.yml logs tunnel | grep -o 'https://.*trycloudflare.com'
docker compose -f docker-compose.yml -f docker-compose.tunnel.yml rm --stop --force tunnel   # take it offline
```

Quick tunnels are for demos. The URL changes whenever the tunnel container restarts, and Cloudflare gives no
uptime guarantee. For a permanent address, use a named Cloudflare Tunnel on your own domain.

## API

| Method | Path | Description |
|---|---|---|
| POST | `/api/v1/verify` | Verify an answer. Accepts `application/json` or `multipart/form-data`. |
| GET | `/api/v1/health` | Status, app name, version and environment. |
| GET | `/api/v1/examples` | The three built-in example cases. |
| GET | `/api/v1/config` | Safe front-end limits only: max sizes and accepted file types. |
| GET | `/api/v1/logs` | Recent backend logs (operations only; not used by the UI). |
| DELETE | `/api/v1/logs` | Clear the log buffer. |

Errors use one format, `{"error": "...", "detail": ...}`, with these status codes: `415` unsupported file or
content type, `413` input too large, `422` empty or invalid input, `400` corrupt PDF.

### JSON request

```bash
curl -X POST http://localhost:8000/api/v1/verify \
  -H 'Content-Type: application/json' \
  -d '{
        "document": "Customers can request refunds within 30 days. Refunds are processed within 5 business days.",
        "answer": "Customers can request refunds within 30 days. Refunds are processed within 2 business days.",
        "document_name": "policy.txt",
        "required_facts": []
      }'
```

### File upload

```bash
curl -X POST http://localhost:8000/api/v1/verify \
  -F file=@policy.pdf \
  -F 'answer=Digital subscriptions are refundable.'
```

### Response (abridged)

```json
{
  "document_name": "policy.txt",
  "total_claims": 2,
  "summary": { "supported": 1, "contradicted": 1, "unsupported": 0, "uncertain": 0 },
  "results": [
    {
      "claim": "Refunds are processed within 2 business days.",
      "verdict": "CONTRADICTED",
      "confidence": 0.94,
      "evidence": ["Refunds are processed within 5 business days."],
      "evidence_details": [{ "text": "Refunds are processed within 5 business days.", "similarity": 0.75, "term_coverage": 1.0 }],
      "explanation": "The reference gives a different business-day period: claim says '2 business days', reference says '5 business days'.",
      "similarity": 0.75,
      "off_topic": false,
      "checks": [
        { "name": "relevance", "status": "pass", "detail": "100% of the claim's weighted terms appear in this sentence (TF-IDF similarity 0.75)." },
        { "name": "negation",  "status": "pass", "detail": "Claim and reference have the same polarity." },
        { "name": "numbers",   "status": "fail", "detail": "Conflicting values: claim says '2 business days', reference says '5 business days'." }
      ]
    }
  ],
  "missing_facts": [],
  "disclaimer": "Verdicts come from deterministic lexical, negation and numeric rules. Confidence values are heuristic, not calibrated probabilities."
}
```

## Logs API

The backend writes descriptive, structured logs for every stage of a verification:

- the request (method, path, content type, size, status code, duration);
- file parsing (encoding, PDF pages, characters extracted);
- claim extraction (sentences found, claims kept, filler skipped);
- the reference index (sentences, vocabulary);
- one line per claim with its verdict, confidence, similarity, the outcome of each check and the explanation;
- the final summary with timing.

At DEBUG level the buffer also keeps the claim's terms, negation cues and parsed quantities, plus each candidate
evidence sentence with its scores and assessment.

Every response carries an `X-Request-ID` header, and every log line is tagged with that id, so one verification
can be traced end to end. A client can send its own `X-Request-ID`. The logs live in a fixed-size in-memory buffer:
they are not persisted and are lost on restart. The frontend never calls this endpoint.

```bash
# Last 50 warnings and errors
curl 'http://localhost:8000/api/v1/logs?level=WARNING&limit=50'

# Trace one verification
RID=$(curl -s -D - -o /dev/null -X POST http://localhost:8000/api/v1/verify \
  -H 'Content-Type: application/json' \
  -d '{"document":"Refunds within 30 days.","answer":"Refunds within 60 days."}' | awk 'tolower($1)=="x-request-id:"{print $2}' | tr -d '\r')
curl "http://localhost:8000/api/v1/logs?request_id=$RID"

# Poll for new entries only
curl 'http://localhost:8000/api/v1/logs?after_id=1234'

# With LOGS_API_TOKEN set
curl -H 'X-Logs-Token: <token>' http://localhost:8000/api/v1/logs
```

Query parameters:

- `level`: minimum level. The default is DEBUG.
- `limit`: 1–5000. The default is 200.
- `request_id`
- `logger`: a logger-name prefix, such as `app.engine.verifier`.
- `after_id`

Logs include claim text from user requests. Set `LOGS_API_TOKEN`, or set `LOGS_API_ENABLED=false`, when the API is
reachable by people who should not read them. In Docker, the nginx proxy also exposes `/api/v1/logs` on the
frontend port.

## Example cases

| # | Reference | Answer | Result |
|---|---|---|---|
| 1 | "Our company offers refunds within 30 days of purchase. Refunds are processed within 5 business days." | "Customers can request refunds within 30 days. The refund process takes 5 business days." | SUPPORTED, SUPPORTED |
| 2 | "Digital subscriptions are non-refundable." | "Customers can receive refunds for digital subscriptions within 10 days." | CONTRADICTED |
| 3 | "Customers can request refunds within 30 days. Refunds are processed within 5 business days." | "…within 30 days. Refunds are processed within 2 business days." | SUPPORTED, CONTRADICTED |

They live in `backend/app/data/examples.json`. The API serves them, the UI can load them, and they run as
parametrised tests.

## Running tests and checks

```bash
make test         # backend tests (pytest)
make lint         # ruff check + format check, eslint, tsc
make check        # lint + test: the same checks CI runs
```

The 58 tests are split into unit tests (engine, services) and integration tests (HTTP API). They cover:

- the three required examples
- supported, contradicted, unsupported and uncertain claims
- number mismatches, including money
- unit equivalence (one month = 30 days)
- negation in both directions
- the subject guard
- complementary limits
- omitted conditions
- high similarity that must not count as support
- conflicting references
- missing facts
- claim extraction edge cases
- API structure
- TXT and PDF uploads, invalid and unsupported files
- empty, oversized and malformed requests
- the OpenAPI docs
- the logs API: tracing by request id, level and incremental filters, token protection and disabling it
- the service layer: input validation and document parsing on their own, without HTTP

## Known limitations

- **Lexical, not semantic.** Paraphrases with no shared vocabulary ("money back" vs "refund") are missed. The
  claim is then UNCERTAIN or UNSUPPORTED, not wrongly SUPPORTED.
- **Similarity is not entailment.** Similarity only ranks candidate sentences. Verdicts come from coverage,
  polarity and numeric rules, which are themselves approximations.
- **Negation scope.** Polarity is counted per sentence. Complex sentences ("not only… but also", negation inside
  a sub-clause, double negatives across clauses) can be misread.
- **Single-sentence evidence.** Facts spread across several sentences are only partly handled: the topic can come
  from one sentence and a number from another. Coreference ("It is processed in 5 days") is not resolved.
- **Context-dependent statements.** Scope, exceptions and conditions are recognised only for simple patterns
  (lower-bound amounts such as "orders over $50").
- **Number semantics.** Any different value for the same kind of quantity on a matching statement counts as a
  contradiction, so a narrower but technically compatible claim ("within 14 days" against a 30-day window) is
  marked CONTRADICTED.
- **PDFs.** Only PDFs with extractable text are supported. Scanned PDFs need OCR.
- English only.

## What I Would Improve Next

1. **Add a local NLI model as a second opinion.** A small natural-language-inference cross-encoder (for example a
   DeBERTa MNLI model running on CPU) could classify claim–evidence pairs as entailment, contradiction or neutral.
   Keeping the current rules as explainable checks next to it would catch paraphrases and complex negation that
   lexical rules miss.
2. Synonym and paraphrase expansion with a small domain lexicon or embeddings, to improve retrieval recall.
3. Clause-level negation scope using a dependency parser such as spaCy, instead of counting negations per sentence.
4. Multi-sentence evidence aggregation and simple coreference resolution.
5. A labelled evaluation set to tune the thresholds and, eventually, calibrate the confidence scores.

## License

[MIT](LICENSE) © Rajarshi Somvanshi
