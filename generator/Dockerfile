FROM python:3.13-slim

# uv ставит зависимости из общего pyproject.toml и uv.lock.
COPY --from=ghcr.io/astral-sh/uv:0.11.19 /uv /bin/uv

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

WORKDIR /app

RUN useradd --create-home --uid 1000 app

# Контекст сборки — корень репозитория: нужны pyproject.toml и uv.lock.
COPY pyproject.toml uv.lock ./

# Только группа generator, без dev; сам проект не устанавливаем.
RUN uv sync --frozen --no-dev --group generator --no-install-project \
    && rm -f /bin/uv

COPY --chown=app:app generator ./generator

ENV PATH="/app/.venv/bin:$PATH"

USER app

CMD ["python", "-m", "generator"]
