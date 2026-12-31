FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONPATH=/workspace \
    HOME=/tmp \
    XDG_CACHE_HOME=/tmp/.cache \
    MPLCONFIGDIR=/tmp/matplotlib \
    RUFF_CACHE_DIR=/tmp/.ruff_cache

# Runtime shared libraries for OCCT (build123d / cadquery-ocp) and headless rendering
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 \
    libglu1-mesa \
    libxrender1 \
    libxext6 \
    libsm6 \
    libexpat1 \
    libgomp1 \
    libglib2.0-0 \
    fontconfig \
    fonts-ipafont-gothic \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /workspace

# Install third-party dependencies first so source edits do not invalidate this heavy layer
COPY pyproject.toml README.md LICENSE ./
COPY mechmake/__init__.py ./mechmake/__init__.py
RUN pip install --upgrade pip \
    && pip install -e ".[dev]"

# Copy full repository for standalone / CI usage (overridden by bind mount in dev compose)
COPY . .

CMD ["pytest"]
