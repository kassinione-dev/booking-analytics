FROM apache/superset:6.1.0

USER root

# uv нужен только на этапе сборки, чтобы достать группу superset из uv.lock.
COPY --from=ghcr.io/astral-sh/uv:0.11.19 /uv /bin/uv

# Контекст сборки — корень репозитория: нужны pyproject.toml и uv.lock.
COPY pyproject.toml uv.lock /tmp/deps/

# Ставим только группу superset, без dev, в Python образа Superset.
RUN uv export --directory /tmp/deps --frozen --no-dev --group superset \
        --no-hashes --no-emit-project --output-file /tmp/requirements.txt \
    && pip install --no-cache-dir -r /tmp/requirements.txt \
    && rm -rf /tmp/deps /tmp/requirements.txt /bin/uv

USER superset
