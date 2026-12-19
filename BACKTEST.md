# Delivery risk | Two decision points

**Pilot recommendation**  Compare the simple deadline rule with adjusted boosting on new data before using either score to contact customers. The raw checkout model overpredicts. At handoff the strongest probability benchmark is a simple rule. Boosting offers a useful ranking to test against that rule.

## Reconstructing information over time

The source records completed orders retrospectively. Within that eligible population, a promise becomes a usable label the day after its deadline. Each January–August 2018 fold fits on earlier expired promises only, then scores the next calendar month. Previously scored orders can enter future training only after their promise expires. June–August results are pooled across orders. The final window was inspected during earlier development. All additional comparisons are exploratory historical backtests.

The comparison assumes that recorded promise dates, seller allocations, postal centroids, cart totals and quantities reflect the information available at checkout. No immutable checkout log exists to verify this. Delivery outcomes, reviews, the actual arrival time and derived post-arrival durations are excluded from inputs. Arrival is used for eligibility and outcome construction. Completed-order selection, geographic approximations, unobserved cancellations and end-of-window censoring can bias results.

## Checkout | 18,603 orders, 672 late

The original frozen gradient booster ranked poorly and missed the fixed training-rate benchmark. The monthly logistic regression uses past-only distance imputation, a missing-distance flag, calendar, log transforms, state indicators and standardization. January–April validation with deadlines before June selected unadjusted logistic regression by Brier loss on 27,208 observations. May is excluded from model selection. The later models were explored after seeing historical results. No independent test claim is made.

| Approach | Brier ↓ | ROC AUC ↑ |
|---|---:|---:|
| Frozen training rate | 0.03668 | 0.500 |
| Original frozen booster | 0.04386 | 0.611 |
| Monthly prior 28-day rate | 0.03579 | 0.408 |
| Logistic regression | 0.04258 | 0.741 |
| Logistic with prior correction | 0.03610 | 0.678 |
| Recent cart centring | 0.03793 | 0.566 |
| Damped centring | 0.03592 | 0.495 |

The selected model captured 33.48% of late orders in its highest-risk tenth, up from 16.52% for the frozen model. Its mean forecast of 11.30% exceeded the observed 3.61%. The prior correction shifts the intercept using past 28-day expired promises and fitted risk on that set. Centring matches the same recent rate on the last 14 days of known carts with a slope of 1 or 0.5. No checkout variant beat the recent-rate baseline on probability loss.

## Carrier handoff | 18,808 orders, 567 late

This analysis groups by handoff month. Require purchase ≤ handoff < arrival and handoff date ≤ promise. A parcel already past its promise has no remaining prevention opportunity. The cohort differs from checkout. Never compare absolute loss across these populations as evidence that waiting improves decisions.

The histogram gradient booster adds elapsed dispatch time, handoff weekday, calendar days left and origin state. Multi-seller origin is labelled Multiple. A simpler benchmark estimates event rates in bands of remaining calendar days (0–2, 3–5, 6–10, 11–15, 16–20, 21–30, above 30), shrinking each towards the historical mean with weight 50. Both approaches receive the same optional odds correction. Multiply predicted odds by the prior 28-day late odds divided by expanding historical late odds. This assumes a prevalence change and can fail under changes in shipment mix.

| Approach | Brier ↓ | ROC AUC ↑ | Average precision ↑ |
|---|---:|---:|---:|
| Expanding rate | 0.03099 | 0.347 | 0.025 |
| Prior 28-day rate | 0.03031 | 0.376 | 0.026 |
| Days remaining | 0.03204 | 0.758 | 0.175 |
| Adjusted days remaining | 0.02777 | 0.708 | 0.155 |
| Boosting | 0.03217 | 0.799 | 0.257 |
| Adjusted boosting | 0.02851 | 0.724 | 0.167 |

Constant-within-month baselines can have pooled AUC below 0.5 when monthly rates move against predictions. Raw boosting gave the strongest ranking but excessive probabilities. Adjusted boosting improved on the recent-rate baseline in June and August, fell behind in July, and captured 199 of 567 late orders in its highest-risk tenth. That group had 10.58% observed lateness against 20.60% predicted. The adjusted deadline rule achieved the lowest pooled Brier loss.

A paired bootstrap resamples calendar weeks 3,000 times. The 95% interval for recent-rate Brier minus adjusted-boosting Brier is −0.00098 to +0.00423. Against the adjusted rule it is −0.00294 to +0.00149. Both include zero. Few weeks, dependence across folds and repeated exploration warrant caution. There is no production claim or measured benefit.

[Source](warehouse/rolling.py) · [Fold counts, deadlines, calibration deciles and intervals](proof/risk.json) · [Interactive results](https://nelsan-olist-marketplace-observatory.refreshingdate256.chatgpt.site/#delivery)
