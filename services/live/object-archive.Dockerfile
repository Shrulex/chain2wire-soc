FROM python:3.11.18-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PYTHONPATH=/app

WORKDIR /app

# Install the trusted age executable into the immutable image layer. Runtime
# archive operations never execute binaries supplied through the writable tmpfs.
RUN apt-get update -qq \
    && apt-get install --no-install-recommends -y age \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml README.md ./
COPY shared ./shared
COPY services ./services
COPY lab ./lab
COPY eval ./eval

RUN pip install --no-cache-dir ".[service,encrypted-storage,live]" \
    && mkdir -p /app/data \
    && useradd --create-home --uid 10001 --shell /usr/sbin/nologin app \
    && chown -R app:app /app

USER app

CMD ["/bin/sh", "-c", "sleep infinity"]
