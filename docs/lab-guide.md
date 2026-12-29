# Deployment and recovery guide

This is a record of the private workflow. The public edition deliberately disables its Azure account adapter. Do not remove that guard to run the examples.

**Scope.** This Windows workflow targets one empty, authorised student sandbox in France Central. It deliberately rejects other scopes. Use the local exercise elsewhere. The example code is fictional. Never run raw Terraform stateful commands from the checkout. The backend path is supplied at initialisation and the default CLI environment does not have it.

## A · Rehearse locally

Use the [first run](../README.md) and optional checks. Expect a 503 only during the middle run, with version 1.0.0 throughout. If the middle check is green, inspect the fixture and restart the process. If all requests fail, check the interpreter, port and startup error before diagnosing readiness. Stop the process or remove the disposable container, restore the default and rerun. Keep only the response sequence and test counts. [Recorded results](verification.md) cover these checks.

## B · Approval and foundation

1. **Confirm scope.** Start with an empty account inventory and a protected local directory at `%LOCALAPPDATA%\AzureLabs\readiness-lab`. Restrict inherited permissions to the operator, SYSTEM and administrators. Verify disk encryption independently. The deployment host ACL was verified but its encryption status could not be read. Use Windows Azure CLI with the intended account already active, Terraform 1.16.6 and the project virtual environment. Keep the CLI defaults out of resource selection. Pass the subscription and group explicitly to every applicable command. Check allowed policy locations and credits separately. Stop on any mismatch.
2. **Prepare the foundation.** Store only `lab_code = "cedarpond84"` (replace with a unique code), `region = "francecentral"` and `stage = "foundation"` on separate lines in private foundation.tfvars. Run these from a clean PowerShell terminal.

```powershell
$py = '.\.venv\Scripts\python.exe'
& $py tools/scope.py
& $py tools/rates.py
& $py tools/plan.py
& $py tools/plan.py review
powershell.exe -NoProfile -File tools/Rehearse.ps1
```

Stop at the first failure. Scope checks require Owner and unoccupied environment quota. Inspect the saved plan privately. Require the five expected additions, correct names, references, logging and registry controls. Account for unknown values and public registry connectivity. See the [cost model](costs.md). The review command checks selected properties only. The rehearsal temporarily schedules a read-only inventory and workspace check. It cannot guarantee continued login, power or connectivity.

3. **Apply only after review.** Keep the workstation powered, signed in and connected. Confirm authorisation, pricing, availability and the [closure procedure](cleanup.md). Keep exactly one approved foundation plan. Archive superseded plans outside the active directory. With the rehearsal less than 30 minutes old, `& $py tools/session.py` registers the minute-80 fallback and applies that saved plan. Session creation is exclusive. Check inventory against state. Never restart the session to recover an interrupted apply. Record UTC evidence and check both regional and environment-level consumption quotas before continuing.

## B · Access and image

4. **Separate responsibilities.** Have the authorised access owner confirm the narrowly scoped grants before proceeding. With the configured legacy registry permission mode, use `AcrPush` for the separate build principal and `AcrPull` for the app's user-assigned identity on this one disposable registry only. This run used the existing Owner publisher without an extra grant. The operator needs permission to attach that identity and manage the lab resources. No subscription-wide grant is prescribed. Verify the registry permits ARM audience tokens. **Expect** two distinct principals, no admin passwords, no pull identity write permission. **If ABAC is required** stop and redesign using repository-scoped Reader and Writer roles with appropriate conditions. If permissions have not propagated, wait within the time limit, then stop. Reverse any new grants through their owner if abandoning. **Keep** role names, scope type and verification result only.

5. **Build and push.** Use an isolated, temporary Docker configuration and the approved builder's short-lived Entra session. Obtain the login server from the foundation output. Use `az acr login --name <registry> --subscription <verified-id>` with the dedicated registry name. From the repository root build for Linux amd64, test locally, tag as `<server>/readiness-lab:1.0.0-r2` and push that unique tag once. Do not overwrite an existing tag. For example, after the local container test and before removing the image, use `docker tag readiness-lab:1.0.0-r2 <server>/readiness-lab:1.0.0-r2` and `docker push <server>/readiness-lab:1.0.0-r2`. **Expect** the push manifest digest to match the registry's tag details. Compare both with `docker buildx imagetools inspect <server>/readiness-lab:1.0.0-r2`. **If different** stop, check platform and manifest versus image ID, then review a new version. End the builder session, remove temporary authentication material and arrange revocation of push access. **Keep** version and manifest digest privately.

6. **Add the app.** After verifying the registry and permissions, save just the confirmed sha256 digest in private `verified.digest` (ASCII). Run `& $py tools/rollout.py baseline`. This generates private app inputs and applies only after scoped checks. **Expect** one addition only. Verify the full digest reference, attached identity, registry identity, internal ingress, target port, probes and replica limits before applying. Check revision provisioning and successful pull events against the configured identity and image, with no registry password. **If blocked** distinguish authentication, missing manifest and architecture errors. Check the identity attachment and role scope before retrying. Do not enable registry admin. To roll back an existing app, review a plan with the previous good digest. Switching back to foundation proposes deleting the app. **Keep** counts, digest match and sanitised pull outcome.

## B · Diagnose and recover

7. **Establish a baseline.** In the running replica's authorised console, run the following Python command for each path. Replace the base URL with the internal HTTPS FQDN from the same environment to test ingress separately. Keep certificate verification enabled. **Expect** 200, ok and 1.0.0. **If loopback works but HTTPS fails** inspect internal DNS, traffic, port and ingress. Do not expose a public route. Never infer routed availability from loopback. Continue only with isolated replica diagnostics if the route fails. Restore the last reviewed settings or clean up. **Keep** both route outcomes and a matching revision timestamp.

```sh
python -c "import urllib.request as u; print(u.urlopen('http://127.0.0.1:8000/health',timeout=5).read())"
python -c "import urllib.request as u; print(u.urlopen('http://127.0.0.1:8000/version',timeout=5).read())"
```

8. **Inject one fault.** Review system and console logs first. Only after collecting both baseline paths and checking time, run `& $py tools/rollout.py fault` for a reviewed in-place flag change. **Expect** the candidate replica's `/health` to return 503. In single revision mode the previous ready revision may still serve traffic. Correlate the candidate's system probe failures and console access status with the one changed value. Use the revision selector in Log stream or filter `ContainerAppSystemLogs` and `ContainerAppConsoleLogs_CL` by time and revision in Log Analytics. **If there is no 503** check revision selection, ingestion delay, image pull and process start. A failed rollout may time out in Terraform. Do not wait beyond the cleanup reserve. **Keep** one redacted diagnostic clue and the observed route behaviour.

9. **Recover.** Use `& $py tools/rollout.py recover` to restore `simulate_failure = false` with the original digest. Refresh through a new reviewed plan, accounting for partial changes. Apply only the approved correction. **Expect** a ready active revision, both endpoints healthy over both routes and fresh successful logs. **If still unhealthy** inspect the active revision and event times, verify state against the portal, then stop and seek review or approved teardown. **Keep** the before/after comparison and any unresolved issue in a private copy of the [evidence log](evidence-log.md).

10. **Close the lab.** Follow the [cleanup checklist](cleanup.md). Verify authorisation for exact lab deletions. Record remaining charges and a follow-up owner even if the resource inventory is empty.

## References to recheck before use

- [AzureRM 4.81.0 app](https://github.com/hashicorp/terraform-provider-azurerm/blob/v4.81.0/website/docs/r/container_app.html.markdown) · [registry](https://github.com/hashicorp/terraform-provider-azurerm/blob/v4.81.0/website/docs/r/container_registry.html.markdown) · [environment](https://github.com/hashicorp/terraform-provider-azurerm/blob/v4.81.0/website/docs/r/container_app_environment.html.markdown) · [Terraform validation](https://developer.hashicorp.com/terraform/cli/commands/validate)
- [Registry authentication](https://learn.microsoft.com/en-us/azure/container-registry/container-registry-authentication) · [Role directory](https://learn.microsoft.com/en-us/azure/container-registry/container-registry-rbac-built-in-roles-directory-reference) · [Managed identity pulls](https://learn.microsoft.com/en-us/azure/container-apps/managed-identity-image-pull)
- [Ingress](https://learn.microsoft.com/en-us/azure/container-apps/ingress-overview) · [Replica console](https://learn.microsoft.com/en-us/azure/container-apps/container-console) · [Probes](https://learn.microsoft.com/en-us/azure/container-apps/health-probes) · [Revisions](https://learn.microsoft.com/en-us/azure/container-apps/revisions)
- [Log streaming](https://learn.microsoft.com/en-us/azure/container-apps/log-streaming) · [Log Analytics](https://learn.microsoft.com/en-us/azure/container-apps/log-monitoring) · [Retention](https://learn.microsoft.com/en-us/azure/azure-monitor/logs/data-retention-configure)

## Tested workflow and limitations

The Windows wrappers use the installed Azure CLI Python runtime. They target a single dedicated lab. Verify CLI compatibility before reusing them. `tools/live.py publish` checks the environment and registry, grants the runtime identity AcrPull and publishes the reviewed tag with the current privileged session. It does not create a builder identity. If quota data is empty, record unknown capacity and evaluate the risk before rolling out. Do not reuse a tag.

For monitoring, run `& $py tools/observe.py baseline` and `& $py tools/probe.py baseline`. Use a new evidence label after each transition. The console helper uses the Azure CLI 2.82 transport and checks the exact app and environment domain. Inspect results even when the process exits successfully. A 404 is a failed route check. `--plan-only` on the rollout tool creates a preview. A normal invocation creates and verifies its own fresh saved plan.

For a new run, confirm the effective mode is WorkloadProfiles with only Consumption before publishing. See the [routing comparison](connectivity.md). Never apply the provider change over existing managed infrastructure without reviewing state ownership and replacement effects.

When Azure supplies an implicit profile, compare the live profile type and scaling limits. Reconcile only verified defaults with a privately reviewed refresh-only plan using the same backend. Never ignore other drift. During the exercise, a provider read returned null scaling intervals, no explicit traffic weights and an empty HTTP scheme. The comparison accepts only the declared defaults on the same one-replica app.

Before teardown run `& $py tools/revoke.py` when the lab grant exists, then follow [cleanup](cleanup.md). Use `tools/verify_closure.py` and `tools/billing.py` after closure. The optional BillingChecks.ps1 registers two local read-only checks. It requires the original checkout and Windows sign-in to remain available.
