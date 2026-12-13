FROM python:3.13-slim

RUN pip install --no-cache-dir --root-user-action=ignore pdm==2.29.8

# Packages go in /venv, not in /app/.venv: Compose mounts our code over /app and would hide them.
RUN python -m venv /venv
ENV VIRTUAL_ENV=/venv PATH="/venv/bin:$PATH"

WORKDIR /app

# Copied before the code, so a code change doesn't reinstall every package.
COPY pyproject.toml pdm.lock ./
RUN pdm install --check --no-self --no-editable && rm -rf /root/.cache/pdm

COPY . .
