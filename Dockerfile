FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HF_HUB_OFFLINE=1 \
    TRANSFORMERS_OFFLINE=1 \
    MATHPROOF_DB_PATH=/tmp/mathproof_public.db \
    LEAN_TIMEOUT_SECONDS=20

WORKDIR /app

# Install system dependencies for Lean 4 (Elan)
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    ca-certificates \
    git \
    && rm -rf /var/lib/apt/lists/*

# Install Lean 4 toolchain matching lean_project/lean-toolchain
RUN curl -sSf https://raw.githubusercontent.com/leanprover/elan/master/elan-init.sh \
    | sh -s -- -y --default-toolchain leanprover/lean4:v4.36.0
ENV PATH="/root/.elan/bin:${PATH}"

# Install lightweight Python dependencies (fits in 512 MB RAM without PyTorch/FAISS)
COPY requirements-render.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements-render.txt

# Copy application source, datasets, frontend, and Lean project
COPY config.py main.py ./
COPY backend/ ./backend/
COPY frontend/ ./frontend/
COPY data/ ./data/
COPY lean_project/ ./lean_project/
COPY results/ ./results/
COPY scripts/ ./scripts/

# Build classifier & TF-IDF retrieval index at image build time
RUN python scripts/train_model.py && \
    python scripts/build_index.py --tfidf-only && \
    lean --version

EXPOSE 8000

# Single Uvicorn worker to stay safely within Render Free 512 MB RAM limit
CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1"]
