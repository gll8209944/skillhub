# 默认走 Docker Hub；国内网络 EOF/timeout 时用 build-arg 或 deploy.sh 的 USE_CN_MIRROR=1
ARG PY_BASE=python:3.11-slim
FROM ${PY_BASE} AS builder

WORKDIR /app
COPY pyproject.toml ./
COPY src/ ./src/
RUN pip install --no-cache-dir --prefix=/install .

ARG PY_BASE=python:3.11-slim
FROM ${PY_BASE}

WORKDIR /app
ENV PYTHONPATH=/app/src
COPY --from=builder /install /usr/local
COPY src/ ./src/
COPY alembic/ ./alembic/
COPY alembic.ini ./

EXPOSE 8100
CMD ["uvicorn", "--app-dir", "/app/src", "skillhub.main:app", "--host", "0.0.0.0", "--port", "8100"]
