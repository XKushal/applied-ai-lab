# applied-ai-lab

Use Python 3.13 (matching the Docker image) and the committed uv lockfile:

```sh
uv sync --frozen
uv run pytest
```

The regression tests exercise the API lifespan, request validation, SSE responses,
and a temporary local vector store without an LLM API call or embedding-model download.

## Dependency security

The dependency refresh addresses the available patches for the 90 Dependabot alerts
found in December 2026. Four ChromaDB 1.5.9 advisories remain without a published
patched release: two critical code-execution flaws and two high authorization flaws.
They are intentionally left open, not dismissed:

- [CVE-2026-45829](https://github.com/advisories/GHSA-f4j7-r4q5-qw2c)
- [CVE-2026-45833](https://github.com/advisories/GHSA-36p7-vc44-83pf)
- [CVE-2026-45830](https://github.com/advisories/GHSA-2wm9-hf6c-p5cr)
- [CVE-2026-45831](https://github.com/advisories/GHSA-xph7-9rjv-w5fr)

The examples use embedded `PersistentClient` storage and do not run a Chroma HTTP
server. Keep that deployment model; do not expose a Chroma server or enable remote
model code while these advisories remain unresolved. This limits exposure to the
reported server paths but does not patch the installed package. A released upstream
fix or a separately reviewed vector-store migration is still required.
