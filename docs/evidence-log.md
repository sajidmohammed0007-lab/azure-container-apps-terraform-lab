# Evidence index

## Readiness exercise · 28 December 2026

Codex executed the live operations with the project owner's authorisation. The owner previously reviewed account eligibility and policy. Counts and observations below were transcribed from private plans, activity events, CLI results, application probes and query exports. Raw material stays outside Git. No portal screenshots were collected.

| Check | Observed result |
|---|---|
| Initial scope | Student sandbox, empty inventory, all five types supported in France Central, four registered providers |
| Foundation | Five creates only. Dedicated group, Basic registry, pull identity, workspace and environment matched state. |
| Registry | Admin and anonymous pulls disabled, ARM audience enabled, legacy permissions. Registry-only AcrPull verified. Existing Owner published the image. |
| Manifest | Linux AMD64 1.0.0-r2, UID 10001. Docker push and ACR tag lookup returned the same manifest digest. |
| App | Reconciled implicit Consumption profile. One addition, no other changes. Digest and identity checked, external ingress and insecure connections false. |
| Resources | 0.25 vCPU, 0.5 GiB, min and max one. Peak of 14 one-minute averages was 20 million nanocores and 188,581,888 working-set bytes. Replica metric returned no samples. |
| Diagnostics | Console and query evidence in the [incident report](incident-report.md). Environment usage responses contained no numeric Consumption quota. |
| Rollout | One app update per transition, no replacement. Direct health 200 → 503 → 200. Internal HTTPS 404 throughout. |
| Teardown | Six exact deletes. Role revoked and verified absent. Empty state, zero active groups and resources. One recoverable workspace. |
| Time | First attempt window started 22:59:13 UTC. Closure confirmed 23:33:51 UTC, about 34 minutes 39 seconds later. Fallback removed. |
| Billing | No rows at closure. Two local follow-up checks scheduled. Reconcile final charges separately. |

## Repeating the measurement

Keep a private UTC ledger linking each saved plan, app configuration, console check, query result, activity timestamp and closure result. Record the observed route alongside every status. Alias resources before sharing and strip identifiers, raw requests, file paths, account details and metadata. Review the [cleanup procedure](cleanup.md) even if a plan fails part-way.

## Access verification correction

The first version of the publishing helper incorrectly allowed an empty quota result to skip the grant-list assertion. The creation receipt, corresponding successful Activity Log write, scoped identity comparison and checked assignment before revocation independently established the permission. The helper now verifies the grant regardless of quota reporting. The actual publisher was Owner.

## Connectivity exercise · 29 December 2026

The [controlled comparison](connectivity.md) used five foundation resources and two apps. Both apps used the same ACR-verified image and registry-scoped pull identity. The replacement environment delivered 39 console records, 35 system records, 13 request groups and 11 chart rows in one query sample. Two marked HTTPS requests matched two successful API requests. These are sample counts, not traffic totals.

The temporary grant was revoked. The seven-delete plan partially completed before a provider timeout. A fresh three-delete plan completed cleanup. The lab had no remaining managed state, active groups, active resources or temporary grant. Its deleted workspace was recoverable. The fallback was removed and two read-only cost checks were scheduled.
