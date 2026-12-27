FROM python:3.12-slim

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src

COPY pyproject.toml README.md ./
COPY src ./src
COPY rules ./rules
COPY schema ./schema
COPY vectors ./vectors

# The reference checker has no runtime dependencies; keep it on PYTHONPATH.
CMD ["sleep", "infinity"]
