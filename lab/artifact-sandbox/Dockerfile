# Supply a patched, verified Python base image pinned by digest at build time:
# docker build --build-arg PYTHON_BASE_IMAGE='python:3.11-slim-bookworm@sha256:<verified-digest>' ...
ARG PYTHON_BASE_IMAGE
FROM ${PYTHON_BASE_IMAGE}

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /opt/chain2wire
COPY scan_artifact.py /opt/chain2wire/scan_artifact.py
RUN chmod 0555 /opt/chain2wire/scan_artifact.py \
    && useradd --system --uid 65532 --no-create-home --shell /usr/sbin/nologin scanner
USER 65532:65532
ENTRYPOINT ["python", "-I", "/opt/chain2wire/scan_artifact.py"]
