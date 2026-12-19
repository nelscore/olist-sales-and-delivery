# Decision memo | Which corridor deserves a closer look?

**Recommendation**  Start a scan-level investigation on São Paulo → Rio de Janeiro. Keep São Paulo → São Paulo as a volume benchmark. Do not allocate budget on risk scores yet.

## Evidence

| Single-seller lane | Orders | Late | Rate | Mean transit | Mean billed freight |
|---|---:|---:|---:|---:|---:|
| SP → SP | 30,313 | 1,425 | 4.70% | 4.81 d | R$14.94 |
| SP → RJ | 8,048 | 1,147 | 14.25% | 12.94 d | R$23.19 |

The second lane has similar purchase-to-handoff time (3.42 vs 3.16 days) and much longer transit. Distance, product mix and promised windows differ. Obtain routing, attempted delivery, capacity and carrier data to distinguish mechanisms. Compare matched distance and weight bands within purchase week before attributing fault.

Across single-seller orders below 250 km, average billed freight is R$14.84 and 4.65% are late. At 1,500 km or more, billed freight reaches R$39.48 and 11.70% are late. Geography confounds this comparison. Higher charges alone do not establish better service.

## Customer impact

95,824 orders had scores. Late orders averaged 2.27 from 6,381 reviewed purchases. On-time orders averaged 4.29 from 89,443. The mean difference is −2.019 points (Welch 95% interval −2.058 to −1.979, p < 0.001). The numerical p-value underflows in the export. Repeated buyers, nonresponse and unobserved differences limit inference. Among text-bearing orders, 487 of 3,762 late orders and 753 of 35,186 on-time orders mention a possible delay. The keyword rule misses context and negation.

## Commercial context

2,801 of 93,350 observed buyers purchased more than once. Later cohorts have shorter observation windows. Use a fixed follow-up horizon before comparing acquisition quality. The leading 533 sellers account for the first 80% of item GMV. Start exception reviews with large exposures and examine rates within similar destinations.

## Scenario, not a financial result

At most 4,823 late orders would meet a 5% ceiling on 96,470 purchases. Closing the gap requires 1,711 successes. With perfect targeting, one contact at most per late order, an assumed 30% success rate and R$8 per contact, the expected-volume calculation needs 5,704 contacts and R$45,632. This optimistic exercise uses hindsight. It provides no verified return or guaranteed service level.

## Pilot design

First collect prospective order snapshots and intervention costs. Randomize eligible shipments within comparable lane and promise bands to standard handling or extra scan follow-up. Predefine late share as primary outcome and monitor billed versus actual cost, damage, cancellations, promise extensions and satisfaction. Wait for outcome maturity and estimate uncertainty by shipment cluster. Scale only after establishing incremental benefit and cost.

## Update on prediction timing

[Backtests at checkout and handoff](BACKTEST.md) show a ranking improvement at checkout and a lower Brier score than the recent-rate baseline for adjusted boosting at handoff. An adjusted days-left rule gave the lowest handoff loss. Use it as the first comparison in a future pilot. The week-level uncertainty intervals include zero.
