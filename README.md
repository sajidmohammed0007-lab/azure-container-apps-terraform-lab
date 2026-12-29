# Azure Container Apps readiness lab

A small FastAPI service demonstrates what a failed readiness check looks like and how to recover without changing the image. **Deployed to Azure, exercised and torn down.** The first exercise restored replica readiness but exposed an internal HTTPS 404. A [second deployment](docs/connectivity.md) reproduced the 404 and verified both endpoints over HTTPS from a separate client after the environment was rebuilt. No cloud account is needed for the local exercise.

| Local and Azure loopback | Healthy | Fault injected | Restored |
| --- | --- | --- | --- |
| `GET /health` | 200 · ok | 503 · not_ready | 200 · ok |
| `GET /version` | 200 · 1.0.0 | 200 · 1.0.0 | 200 · 1.0.0 |

## Architecture

![Azure Container Apps design](docs/architecture.png)

Terraform creates an empty registry before the application so the first revision can use a verified digest. The app ran one 0.25 vCPU, 0.5 GiB replica per revision. Its pull identity, internal HTTPS route and HTTP readiness probe have distinct responsibilities. During a failed rollout, the previous revision might still serve requests. [Five editable diagrams](docs/architecture.md) trace the dependencies and diagnostic paths.

| Evidence | Result |
|---|---|
| First exercise | Five foundation creates, one app create, two app updates and six deletes |
| CI | API tests, smoke checks, provider validation and image build |
| Cost model | About £0.21 for two hours under the normal assumptions, £0.42 for full overlap |
| Runtime | Digest verified, registry-scoped pull, 16 observed health 503s in the final 100 console records |
| Connectivity retest | Internal HTTPS 200 on both paths, confirmed in API logs. System events and numeric quota available. |
| Closure | Both sessions ended with empty state and active inventory. Each workspace was recoverable at its closure. |
| Billing | About £0.39 modelled across both sessions. Final charges await posting. |

[Measured results](docs/evidence-log.md) · [Incident timeline](docs/incident-report.md) · [Cost assumptions](docs/costs.md)

The owner checked student eligibility and regional limits. Codex assisted with implementation and executed the authorised lab. This is a disposable exercise using synthetic requests. The original repository and raw evidence remain private.

**Public source edition.** The operator-specific cloud identity check is removed and cloud wrappers fail closed. Use the local checks below. The Terraform files describe real resources and must only be planned in a separately authorised sandbox.

## First run

Start in a fresh checkout with Python 3.12, pip and access to PyPI. In PowerShell run the following from the repository root. On Linux or macOS use `python3.12` for the first command and `.venv/bin/python` for the rest.

```powershell
python -m venv .venv
.venv/Scripts/python -m pip install --only-binary=:all: --require-hashes -r requirements-test.txt
.venv/Scripts/python -m pytest -q
.venv/Scripts/python smoke.py
```

Expect 22 passing tests (eight API and fourteen safety checks) and six responses matching the table. The smoke script starts and stops three loopback servers. The middle run loads `fixtures/not-ready.conf`. Only `LAB_READY=1` (the default) is healthy. Restoring that value requires a fresh process. To inspect the healthy API interactively run `.venv/Scripts/python -m uvicorn service:app --host 127.0.0.1 --port 8000` and open `http://127.0.0.1:8000/health`. Stop with Ctrl+C.

## Optional local checks

Use a disposable Linux Docker engine with registry and PyPI access. Check that the local tag below is free first. The smoke test starts three network-isolated containers, checks UID 10001 and probes loopback inside each. It overrides the listen address for this test. No host ports are published.

```sh
docker build -t readiness-lab:1.0.0-r2 .
python container_smoke.py
docker image rm readiness-lab:1.0.0-r2
```

With Terraform 1.9 or later in the 1.x series and access to the HashiCorp registry, check the proposed configuration. AzureRM 4.81.0 and AzAPI 2.14.0 are pinned. No Azure credentials are required.

```sh
terraform fmt -check -recursive infra
terraform -chdir=infra init -backend=false -input=false -lockfile=readonly
terraform -chdir=infra validate
```

For offline-lab cleanup, from this checkout only, run `Remove-Item -Recurse -Force -LiteralPath .venv, .pytest_cache, __pycache__, tests/__pycache__, infra/.terraform -ErrorAction SilentlyContinue` in PowerShell. Keep the provider lock. Never discard active lab state. The container script removes its own containers. After an interruption inspect `docker ps -a` and remove only the exact leftover test container.

## Review route

- [Local verification and dependency review](docs/verification.md)
- [Architecture and editable diagram](docs/architecture.md)
- [Case study](docs/case-study.md)
- [Deployment and recovery](docs/lab-guide.md) · [GBP worksheet](docs/costs.md) · [Evidence log](docs/evidence-log.md) · [Cleanup checklist](docs/cleanup.md)

The manually dispatched workflow has read-only access. See [security and proposed CD](docs/security.md), [monitoring queries](monitoring/README.md) and the [incident record](docs/incident-report.md). The Windows [workspace guide](VSCode-guide.md) covers local tasks. Cloud operation requires explicit sandbox access, quota and cost checks, an isolated backend and a rehearsed teardown. The [closure procedure](docs/cleanup.md) checks state and Azure separately. The service has no user authentication or real downstream dependencies. Keep it private and use synthetic requests only.
