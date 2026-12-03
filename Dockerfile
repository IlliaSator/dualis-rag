# DUALIS RAG API image (Phase 0: API only; worker/web images come later).
FROM python:3.15-slim AS base

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/app/.venv \
    PATH="/app/.venv/bin:$PATH"

WORKDIR /app

# Install uv from the official image-pinned standalone build.
COPY --from=ghcr.io/astral-sh/uv:0.13.10 /uv /uvx /bin/

# Install dependencies first for better layer caching. README is needed for
# project metadata; --no-install-project defers the package build until src/ is
# copied, so the dependency layer stays cacheable.
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-dev --no-install-project

# Application code.
COPY src/ ./src/
ENV PYTHONPATH=/app/src

EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=5s --start-period=20s --retries=5 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/health/live').status==200 else 1)"

CMD ["uvicorn", "dualis.api.app:app", "--host", "0.0.0.0", "--port", "8000"]