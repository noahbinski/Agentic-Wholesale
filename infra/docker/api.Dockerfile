# Application API.
#
# Runs as a non-root user, installs pinned dependencies, and carries a health
# check. It does not vendor the engine: the workspace is mounted at /workspace
# and imported from there, so the container and a local checkout run the same
# deterministic code.

FROM python:3.12-slim AS base

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# git is needed for the version endpoint to report a commit; nothing else.
RUN apt-get update \
    && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/*

RUN useradd --create-home --uid 10001 appuser

WORKDIR /srv/api

COPY services/application_api/pyproject.toml ./pyproject.toml
COPY requirements.txt /srv/requirements.txt

RUN pip install --no-cache-dir -r /srv/requirements.txt \
    && pip install --no-cache-dir \
        "fastapi>=0.115,<1" \
        "uvicorn[standard]>=0.30,<1" \
        "pydantic>=2.7,<3" \
        "ruamel.yaml>=0.18,<0.19" \
        "httpx>=0.27,<1"

COPY services/application_api/app ./app

USER appuser

ENV WHOLESALE_OS_ROOT=/workspace \
    APP_ENV=development \
    APP_RUNTIME_MODE=DEMO

EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=5s --start-period=20s --retries=5 \
    CMD python -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8000/health/live')" || exit 1

CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
