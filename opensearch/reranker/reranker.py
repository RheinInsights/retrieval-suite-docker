from fastapi import FastAPI
from pydantic import BaseModel
from typing import List
from sentence_transformers import CrossEncoder
import asyncio
import os
import time

import torch

# ----- CONFIG -----
MODEL_NAME = os.getenv("RERANKER_MODEL", "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1")
# Tokens per (query, document) pair; longer documents are cut. Cost grows faster than linearly.
MAX_LENGTH = int(os.getenv("RERANKER_MAX_LENGTH", "512"))
BATCH_SIZE = int(os.getenv("RERANKER_BATCH_SIZE", "32"))
# CPU threads per worker; 0 = torch default (all cores). With several workers, set cores / workers.
THREADS = int(os.getenv("RERANKER_THREADS", "0"))

if THREADS > 0:
    torch.set_num_threads(THREADS)

# ----- INIT -----
app = FastAPI()

# trust_remote_code: some multilingual rerankers (jina, gte) ship their own model code
model = CrossEncoder(MODEL_NAME, max_length=MAX_LENGTH, trust_remote_code=True)
print(f"Model {MODEL_NAME}, max_length {MAX_LENGTH}, batch_size {BATCH_SIZE}, "
      f"threads {torch.get_num_threads()}", flush=True)


# ----- REQUEST SCHEMA -----
class RerankRequest(BaseModel):
    query: str
    documents: List[str]
    top_k: int = 10


class RerankResult(BaseModel):
    index: int
    score: float


class RerankResponse(BaseModel):
    results: List[RerankResult]


# ----- CORE -----
def rerank_sync(query: str, docs: List[str]):
    pairs = [(query, doc) for doc in docs]

    start = time.perf_counter()
    scores = model.predict(pairs, batch_size=BATCH_SIZE)
    print(f"Reranked {len(docs)} documents in {time.perf_counter() - start:.2f} s", flush=True)

    results = [
        {"index": i, "score": float(score)}
        for i, score in enumerate(scores)
    ]

    results_sorted = sorted(results, key=lambda x: x["score"], reverse=True)

    return results_sorted


# ----- ASYNC WRAPPER -----
@app.post("/rerank", response_model=RerankResponse)
async def rerank(req: RerankRequest):
    loop = asyncio.get_event_loop()

    results = await loop.run_in_executor(
        None,
        rerank_sync,
        req.query,
        req.documents
    )

    return {
        "results": results[:req.top_k]
    }