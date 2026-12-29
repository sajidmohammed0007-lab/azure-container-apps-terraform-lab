# Revision diagnosis

These panels target the [documented direct Log Analytics schema](https://learn.microsoft.com/en-us/azure/container-apps/log-monitoring). The first workspace exposed the standard system table and a populated custom console table. The standard console table was empty. After recovery, the four panel queries returned 100 console rows, 0 system events, 22 request groups and 16 chart rows. The CLI system stream returned 400. Treat missing platform events as an evidence gap. Use only the dedicated workspace. Run each schema statement separately first. Confirm the column types and inspect one access line before relying on status parsing. Keep messages private.

1. Check revision provisioning, latest ready revision and traffic weights. Run events.kql. A failed pull precedes any application output. For a denied pull check attached identity, registry identity, token audience, role scope and propagation. For a missing manifest compare repository and digest. For a timeout check DNS and network access.
2. Use console.kql for Uvicorn startup and access lines. Compare requests.kql with system probe events by UTC and revision. Probe requests contribute to counts. Missing rows may indicate ingestion lag or a format change.
3. Readiness controls traffic eligibility. Liveness failures can restart a replica. Check restart counts before inferring a crash. Compare a candidate loopback request with the separately routed HTTPS response.
4. Use recovery.kql to compare minutes either side of rollback. Confirm sustained successes on the serving revision, same digest, version payload and traffic destination independently. A successful probe from an older revision cannot establish recovery.
5. Pair the chart with CPU, memory, replica and request metrics available in the app Metrics blade. Record units, aggregation and time range. No diagnostics export or additional resource is required for these query panels.

## Second deployment

The replacement environment populated both custom tables in schema.kql. The current events panel uses ContainerAppSystemLogs_CL and returned 35 events in the sample. For an independent delivery check, filter the console table by the exact API app name and a unique synthetic query marker in the request path. Compare the two matching access lines with client UTC, status and payload. The unmarked probe script checks status and body only. Keep the marker free of personal or account data.
