# Testing service-to-service HTTPS

The first lab measured healthy loopback responses and a 404 at the app FQDN. Loopback checks the server process. A request to the app from its own replica can also involve DNS, route selection and the platform gateway. Use a separate origin to test the intended [internal ingress boundary](https://learn.microsoft.com/azure/container-apps/ingress).

## Controlled comparison

1. Verify that the earlier deployment has an empty state and no active resources. Preserve its evidence, scheduled cost queries and empty state. Use a unique new lab code in a separate protected session. The private Windows workflow selects that session with `$env:READINESS_RUN = 'route'`. Keep the same selector and backend through closure.
2. Apply the reviewed five-resource foundation. Inspect effective workload profile and available capacity. Verify registry permissions and the digest. The route session adds the API and an ingress-free client, each with one 0.25 vCPU, 0.5 GiB replica. The client uses the same image and runs a sleeping process. There is no second registry, ingress or public endpoint.
3. Run `tools/probe.py self` to compare replica loopback and HTTPS. Run `tools/probe.py peer` from the operator shell to execute both GET requests inside the client replica. Verify the target hostname against the environment domain. Keep certificate verification enabled. Require 200, ok and version 1.0.0. Compare access records by UTC. A TLS handshake alone does not establish application routing.
4. For DNS failures, compare the ARM-reported FQDN and the environment suffix. A 404 with no corresponding application log is consistent with rejection upstream of the application. Record the result without attributing the rejection to a specific component unless corroborated. Never open public access as a diagnostic shortcut.
5. Revoke only the temporary grant. Compare seven IDs with state and review the deletion plan. Check empty state, live inventory, recoverable workspace and billing independently. The new session has its own closure record and cost tasks. Clear the selector when finished.

The original single-app workflow remains the default. The additional client is opt-in. The cloud account adapter is disabled in the public edition.

## What changed on 29 December 2026

| UTC | Observation |
|---|---|
| 00:12:52 | The second deployment window opened in France Central. |
| 00:19 | The API answered both loopback requests with 200. The API and the separate client both saw HTTPS 404 on both paths. |
| 00:32 | After replacing the environment, the management API reported WorkloadProfiles and 0 of 100 Consumption cores used before app deployment. |
| 00:35 | Both apps were healthy. The API allowed internal HTTPS only. The client had no ingress. |
| 00:38:04 | The client verified the certificate and received 200 with health ok and version 1.0.0. API loopback and self-HTTPS checks also passed. |
| 00:38:55 | A repeated pair of marked client requests appeared in the API access records with both statuses 200. |
| 01:06:22 | Empty state and active inventory confirmed. |

**Diagnosis.** A Consumption profile alone left the effective environment mode as Express in the reproduction. The reported hostname lacked the internal DNS label. A second origin ruled out self-calling as the sole cause. The locked AzureRM environment schema could not select the mode explicitly. The fix uses [the managed environment API](https://learn.microsoft.com/en-us/azure/templates/microsoft.app/2026-07-01/managedenvironments) through AzAPI for this resource alone. The provider receives the workspace key through its sensitive body. Keep all state and plans protected.

**Controlled change.** Reviewed plans removed both apps and the environment, retained the other four resources, created one WorkloadProfiles environment with only Consumption and recreated the two apps with the same digest. The new API hostname included the internal label. No public ingress, certificate bypass or new network service was needed. Rebuilding also changed the platform domain, so this comparison cannot identify the exact internal gateway failure or establish a general Express limitation.

**Measurement.** A console timeout occurred before requests ran. Initialising the terminal and waiting for the connection acknowledgement fixed the transport. The probe uses a version-specific CLI interface. A console timeout and an HTTP error are separate outcomes. The client response validates the payload. The matching API records independently establish delivery. This second session tested healthy routing only.
