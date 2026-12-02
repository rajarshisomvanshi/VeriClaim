# ---- build stage: resolve dependencies and install the app into a virtualenv ----
FROM python:3.13-slim AS builder
ENV PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
WORKDIR /build

# Dependencies first (cached unless pyproject.toml changes).
COPY pyproject.toml .
RUN python -c "import tomllib; print('\n'.join(tomllib.load(open('pyproject.toml','rb'))['project']['dependencies']))" > requirements.txt \
 && pip install -r requirements.txt

# Then the application package itself.
COPY app ./app
RUN pip install --no-deps .

# ---- runtime stage ----
FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PATH="/opt/venv/bin:$PATH"
RUN useradd --create-home --uid 10001 vericlaim
COPY --from=builder /opt/venv /opt/venv
WORKDIR /home/vericlaim
USER vericlaim

# Host/port/log level come from environment variables (see .env.example).
CMD ["vericlaim-api"]

HEALTHCHECK --interval=15s --timeout=3s --start-period=10s --retries=3 \
  CMD python -c "import os,urllib.request; urllib.request.urlopen(f\"http://127.0.0.1:{os.environ.get('BACKEND_PORT','8000')}{os.environ.get('API_PREFIX','/api/v1')}/health\", timeout=2)" || exit 1
