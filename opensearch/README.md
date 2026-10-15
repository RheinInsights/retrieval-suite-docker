# RheinInsights Retrieval Suite with OpenSearch – Docker example

A Docker Compose setup that runs the [RheinInsights Retrieval Suite](https://www.rheininsights.com) together with everything it
needs for hybrid search and retrieval-augmented generation on a single machine, CPU only:

| Service | Image | Host port | Purpose |
|---|---|---|---|
| `suite` | built from `./suite` | 14000 (https) | RheinInsights Retrieval Suite |
| `opensearch` | `opensearchproject/opensearch` | 14006 (https) | Search index, single node |
| `postgres` | `postgres:17-alpine` | – | Database for the suite (optional, instead of the embedded H2) |
| `open-webui` | `ghcr.io/open-webui/open-webui` | – (via `webui-tls`) | Chat front end |
| `webui-tls` | `nginx` | 443 (https) | HTTPS in front of Open WebUI |
| `reranker` | built from `./reranker` | 14015 (http) | Cross-encoder reranker (sentence-transformers) |
| `embedding` | `ghcr.io/ggml-org/llama.cpp:server` | 14020 (http) | Multilingual text embeddings |
| `llm` | `ghcr.io/ggml-org/llama.cpp:server` | 14025 (http) | LLM for answers (Gemma 4 E2B) |

OpenSearch is sized for about 100,000 documents split into about 500,000 chunks with
768-dimensional vectors: 2 GB heap, 2 GB for the vector graphs, 5 GB container limit (see
[Sizing OpenSearch](#sizing-opensearch)). The reranker, the embedding service and the LLM
download their models from Hugging Face on first start and keep them in Docker volumes.

## Before you start: request the software and a trial license

The Retrieval Suite and its license are not part of this repository. Request them in the
[RheinInsights customer portal](https://www.rheininsights.com/en/customer-portal.php). Access is approved by RheinInsights, which
takes some time, so do this first. Once approved, you get the release zip
`rheininsights-retrieval-suite-<version>.zip` and the trial license through the portal.

## Prerequisites

- Docker with Docker Compose v2, about 14 GB of free RAM and 35 GB of disk with the default
  sizing (less for smaller indexes, see [Sizing OpenSearch](#sizing-opensearch))
- The Retrieval Suite release zip and license files from the
  [RheinInsights customer portal](https://www.rheininsights.com/en/customer-portal.php) (see above)
- Recommended on Linux hosts: a memory map limit of at least 262144 for OpenSearch. Check it
  with `sysctl vm.max_map_count`; if it is lower (the kernel default is 65530), raise it:
  ```
  sudo sysctl -w vm.max_map_count=262144
  echo 'vm.max_map_count=262144' | sudo tee /etc/sysctl.d/99-opensearch.conf
  ```
  OpenSearch also starts with the default, but larger indexes can then fail during indexing
  with "map failed" errors. Docker Desktop on Windows and macOS already provides the higher
  limit.

## Setup

Run all commands in the `opensearch/` folder of this repository.

1. Copy the configuration and fill in the empty values:
   ```
   cp .env.example .env
   ```
   - `OPENSEARCH_ADMIN_PASSWORD`: at least 8 characters with upper and lower case, a digit
     and a special character
   - `WEBUI_SECRET_KEY`: any random string, e.g. `openssl rand -hex 32`
   - `POSTGRES_ADMIN_PASSWORD`: password of the Postgres admin user; you enter it in the
     suite's first-run setup (see [Database](#database))
   - `WEBUI_URL` and `WEBUI_TLS_HOSTNAME`: the host name or IP under which users open
     Open WebUI, if it is not `localhost`
2. Put the Retrieval Suite release zip `rheininsights-retrieval-suite-<version>.zip` into
   `suite/` as it is, without renaming. If there are several versions, the build uses the
   newest one (a final release counts as newer than its release candidates) and names it in
   the build output. If the zip contains more than one jar, set `SUITE_JAR` to the
   application jar's file name.

   If you do not have the zip yet, see
   [Before you start](#before-you-start-request-the-software-and-a-trial-license).
3. The image takes the suite's certificates from the `certs` folder inside the release zip,
   including its HTTPS certificate `RIHTTPSCertrificate.crt` / `RIHTTPSCertrificate.key`; the
   build stops if these are missing. Put additional files, such as the license file
   `RIPublicKey.jks`, into `suite/certs/`. Files there are added to `/certs` in the image and
   replace files of the same name from the zip, for example your own HTTPS certificate.
4. Start everything:
   ```
   docker compose up -d --build
   ```
   The first start takes a while: images are built and pulled, and the models are downloaded.
   Follow the progress with `docker compose logs -f`.
5. Open the suite at https://localhost:14000 and carry out the first-run configuration as
   described in the [documentation](https://www.rheininsights.com/documentation/9896062.php).
   For the addresses of the other services, see
   [Connecting the suite to the services](#connecting-the-suite-to-the-services).

Open WebUI is served over HTTPS by the `webui-tls` container. On first start it creates a
self-signed certificate for `WEBUI_TLS_HOSTNAME` in `webui-tls/certs/`, so browsers show a
warning once. To use a real certificate, put `tls.crt` (including intermediate certificates)
and `tls.key` in PEM format into `webui-tls/certs/` and run `docker compose restart webui-tls`.
After changing `WEBUI_TLS_HOSTNAME`, delete the two files so the certificate is recreated.

Then open:

- Retrieval Suite: https://localhost:14000
- Open WebUI: https://localhost – the first account that signs up becomes the administrator
- OpenSearch: https://localhost:14006 (user `admin`, self-signed demo certificate)

## Updating the suite

Put the new `rheininsights-retrieval-suite-<version>.zip` into `suite/` and rebuild the suite:
```
docker compose up -d --build suite
```
The newest zip is used; older zips can stay or be deleted. Configuration and data are kept in
`suite/config` and the Docker volumes.

## Connecting the suite to the services

Inside the stack the containers reach each other by service name. Use these addresses in the
suite's configuration:

| Service | Address inside the stack |
|---|---|
| Postgres | `postgres:5432/retrieval_suite`, user `postgres`, password `POSTGRES_ADMIN_PASSWORD` from `.env` (see [Database](#database)) |
| OpenSearch | `https://opensearch:9200`, user `admin`, password from `.env` |
| Reranker | `http://reranker:6000/rerank` |
| Embedding | `http://embedding:8080/v1/embeddings` |
| LLM | `http://llm:8080/v1` (OpenAI-compatible, no API key needed) |

In the other direction, Open WebUI reaches the suite as `https://suite:443`.

OpenSearch uses its demo certificate, which is self-signed. Either let the suite trust it, or set
`OPENSEARCH_DISABLE_SECURITY=true` to run OpenSearch without TLS and authentication
(`http://opensearch:9200`) – only on a machine whose port 14006 is not reachable from outside.

### Database

For tests the suite can use its embedded H2 database. For long-running setups, choose
PostgreSQL in the suite's first-run setup and enter:

| Setting | Value |
|---|---|
| Host | `postgres` |
| Port | `5432` |
| Database | `retrieval_suite` (`POSTGRES_DB` in `.env`) |
| User | `postgres` (`POSTGRES_ADMIN_USER` in `.env`) |
| Password | `POSTGRES_ADMIN_PASSWORD` from `.env` |

As a JDBC URL: `jdbc:postgresql://postgres:5432/retrieval_suite`. Postgres creates the user and
the database from these values when its data volume is created; changing them in `.env`
afterwards has no effect on the existing database. Postgres has no published port and is only
reachable from inside the stack; for manual access use
`docker exec -it postgres psql -U postgres retrieval_suite`.

To back up the database:
```
docker exec postgres pg_dump -U postgres -Fc retrieval_suite > retrieval_suite.dump
```

### Reranker API

```
POST /rerank
{"query": "...", "documents": ["...", "..."], "top_k": 10}
```
returns `{"results": [{"index": 1, "score": 4.2}, ...]}`, sorted by score, where `index`
refers to the position in `documents`.

The default model `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1` is multilingual and fast on CPU.
For better quality at lower speed, set `RERANKER_MODEL` in `.env`; `.env.example` lists
alternatives. Rerank times grow with the number of documents and with `RERANKER_MAX_LENGTH`,
so send only the top 20–50 hits.

### Embedding API

The embedding server speaks the OpenAI embeddings format:
```
POST /v1/embeddings
{"input": ["search_document: text to embed"]}
```
The default model `nomic-embed-text-v2-moe` returns 768-dimensional vectors, expects the
prefixes `search_document: ` for indexed text and `search_query: ` for queries, and accepts at
most 512 tokens per input – split longer documents into chunks. For long inputs switch to
bge-m3 (see `.env.example`); changing the model requires re-indexing.

### LLM API

The `llm` service runs [Gemma 4 E2B](https://huggingface.co/google/gemma-4-E2B-it) on the CPU
with llama.cpp and speaks the OpenAI chat completions format:
```
POST /v1/chat/completions
{"messages": [{"role": "user", "content": "..."}], "max_tokens": 1000}
```
The `model` field can be omitted or set to any value; the server has one model. Gemma 4 E2B is
multilingual (140+ languages in pre-training), and the server accepts prompts plus answer of up
to `LLM_CTX` = 24,576 tokens, i.e. about 20,000 tokens of retrieved text.

On a CPU, reading the prompt dominates the response time: expect very roughly 100–300 prompt
tokens per second with 4–8 cores, so a 20,000-token prompt takes one to a few minutes before
the first answer token, and a 3,000-token prompt a few seconds to 30 seconds. Answers are then
generated at roughly 10–25 tokens per second. Send only the chunks you need, give the caller a
generous timeout, and raise `LLM_THREADS` if cores are free. `LLM_MODEL` switches to Gemma 4
E4B for better answers at about half the speed. "Thinking" is off by default
(`LLM_REASONING_BUDGET=0`) because it multiplies the number of generated tokens.

The model, about 3 GB, is downloaded on first start; the service needs about 4 GB of RAM with
the default context.

## Sizing OpenSearch

Memory depends mainly on the number of chunks with vectors. With the k-NN engines `faiss` and
`nmslib`, the vector graphs live outside the Java heap and must fit into
`OPENSEARCH_KNN_MEMORY`; if they do not, OpenSearch evicts graphs and vector searches become
slow. A rough estimate for HNSW graphs is `1.1 × (4 × dimensions + 128) bytes` per chunk, about
3.5 KB for 768 dimensions.

| Chunks (768 dims) | `OPENSEARCH_HEAP` | `OPENSEARCH_KNN_MEMORY` | `OPENSEARCH_MEM_LIMIT` |
|---|---|---|---|
| up to 50,000 | 512m | 256mb | 1280m |
| up to 200,000 | 1g | 1gb | 3g |
| up to 500,000 (default) | 2g | 2gb | 5g |
| up to 1,000,000 | 2g | 4gb | 8g |

For 1024-dimensional vectors (bge-m3), plan for a third more k-NN memory. The container limit
also leaves room for the file system cache, which keeps text searches fast. Check the actual
usage with `GET _plugins/_knn/stats` (`graph_memory_usage`) and `GET _cat/indices?v`.

Index settings are created by the suite. For a single node, 1 primary shard and 0 replicas per
index are enough; quantised vectors (`fp16`, or `"mode": "on_disk"`) reduce the k-NN memory
by a factor of 2 to 32 at a small cost in recall.

## Operating notes

- **This is an example, not a hardened production setup.** All ports are published on all
  interfaces, Open WebUI and OpenSearch use self-signed certificates, and the reranker, the
  embedding service and the LLM have no authentication. Docker-published ports bypass host
  firewalls such as `ufw`; to keep a service local, publish it as `127.0.0.1:<port>:<port>`.
- `open-webui:main` and `llama.cpp:server` are moving tags. Pin versions for reproducible setups.
- Stop everything with `docker compose down`. Data stays in the Docker volumes;
  `docker compose down -v` deletes it, including the index.

## License

The files in this repository are licensed under the [Apache License 2.0](../LICENSE), see also
[NOTICE](../NOTICE). This covers only the configuration and code in this example (Compose file,
Dockerfiles, nginx configuration and the reranker service).

The RheinInsights Retrieval Suite is proprietary software. It is not part of this repository
and requires a license from [RheinInsights GmbH](https://www.rheininsights.com).

## Third-party components

This repository does not contain or redistribute third-party software or models. Docker pulls
the images and the services download the models when they start; each remains under its own
license. Check these before using the setup commercially:

| Component | Used by | License |
|---|---|---|
| [OpenSearch](https://github.com/opensearch-project/OpenSearch) | `opensearch` | Apache-2.0 |
| [PostgreSQL](https://www.postgresql.org) | `postgres` | PostgreSQL License |
| [Open WebUI](https://github.com/open-webui/open-webui) | `open-webui` | Open WebUI License (BSD-3-Clause with a branding clause) |
| [llama.cpp](https://github.com/ggml-org/llama.cpp) | `embedding`, `llm` | MIT |
| [nginx](https://nginx.org) | `webui-tls` | BSD-2-Clause |
| [nomic-embed-text-v2-moe](https://huggingface.co/nomic-ai/nomic-embed-text-v2-moe) | `embedding` (default model) | Apache-2.0 |
| [mmarco-mMiniLMv2-L12-H384-v1](https://huggingface.co/cross-encoder/mmarco-mMiniLMv2-L12-H384-v1) | `reranker` (default model) | Apache-2.0 |
| [Gemma 4 E2B / E4B](https://huggingface.co/google/gemma-4-E2B-it) | `llm` | Apache-2.0 |
| PyTorch, sentence-transformers, FastAPI, Uvicorn, Gunicorn, einops | `reranker` image | BSD-3-Clause, Apache-2.0, MIT |
| [Eclipse Temurin](https://adoptium.net) | `suite` base image | GPL-2.0 with Classpath Exception |
| Python | `reranker` base image | PSF License |

If you set a different model in `.env`, check its license on its Hugging Face page. Some
rerankers, for example `jinaai/jina-reranker-v2-base-multilingual`, allow non-commercial use only.
