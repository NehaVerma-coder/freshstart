FROM python:3.12-slim

WORKDIR /app

RUN pip install --no-cache-dir uv

COPY pyproject.toml uv.lock* ./
RUN uv sync --no-dev --no-install-project

COPY app ./app

# Run as an unprivileged user; only the data dir (SQLite + lock file) is writable.
RUN useradd --system --uid 10001 --no-create-home freshstart \
    && mkdir -p /app/data && chown freshstart /app/data

USER freshstart

EXPOSE 8787

CMD ["/app/.venv/bin/uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8787"]
