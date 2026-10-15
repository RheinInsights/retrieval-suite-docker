# ---- Base Image ----
FROM python:3.11-slim

# ---- Env ----
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# ---- System deps (for torch / transformers) ----
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# ---- Workdir ----
WORKDIR /app

# ---- Requirements first (Docker layer cache) ----
COPY requirements.txt .

# ---- Install Python deps ----
# CPU-only torch build: the default PyPI wheel drags in several GB of unused CUDA libraries
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir --extra-index-url https://download.pytorch.org/whl/cpu -r requirements.txt

# ---- App Code ----
COPY . .

# Model is downloaded on first start into the hf-cache volume (HF_HOME in docker-compose.yml)

# ---- Port ----
EXPOSE 6000

# ---- Start ----
CMD ["gunicorn", "-w", "1", "-k", "uvicorn.workers.UvicornWorker", "reranker:app", "--bind", "0.0.0.0:6000", "--timeout", "120"]
