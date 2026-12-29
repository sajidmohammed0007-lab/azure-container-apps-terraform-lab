# Local verification · 28 December 2026

The [README](../README.md) contains the commands. Tests used a disposable Python environment on Windows x64 with Python 3.12.10, pytest 9.2.0 and FastAPI 0.170.0. Package installs used hashed wheels. Terraform was 1.16.6 with signed AzureRM 4.81.0, locked for Windows and Linux amd64. No backend or Azure session was used.

| Check | Local result |
| --- | --- |
| pytest | 8 passed, 0 failed, 0 skipped. Also passed with warnings treated as errors. |
| Loopback Uvicorn | 3 starts, 6 of 6 response checks passed |
| Linux amd64 image | Docker 28.5.2 in a temporary WSL namespace, pinned Python 3.12 slim base, build passed |
| Container exercise | 3 of 3 UID checks passed, 6 of 6 responses matched, 0 containers left |
| Terraform | Recursive format check, backend-disabled init with read-only lock and validate passed |
| Workflow | YAML parsed, two isolated jobs, read-only contents permission, action revisions pinned |
| Documentation | Relative links checked, Mermaid parsed and previewed locally with an SVG renderer |

Both HTTP checks produced this sequence. The 503 is an expected assertion.

```text
/health 200 {"status":"ok"}
/version 200 {"version":"1.0.0"}
/health 503 {"status":"not_ready"}
/version 200 {"version":"1.0.0"}
/health 200 {"status":"ok"}
/version 200 {"version":"1.0.0"}
```

## Findings and boundaries

The installed desktop engine was stopped. A disposable Linux engine provided a separate local test environment. Its legacy builder used host networking for dependency downloads. The test containers ran with networking disabled apart from loopback. The startup command bound Uvicorn explicitly to loopback, so the default all-interface container listener and external routing remain untested. An initial client deprecation warning led to a switch to direct HTTPX ASGI transport. A YAML parsing error in the pip command was fixed by quoting the command.

**At the original local checkpoint** — hosted Actions and GitHub diagram rendering, live plan, deployment, identity and ingress checks, platform fault drill, billing and teardown. Local validation checks syntax and provider schema. It cannot establish available capacity, role propagation, policy compliance or cost.

## Dependency review

The two `.in` files are inputs. The corresponding `.txt` files are complete hash locks. To update deliberately, use `uv pip compile requirements.in --universal --python-version 3.12 --generate-hashes --no-header --no-annotate --only-binary :all: -o requirements.txt` and repeat with `requirements-test.in` and `requirements-test.txt`. Review versions and hashes together before rebuilding. Initial resolution used uv 0.12.5.

- MIT covers FastAPI, Pydantic, pydantic-core, annotated-doc, annotated-types, anyio, h11, iniconfig, pluggy, pytest and typing-inspection.
- BSD licences cover Starlette, Uvicorn, Click, Colorama, HTTPX, httpcore, idna and Pygments. Other metadata lists Apache-2.0 for opentelemetry-api, Apache-2.0 or BSD-2-Clause for packaging, PSF-2.0 for typing-extensions and MPL-2.0 for certifi.
- The checkout and Python setup actions use MIT. Terraform setup and AzureRM use MPL-2.0. The Terraform CLI uses the Business Source License 1.1. These tools are referenced separately.
- No dependency code, base image or provider binary is distributed here. Review image contents, notices, updated terms and vulnerabilities before any distribution or operational use.

## Follow-up engineering checks · 28 December 2026

The original eight service tests and five new closure guard tests passed. Hosted CI passed the API, image and Terraform jobs. A live read-only plan returned the five expected foundation addresses with no updates or deletions. Registry name availability was checked at plan time. A one-shot scheduled task verified the student inventory and selected workspace. This did not execute destruction.

Trivy 0.77.0 flagged 87 high and two critical Debian package findings in the earlier local build, without fixed versions in the report. A pinned Alpine build reduced that to four high findings. Updating BusyBox and SQLite packages produced zero high or critical matches for OS or Python in the local revision tagged 1.0.0-r2. The scanner warned that the Alpine version was missing from its end-of-life list. Recheck support and rescan before distribution. The revised image passed the non-root three-start exercise without a host port. The API version remains 1.0.0.

The later live phase and closure are recorded in the [evidence index](evidence-log.md). Two additional drift tests brought the local suite to 15.

## Routing regression checks · 29 December 2026

The suite now covers 22 cases including rejection of Express mode, dedicated compute and an unexpected logging destination. The configuration pins AzAPI 2.14.0 alongside AzureRM. The [live comparison](connectivity.md) explains why the effective mode must also be inspected after provisioning.
