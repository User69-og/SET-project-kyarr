# Recovered results — multi-lead evaluation and 12-seed ensemble

Recovered verbatim from the executed Kaggle output pasted into the original project chat
(17 August), because neither notebook's output was kept in this folder. Numbers are RMSE in mm
against **WRF rainfall** on the held-out test window. CIs are 95 % bootstrap intervals (2000
resamples over test timesteps) on RMSE(baseline) − RMSE(model); `*` = lower bound above zero.

Configuration for both: DEF (joint CNTL+DA training, motion channels, gain calibration).

## 1. Multi-lead evaluation — 4-seed ensemble

Inputs fixed at t−9 h … t; only the target moves out. τ and gain refitted on validation at each
lead. `n` shrinks because targets run past the end of the record.

### CNTL

| Lead | n | Eulerian | Advected | Model | vs Eulerian | vs Advected |
|---|---|---|---|---|---|---|
| +3 h | 24 | 6.398 | 5.850 | 5.155 | [+0.80, +1.69] * | [+0.05, +1.28] * |
| +6 h | 23 | 9.290 | 8.346 | 7.698 | [+1.17, +2.00] * | [−0.18, +1.40] |
| +9 h | 22 | 10.603 | 9.847 | 7.933 | [+2.29, +3.07] * | [+1.23, +2.59] * |
| +12 h | 21 | 11.343 | 10.700 | 8.290 | [+2.68, +3.48] * | [+1.67, +3.11] * |

### DA

| Lead | n | Eulerian | Advected | Model | vs Eulerian | vs Advected |
|---|---|---|---|---|---|---|
| +3 h | 24 | 5.969 | 5.690 | 5.807 | [−0.47, +0.85] | [−0.79, +0.57] |
| +6 h | 23 | 8.038 | 7.392 | 7.387 | [+0.17, +1.15] * | [−0.83, +0.73] |
| +9 h | 22 | 9.144 | 8.342 | 7.529 | [+1.04, +2.18] * | [−0.00, +1.58] |
| +12 h | 21 | 9.850 | 9.070 | 7.558 | [+1.68, +2.90] * | [+0.88, +2.12] * |

Degradation +3 h → +12 h on CNTL: Eulerian +77 %, advected +83 %, model +61 %.
DA +9 h vs advected rounds to zero from below — treat as not significant.

## 2. +3 h held-out ensemble — ensemble-size curve to 12 seeds

| Seeds | CNTL | DA |
|---|---|---|
| 1 | 5.7591 | 6.0696 |
| 2 | 5.1574 | 5.7326 |
| 4 | 5.2143 | 5.9240 |
| 8 | 5.2502 | 5.8486 |
| **12** | **5.1756** | **5.7564** |
| Eulerian persistence | 6.3976 | 5.9687 |
| Advected persistence | 5.8498 | 5.6898 |

12-seed CIs:

| | vs Eulerian | vs Advected |
|---|---|---|
| CNTL | [+0.774, +1.698] better | [+0.023, +1.276] better — marginal |
| DA | [−0.426, +0.903] not significant | [−0.740, +0.624] not significant |

The preceding 4-seed evaluation gave CNTL vs advected [−0.027, +1.232] — not significant. The
12-seed run moved the lower bound across zero by 0.05, which is the same size as the ±0.07
wobble in the curve above. The curve is flat from 2 seeds onward: **ensembling beyond two members
gives no systematic gain**, so the crossing is ensemble-draw noise, not an improvement.

## Consistency notes

- The multi-lead +3 h model value (5.155) and the earlier 4-seed held-out value (5.214) come from
  separate trainings of the same configuration; the gap is run-to-run variation of the size seen in
  the curve above.
- Held-out evaluations to date: 4-seed +3 h; 12-seed +3 h; multi-lead +3/6/9/12 h (new targets at
  6–12 h); single-experiment variants against IMERG (Table 7 of the draft).
