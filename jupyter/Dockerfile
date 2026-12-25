FROM quay.io/jupyter/scipy-notebook:2026-11-10

USER root

# uv нужен только на этапе сборки, чтобы достать группу jupyter из uv.lock.
COPY --from=ghcr.io/astral-sh/uv:0.11.19 /uv /bin/uv

# Контекст сборки — корень репозитория: нужны pyproject.toml и uv.lock.
COPY pyproject.toml uv.lock /tmp/deps/

# Ставим только группу jupyter, без dev, в Python образа Jupyter.
RUN uv export --directory /tmp/deps --frozen --no-dev --group jupyter \
        --no-hashes --no-emit-project --output-file /tmp/requirements.txt \
    && pip install --no-cache-dir -r /tmp/requirements.txt \
    && rm -rf /tmp/deps /tmp/requirements.txt /bin/uv

USER ${NB_UID}
