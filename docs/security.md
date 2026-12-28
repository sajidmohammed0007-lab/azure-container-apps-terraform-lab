# Security and delivery boundaries

The app has internal ingress and no end-user authentication. Keep requests synthetic. The registry accepts authenticated traffic on its public endpoint. The environment has no dedicated private network. The runtime identity needs image reads only. A publisher with Owner access cannot demonstrate least privilege by adding AcrPush. Record any registry-scoped role assignment ID privately so only the new grant is revoked. Check the registry permission mode before choosing roles.

## Local controls

- The stateful Windows commands use a single local backend in an access-controlled directory outside Git. State, backup, plans and backend metadata may contain identifiers and secrets. Protect the volume and use a secured backup before mutation. ACL verification alone cannot establish disk encryption.
- Set explicit tenant and subscription context per Terraform process. Avoid inherited Terraform variables and CLI overrides. Never paste raw plans, log streams or command traces into issues. Treat a lost state file as an incident.
- An explicit resource-group provider safeguard prevents deleting a populated group through Terraform. Independent inventory checks reject unknown objects. The fallback needs a working Windows login, power, network, intact checkout and valid Azure session. Monitor execution until closure.
- The Docker context allows only the service, dependency lock and Dockerfile. The application runs as UID 10001. Alpine uses musl, so validate wheel compatibility on each build. The base is digest-pinned. Security upgrades use lower bounds and may change image bytes. Record the actual pushed manifest.

## Implemented CI

Manual dispatch runs separate API, Terraform and image jobs with read-only repository contents. Action references are pinned and checkout credentials are removed. The static audit checks selected file names, credential formats, links and infrastructure settings. Run Gitleaks on history and Trivy against the local image separately. Neither a string check nor a clean scanner result proves absence of vulnerabilities.

## Proposed CD only

Use a dedicated repository and protected environment subject in an Entra federated credential. Give only the deployment job OIDC token permission. Separate publisher, planning and applying identities, scope the publisher to the intended repository and restrict changes to the dedicated group. Keep access administration separate. Use a locked, encrypted shared backend with recovery controls after explicit migration review. Serialise runs per environment.

Build once, verify provenance, scan and promote the same digest. Review a private short-lived saved plan with the source revision and state serial. Require an environment reviewer before apply. Replan after drift. Verify internal probes and traffic before promotion. Roll back to the last healthy configuration and digest. Gate destruction separately against inventory. No federation, cloud credentials or deployment trigger are configured here.
