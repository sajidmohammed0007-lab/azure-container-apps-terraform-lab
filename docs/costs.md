# Planned spend in GBP

**Planning worksheet.** Enter dated rates for the intended offer, currency and region from the [Azure pricing calculator](https://azure.microsoft.com/en-gb/pricing/calculator/). Review the calculation privately with the budget owner. Do not commit a completed worksheet, account details or invoices.

| Input | Private value |
| --- | --- |
| Rate date, region, offer, VAT treatment | ____ |
| Start, absolute stop and time reserved for cleanup (UTC) | ____ |
| Maximum approved spend £ and approver | ____ |
| Expected duration including cleanup, hours H | ____ |
| Conservative simultaneous revisions R | ____ |
| Requests N, ingestion G GB, egress E GB | ____ |
| Alert thresholds, recipients and manual check times | ____ |

| Meter | Estimate before discounts | GBP |
| --- | --- | ---: |
| Basic registry | Billable days or partial units × local rate, plus excess storage | ____ |
| Consumption compute | 3,600 × H × R × (0.25 × active vCPU-second rate + 0.5 × GiB-second rate) | ____ |
| Requests | N / 1,000,000 × price per million, respecting billing units | ____ |
| Log Analytics | G × ingestion rate plus retention, queries or export where applicable | ____ |
| Network and other | E × transfer rate plus applicable network, environment and monitoring charges | ____ |
| Contingency | Price a delayed teardown and extra revision overlap, then include applicable tax | ____ |
| Upper estimate | Sum of all rows. Compare with approved maximum | ____ |

Use active rates as a conservative starting point. Check billing granularity, idle eligibility, allowances already used and any minimum charge. A replica remains allocated even without traffic. Repeat the estimate for the latest plausible cleanup time. Reject an uncertain estimate or one without headroom. Set a separate timer. Budget notifications can arrive late and do not halt resources. Start the [cleanup checklist](cleanup.md) before the deadline.

Recheck [Container Apps billing](https://learn.microsoft.com/en-us/azure/container-apps/billing), [registry pricing](https://azure.microsoft.com/en-gb/pricing/details/container-registry/), [monitor pricing](https://azure.microsoft.com/en-gb/pricing/details/monitor/) and [budget behaviour](https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/tutorial-acm-create-budgets).

## France Central sensitivity analysis

Public retail lookup on 28 December 2026 via [Microsoft's Retail Prices API](https://learn.microsoft.com/en-us/rest/api/cost-management/retail-prices/azure-retail-prices) using `python tools/rates.py` returned £0.127 per Basic registry day, £2.1045 per GB paid Analytics Logs ingestion and £0.305 per million requests. The GBP API rounded per-second rates to zero. The USD feed confirmed the calculator inputs of USD 0.000024 per vCPU-second and 0.000003 per GiB-second with £0.76 per dollar assumed for sensitivity only. One fully active replica costs £0.02052 per hour at those inputs.

| Scenario | Active replica hours | Logs GB | Model GBP |
|---|---:|---:|---:|
| Normal two hours | 2 | 0.02 | 0.213 |
| Failed candidate for 15 minutes | 2.25 | 0.05 | 0.282 |
| Two revisions for two hours | 4 | 0.10 | 0.423 |
| Delayed removal, two revisions for 24 hours | 48 | 0.25 | 1.641 |

Each row includes a full registry day and 10,000 requests. Assume one small image within included storage, no exported logs and no cross-region traffic. Allow £0.30 for transfer, storage or rounding and stress the total by 20% for tax and rate uncertainty. The last row then reaches £2.33. A further GB of logs would breach the ceiling. Check ingestion, active revisions and elapsed time throughout. Do not wait for a billing alert. Thirty days is a workspace configuration. Check the effective table retention and any billable extension separately.

## Actual session

The first-attempt window was 22:59:13 to 23:33:51 UTC on 28 December 2026. A full registry day, one active replica for the entire 35 minutes, 0.02 GB logs and 10,000 requests model to about £0.18 before contingency. These are hypothetical quantities. Cost Management returned zero daily rows at closure. There is no confirmed actual total. Separate read-only checks are scheduled for +24 and +48 hours. Review usage and the final statement after settlement. One deleted workspace remained recoverable.

## Combined estimate · 29 December 2026

The connectivity exercise ran from 00:12:52 to 01:06:22 UTC. Rounding both sessions up to 35 and 54 minutes and charging one and two replicas respectively throughout gives 143 replica-minutes. At £0.02052 per replica-hour, two full registry days, 0.04 GB ingestion and 20,000 requests, the model gives £0.049 + £0.254 + £0.084 + £0.006 ≈ **£0.39** before contingency. This example assumes no free allowance and uses illustrative volumes. It is neither a meter reading nor an upper bound. The combined spending limit was £3. Neither closure query returned posted charges. Compare both group ledgers with the final statement before reporting actual costs.
