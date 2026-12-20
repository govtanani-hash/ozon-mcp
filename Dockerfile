
FROM python:3.12-slim AS builder

ENV UV_LINK_MODE=copy \
    UV_COMPILE_BYTECODE=1

COPY --from=ghcr.io/astral-sh/uv:0.4.30 /uv /usr/local/bin/uv

WORKDIR /app

COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-install-project --no-dev

COPY src ./src
RUN uv sync --frozen --no-dev

RUN uv pip install --python /app/.venv/bin/python "uvicorn>=0.30,<1"

FROM python:3.12-slim AS runtime

RUN useradd --create-home --shell /bin/bash mcp

WORKDIR /app

COPY --from=builder --chown=mcp:mcp /app/.venv ./.venv
COPY --from=builder --chown=mcp:mcp /app/src ./src
COPY --chown=mcp:mcp pyproject.toml README.md ./

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

USER mcp

ENTRYPOINT ["ozon-mcp"]
