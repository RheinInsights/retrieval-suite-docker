# RheinInsights Retrieval Suite – Docker examples

Docker Compose setups for running the [RheinInsights Retrieval Suite](https://www.rheininsights.com)
on a single machine. Each folder is a complete, independent example with its own README,
`docker-compose.yml` and `.env.example`:

| Example | Services | Use it for |
|---|---|---|
| [`opensearch/`](opensearch/) | Retrieval Suite, PostgreSQL, OpenSearch, Open WebUI, reranker, embedding service, LLM | Hybrid search and retrieval-augmented generation with OpenSearch, CPU only |
| [`copilot/`](copilot/) | Retrieval Suite, PostgreSQL | Retrieval Suite for Microsoft Copilot |

## Before you start: request the software and a trial license

The Retrieval Suite and its license are not part of this repository. Request them in the
[RheinInsights customer portal](https://www.rheininsights.com/en/customer-portal.php). Access is
approved by RheinInsights, which takes some time, so do this first. Once approved, you get the
release zip `rheininsights-retrieval-suite-<version>.zip` and the trial license through the portal.

## Getting started

```
git clone https://github.com/RheinInsights/retrieval-suite-docker.git
cd retrieval-suite-docker/opensearch      # or: copilot
```

Then follow the README in that folder. All Docker commands run inside the example's folder.

The examples use the same container names and partly the same ports, so run only one of them
on a machine at a time.

## License

The files in this repository are licensed under the [Apache License 2.0](LICENSE), see also
[NOTICE](NOTICE).

The RheinInsights Retrieval Suite is proprietary software. It is not part of this repository
and requires a license from [RheinInsights GmbH](https://www.rheininsights.com). Third-party
software and models used by the examples remain under their own licenses; see
"Third-party components" in the README of each example.
