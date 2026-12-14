# The caller must supply a patched Python base image pinned by immutable digest.
# Example:
# python:3.11-slim-bookworm@sha256:ef56ae98435cc40d8a27020b0b32a9941515acd5840f0fba34858bb34dd362d1
ARG PYTHON_BASE_IMAGE=python:3.11-slim-bookworm@sha256:ef56ae98435cc40d8a27020b0b32a9941515acd5840f0fba34858bb34dd362d1
FROM ${PYTHON_BASE_IMAGE}

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /opt/chain2wire
RUN python -m pip install --no-cache-dir --only-binary=:all: yara-python==4.5.4

COPY scan_artifact.py /opt/chain2wire/scan_artifact.py
COPY rules/ /opt/chain2wire/rules/
RUN chmod 0555 /opt/chain2wire/scan_artifact.py \
    && chmod 0444 /opt/chain2wire/rules/chain2wire.yar \
    && useradd --system --uid 65532 --no-create-home --shell /usr/sbin/nologin scanner
USER 65532:65532
ENTRYPOINT ["python", "-I", "/opt/chain2wire/scan_artifact.py"]
