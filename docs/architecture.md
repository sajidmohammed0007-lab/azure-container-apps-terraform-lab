# Azure architecture

**Deployed and removed.** The diagram shows the [verified HTTPS route](connectivity.md) from the second exercise. The application has internal ingress. The environment itself has no custom private network. The Basic registry accepts authenticated connections on its public endpoint. This design would need a separate review for network isolation or sensitive data.

```mermaid
flowchart TB
  builder["Owner publisher"] -->|"Publish version tag"| registry["Basic registry"]
  identity["User-assigned identity"] -->|"AcrPull only"| registry
  subgraph env["WorkloadProfiles · Consumption"]
    client["Test client · no ingress"] -->|"HTTPS"| entry["Internal ingress"]
    entry -->|"Port 8000"| api["FastAPI replica"]
    probe["Readiness probe"] -->|"GET /health"| api
  end
  registry -->|"Image by digest"| api
  identity -.->|"Attached to app"| api
  api -->|"Console logs"| logs["Log Analytics"]
  env -->|"System events"| logs
```

## Read the diagram

1. **Foundation.** One dedicated group holds a registry, pull identity, workspace and environment. An authorised operator reviews access separately. Terraform creates no role grants.
2. **Image.** The lab used the infrastructure operator’s short-lived session to publish. A separate publisher is a production improvement. The platform uses the attached identity for the pull. Verify the repository digest before provisioning the app.
3. **Entry.** Only clients in this environment can use the internal app FQDN. The optional client is a second Container App using the same digest and pull identity with ingress disabled. Use the replica console for loopback and, after readiness, the same environment's HTTPS route. A workstation cannot test this ingress directly.
4. **Health.** A readiness probe checks port 8000 every ten seconds after a five-second delay. Three consecutive failures are configured, with a two-second timeout. The app uses single revision mode and one replica per revision (0.25 vCPU, 0.5 GiB). Rollout overlap can increase consumption.
5. **Observation.** Uvicorn writes access records to stdout. Correlate the affected revision's console records with platform events. Workspace retention is configured for 30 days. Confirm effective table policies and deletion behaviour. Keep query strings, request data and identifiers out of evidence.

See the [operator guide](lab-guide.md) for verification and rollback and the [cost worksheet](costs.md) for the consequences of keeping a replica running.

## Deployment dependencies

```mermaid
flowchart LR
  RG[Dedicated group] --> LA[Workspace]
  RG --> MI[Pull identity]
  RG --> ACR[Registry]
  LA --> ENV[Environment]
  ENV --> APP[Application]
  ENV --> CLIENT[Optional client]
  MI --> CLIENT
  ACR --> CLIENT
  MI --> APP
  ACR --> APP
  ACR -. verified manifest .-> APP
```

The dotted edge is an operational check. Terraform can build an image reference even if the manifest is absent.

## Image lifecycle

```mermaid
flowchart LR
  Source[Pinned base and wheels] --> Build[Linux amd64]
  Build --> Test[UID and HTTP checks]
  Test --> Push[Unique version tag]
  Push --> Check[Compare push receipt with registry]
  Check --> Digest[Deploy by digest]
  Digest --> Recovery[Reuse for recovery]
```

## Access boundaries

```mermaid
flowchart TB
  Operator[Infrastructure operator] -->|Manage resources| Group[Lab group]
  Operator -->|Attach| Identity[User assigned identity]
  Publisher[Publisher] -->|AcrPush| Registry[Lab registry]
  App[Container App] -->|Select| Identity
  Identity -->|AcrPull| Registry
```

Separate publishing is a design goal. If the operator uses Owner rights to push, the publisher has broader access than illustrated. A registry-scoped grant cannot reduce existing permissions.

## Diagnostic sequence

```mermaid
sequenceDiagram
    participant T as Terraform
    participant A as Candidate
    participant L as Log Analytics
    participant C as Internal client
    T->>A: Set LAB_READY to 0
    A->>L: Health response and probe events
    C->>C: Compare routed status with candidate
    T->>A: Restore original configuration
    A->>L: Check for fresh successes
    C->>C: Verify serving revision and version
```

This is a test design. The previous ready revision may continue serving throughout.
