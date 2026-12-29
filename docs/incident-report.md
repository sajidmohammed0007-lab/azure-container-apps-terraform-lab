# Incident report | A successful update with an unready replica

**Controlled exercise · France Central · 28 December 2026 UTC**

Terraform accepted a configuration that made the running service return 503 for health. Version stayed at 1.0.0. Restoring the original flag with the same manifest restored readiness. The routed HTTPS check returned 404 before, during and after the exercise. That independent defect limits the impact assessment.

## Impact and detection

The exercise used synthetic requests and internal ingress. The last 100 console rows sampled after recovery included 16 health responses with status 503. They include probe and diagnostic traffic. No external outage, affected users or client error rate can be inferred. The control plane reported a successful write. The first evidence of failed readiness came from application access records.

| UTC | Observation |
|---|---|
| 23:12:31 | Initial app write succeeded. One running, healthy replica with traffic weight 100. |
| 23:14:52 | Loopback health and version both returned 200. Internal HTTPS returned 404. |
| 23:23:13 | Controlled update started. The image reference was unchanged. |
| 23:23:18 | Update succeeded. The observed template had LAB_READY set to 0. |
| 23:23:22.592 | First captured health 503 in the incident sample. |
| 23:23:28 | Revision snapshot reported Running, health None and traffic weight 100. |
| 23:25:42.611 | Last captured health 503 in the sample. |
| 23:25:49 | Recovery write started. |
| 23:25:53 | Recovery write succeeded with LAB_READY restored to 1. |
| 23:25:55 | ARM reported Healthy and Running with traffic weight 100. |
| 23:26:07–23:26:37 | Repeated health 200s, including a separate loopback verification of both endpoints. |

## Investigation and cause

The application reads LAB_READY once when creating the FastAPI instance. Only the exact string 1 enables readiness. A replica console check reproduced 503 with not_ready while version returned 200. This isolates the deliberate readiness condition from process exit or a missing image. Docker push and ACR agreed on the manifest. The application plans checked that same digest at each transition.

Single revision mode can leave a previous version serving. Here the API returned one revision name across snapshots with different creation timestamps. The readiness field was None during the fault. We could not demonstrate simultaneous revisions, traffic failover or a routed 503. Traffic weight describes configuration, not successful delivery.

The standard system table returned zero events, the custom system table was unavailable and the CLI system stream returned HTTP 400. Console logs, revision snapshots, direct responses and Azure Activity Log writes provided independent evidence. Repeated ten-second responses match the probe interval. Individual access lines do not identify the caller conclusively.

## Resolution and prevention

A fresh Terraform plan restored the flag. Both updates reasserted previously configured defaults that Azure omitted in readback. The comparison rejected unrelated changes. Terraform completed both writes without hitting the six-minute update timeout. Restored loopback responses, stable version, digest and fresh logs establish application recovery.

Require a routed canary check before claiming service availability. The [29 December retest](connectivity.md) restored internal HTTPS and demonstrated client-to-API delivery. It did not repeat the readiness fault. Keep certificate validation enabled. The replacement environment also exposed system records and numeric quota. For production, fail promotion when the application probe fails even if the control-plane write succeeds.
