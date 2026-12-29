# Why a successful Terraform apply was insufficient

A running process can answer version requests while failing its readiness contract. To isolate that distinction, this student lab used one digest-pinned FastAPI image and a single startup flag. Codex implemented and operated the exercise with the owner's authorisation. The owner reviewed subscription eligibility, regional policy and spending limits.

## Build the infrastructure in two steps

A newly created registry contains no application image. Deploying a placeholder would add an unrelated build and rollout. The foundation created five resources, then the authorised operator published a tested version. The second plan used its registry manifest digest. A user-assigned identity had registry-scoped pull permission before the app existed.

Azure returned a Consumption profile that had been omitted from the initial Terraform definition. Planning the app would also have modified the environment. After checking the live profile and empty tag maps, the operator declared the profile explicitly and used a refresh-only reconciliation. The new app plan contained one addition. The [guide](lab-guide.md) records how to preserve a single state during this process.

## Compare three sources of evidence

The control plane accepted both configuration updates. Direct probes inside the replica showed the expected readiness failure and recovery while version stayed constant. Log Analytics captured 16 health 503s in the final 100-line sample. The app's internal HTTPS address returned 404 even at baseline. That result prevents a claim of end-to-end service recovery. The [timeline](incident-report.md) separates verified application behaviour from routing and system-log gaps.

## Close the exercise

The operator revoked the temporary grant, reconciled inventory with six managed objects and applied the verified destruction plan. Active resources and groups were empty about 35 minutes after the start. A recoverable workspace and delayed cost data remained. A stronger production design would separate publishing credentials, protect the deployment environment and verify the route from an independent client before promotion.

## Close the routing gap

A [second controlled deployment](connectivity.md) reproduced both 404s from an independent client. Selecting WorkloadProfiles explicitly, retaining Consumption and redeploying the same digest restored both HTTPS paths. Correlating the client checks with API logs proved delivery. In a deployment pipeline I would require both a ready revision and a successful internal client test before promotion.
