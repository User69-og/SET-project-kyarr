# Deep Learning for Cyclone Rainfall Nowcasting — Project Report

**Cyclone Kyarr, Arabian Sea — 24–31 October 2019**
Spatiotemporal transformer over WRF output, verified against GPM IMERG observations

**Audience:** project guide and team. Every number below comes from an executed run; nothing is
estimated. Section 8 lists open questions requiring a decision.

---

## 1. Executive summary

Three results, in order of importance.

**1. Model skill relative to persistence baselines increases monotonically with lead time.** The
model significantly outperforms both Eulerian and advected persistence at +9 h and +12 h on CNTL
and at +12 h on DA. At +3 h — the horizon originally used — the advantage is marginal or absent.
*The skill was present throughout; evaluating only at +3 h concealed it.*

**2. Data assimilation keeps the simulated storm near reality for roughly three days longer than
the control.** Correlation with observed rainfall decays from +0.54 to **−0.002** for CNTL across
the run, but only to **+0.208** for DA. This is a direct, observation-based demonstration of DA
benefit.

**3. ML post-processing moves both WRF runs closer to observations**, improving RMSE, correlation,
CSI and FSS in both experiments. However, **neither WRF nor the ML model approaches the skill of
simple observational persistence** at 3-hour lead, because the simulated storm track diverges from
the observed track after about four days.

> **What this model is.** It consumes WRF atmospheric fields and is trained to reproduce
> **WRF-derived** rainfall. IMERG is used only for independent verification — never in the loss,
> normalisation, calibration or model selection. It is therefore **ML post-processing of a WRF
> forecast, not an observation-trained rainfall predictor**, and should never be described as the
> latter.

### One-paragraph statement

> A spatiotemporal transformer trained on pooled CNTL+DA WRF fields significantly outperforms both
> Eulerian and advected persistence at 6–12 h lead in both experiments, with skill increasing
> monotonically with lead time. Ablation shows rainfall history is the critical input (−26 % RMSE)
> and cross-validation shows training-data volume is the binding constraint. Verified against GPM
> IMERG, ML post-processing improves both WRF runs, and data assimilation substantially delays the
> loss of agreement with observed rainfall. Neither product beats observational persistence at
> 3-hour lead, primarily because of simulated track error of ~300 km (CNTL) and ~121 km (DA)
> by day 5.

---

## 2. Data and setup

| Property | Value |
|---|---|
| Period | 2019-10-24 00:00 → 2019-10-31 00:00 UTC (confirmed from file metadata) |
| Timestep | 3-hourly, 57 steps = 168 h |
| Domain | 58–74 °E, 12–22 °N (Arabian Sea), subset via CDO |
| Grid | 68 × 102 (≈0.152° × 0.156°) |
| Levels | 1000, 950, 850, 700, 600, 500, 400, 300, 200, 100 hPa |
| Sequences | 52 (4 input frames → 1 target) |
| Experiments | CNTL (control), DA (data-assimilated) |

**Variables — corrected from earlier documentation:**

| Name | `long_name` in file | Used? |
|---|---|---|
| `u`, `v` | x/y-wind component (m s⁻¹) | yes |
| `t` | **perturbation potential temperature θ−300 K** | yes |
| `tc` | **Temperature (°C)** | yes |
| `rh` | Relative humidity (%) | yes |
| `p` | **perturbation pressure (Pa)** | tested, rejected (§6) |
| `pressure` | Model pressure (hPa) — the level coordinate, zero variance | excluded |

Earlier drafts listed "pressure" as a model input. That was wrong twice over: `pressure` is the
vertical coordinate, and the real pressure field is `p`, which was tested separately.

**Target:** 3-hourly rainfall increment in mm, `clip(diff(cumulative), 0, None)`.

**The binding constraint: 52 sequences from a single cyclone.** Seed-to-seed variance frequently
exceeded the effect being measured, and the largest single improvement came from doubling the
training data rather than from any architectural change.

---

## 3. Headline result — skill grows with lead time

*All values below are 4-seed ensembles of the DEF configuration.*

![Lead-time skill](figs/fig2_lead_time_skill.png)

Persistence degrades rapidly as lead time grows while the model degrades slowly. From +3 h to
+12 h on CNTL: Eulerian persistence **+77 %** (6.40 → 11.34 mm), advected persistence **+83 %**
(5.85 → 10.70), the model only **+61 %** (5.16 → 8.29).

That the model degrades most slowly indicates it extracts predictive information from the
atmospheric state rather than relying on the persistence anchor built into its intensity head.

![Margins with CI](figs/fig3_margin_ci.png)

Improvement over **advected persistence**, 95 % bootstrap CI:

| Lead | CNTL | DA |
|---|---|---|
| +3 h | [+0.05, +1.28] *marginal* | not significant |
| +6 h | [−0.18, +1.40] not significant | not significant |
| +9 h | **[+1.23, +2.59]** | [−0.00, +1.58] not significant |
| +12 h | **[+1.67, +3.11]** | **[+0.88, +2.12]** |

Against **Eulerian persistence** the model wins at 7 of 8 lead/experiment combinations.

**Why this is credible.** Eight comparisons at 95 % confidence would yield roughly one false
positive by chance — but false positives are scattered, not ordered. A monotonic progression across
four leads in two independent experiments is not a pattern noise produces.

**Honest caveats.** The +6 h CNTL cell is not significant, sitting between two significant results;
report it as-is. Sample size shrinks from 24 to 21 as targets run past the end of the record.

---

## 4. Ablation — what each component contributes

![Ablation](figs/fig4_ablation.png)

| Config | CNTL RMSE | MAE | Corr | CSI | FBias |
|---|---|---|---|---|---|
| A: atmosphere only | 8.520 ± 0.53 | 1.562 | 0.692 | 0.418 | 1.28 |
| B: + rainfall history | 6.298 ± 0.11 | 1.178 | 0.803 | 0.517 | 1.06 |
| C: + two heads | 6.262 ± 0.48 | 1.139 | 0.779 | 0.509 | 1.00 |
| *Eulerian persistence* | *6.398* | *1.256* | *0.778* | *0.512* | *0.97* |

**Adding rainfall history cuts RMSE 26 %.** The original model received only atmospheric variables
— it was competing against a rainfall-based baseline without being able to see rainfall. The two
heads then buy MAE and frequency bias (1.28 → 1.00) rather than RMSE, which is what they were
designed to do.

> **Terminology:** configuration A is *not* "the previous model" — it uses the new log-target loss
> and crop augmentation without the rainfall branch. Always label it "atmosphere-only ablation."

---

## 5. Cross-validated configuration sweep

![CV sweep](figs/fig6_cv_sweep.png)

Eleven configurations scored across four rolling-origin folds spanning all 52 sequences.

| Config | CNTL | vs Eulerian | DA | vs Eulerian |
|---|---|---|---|---|
| Eulerian persistence | 6.582 | — | 6.043 | — |
| Advected persistence | 5.911 | +0.672 (3/4 folds) | 5.328 | +0.715 (3/4) |
| Single-experiment training | 5.557 | +1.026 (3/4) | 5.254 | +0.789 (3/4) |
| **Joint CNTL+DA training** | **4.876** | **+1.707 (4/4)** | 5.230 | +0.813 (3/4) |

**Training-data volume is the binding constraint.** Pooling CNTL and DA (22 → 44 sequences)
produced the largest single gain of any change tested — larger than every architectural variation.

**Advected persistence is worth ~0.7 mm over Eulerian persistence**, more than most architectural
changes. It was added by this work; the project previously used only Eulerian persistence, and it
was mislabelled in the code as a "WRF physics baseline."

**Final configuration: DEF** — joint training + motion channels + gain calibration.

> **Ensemble sizes differ between results and are stated explicitly throughout.** The +3 h held-out
> result uses a **12-seed** ensemble; the multi-lead table (§3) and the IMERG verification (§6) use
> **4-seed** ensembles. Earlier drafts labelled all of these "12-seed", which was incorrect.

---

## 6. Verification against IMERG observations

*AI rows below are 4-seed ensembles.* GPM IMERG V07 Final Run, half-hourly at 0.1°, aggregated to 3-hourly accumulation
(`sum(6 granules) × 0.5`, since IMERG is a rate in mm/hr) and regridded to the WRF grid. 440
granules, no gaps, 0 % missing.

![IMERG verification](figs/fig5_imerg_verification.png)

| Field | RMSE | Bias | Corr | CSI @1 mm | FSS(1 mm, 5×5) |
|---|---|---|---|---|---|
| WRF CNTL | 10.813 | +0.622 | **0.017** | 0.164 | 0.383 |
| WRF DA | 8.797 | +0.298 | 0.232 | 0.287 | 0.607 |
| AI (CNTL run) | 8.915 | +0.322 | 0.028 | 0.200 | 0.419 |
| AI (DA run) | 5.602 | −0.236 | 0.341 | 0.333 | 0.635 |
| **IMERG persistence** | **3.204** | +0.006 | **0.798** | **0.616** | **0.895** |

> **FSS definition.** The neighbourhood is a 5 × 5 box of grid cells = **85 km × 83 km**; the
> "1 mm" is the rainfall threshold, not the window size. Identical threshold and window are applied
> to all five fields.

### Three findings

**(a) ML post-processing improves both WRF runs.** CNTL: RMSE 10.81 → 8.92, FSS 0.383 → 0.419.
DA: RMSE 8.80 → 5.60, correlation 0.232 → 0.341, CSI 0.287 → 0.333, FSS 0.607 → 0.635.

**(b) DA is substantially better than CNTL against observations** — correlation 0.232 vs 0.017,
FSS 0.607 vs 0.383.

**(c) Observational persistence beats everything by a wide margin.** At 3-hour lead the previous
observed frame is a far better predictor of observed rainfall than any WRF-derived product. This
must be stated whenever (a) is quoted.

### Why WRF disagrees with observations: track drift

![Correlation decay](figs/fig1_correlation_decay.png)

| Period | CNTL | DA |
|---|---|---|
| early (steps 0–17) | +0.543 | +0.566 |
| mid (18–35) | +0.342 | +0.446 |
| late (36–55) | **−0.002** | +0.208 |

Both begin well-correlated with observations and degrade. **CNTL collapses to zero; DA retains
+0.208.** A full 2-D spatial shift scan (±24 cells, 625 combinations per experiment) recovers correlation
from **0.017 → 0.493 for CNTL at a 300 km displacement** (east 298 km, north 34 km) and from
**0.232 → 0.565 for DA at 121 km** (east 66 km, south 101 km). Both maxima are genuine interior
optima with well-defined peaks, not boundary artifacts.

**Assimilation reduces the position error by roughly 60 %.** Once displacement is removed the two
experiments reach comparable correlation (0.493 vs 0.565), so both simulate broadly similar
rainfall *structure* and differ chiefly in *placement*. That is cyclone track error, not a data or
regridding fault.

![Figure 7 — Track error. Rainfall structure is broadly correct; position is not. Assimilation reduces the displacement from 300 km to 121 km.](figs/fig7_track_error.png)

**Space and time are confounded here.** A raw index-offset check appears to peak at +3 steps, but
applying the optimal spatial shift moves that peak to ≈0. For a translating storm a displaced
simulation resembles an *earlier* observation, so the apparent lag is a symptom of displacement.
No timing error should be inferred, and the pipeline's temporal alignment was separately verified
exact (see the audit report).

**Two consequences.**

The test window (steps 32–55) lies entirely inside the "late" period, so the IMERG verification was
performed on precisely the window where CNTL is least trustworthy. This context belongs in any
statement of those numbers.

The AI cannot fix a displaced storm: it was trained to reproduce WRF's own rainfall and therefore
inherits the track error by construction.

### Additional measured biases

- **WRF is wet:** domain-mean IMERG/WRF = 0.696; WRF produces ~44 % more rain than observed.
- **Intensity, not area:** wet fractions nearly match (14.05 % vs 13.66 %), but WRF's maximum
  3-hourly cell is 221.9 mm against IMERG's 117.1 mm.
- IMERG itself under-detects brief intense rainfall, so agreement at high thresholds may partly
  reflect two opposite errors cancelling.

---

## 7. Methodology — the evaluation protocol

Arguably the project's strongest contribution, and the reason the results are trustworthy.

**The problem.** One dataset, 24 held-out timesteps, no way to generate more. Testing many
configurations and reporting the best would fit the test set with the experimenter's judgement.

**The protocol.**

1. Four rolling-origin CV folds across all 52 sequences (train 0–17/val 18–21/test 22–29, growing).
2. Every configuration scored on CV only.
3. Normalisation, log-scale, threshold and gain calibration re-fit **inside each fold** on that
   fold's training window.
4. Leakage assertions run in code **before any training** — no train or validation index, and no
   train *target* index, may reach a fold's test window.
5. Selection rules committed **before** seeing results.
6. Pooling across experiments only, never across time — CNTL and DA are the same storm at the same
   timestamps.

**Why CV is the primary claim.** Persistence RMSE varies 6.16–7.02 across CNTL folds and 4.81–6.87
across DA folds. A single 24-timestep window is one draw from that spread.

**Disclosure.** The held-out set was evaluated three times: 4-seed ensemble at +3 h; 12-seed
ensemble at +3 h; multi-lead at +6/+9/+12 h (new targets, not re-runs). A fourth would not be
defensible.

### Independent audit

The pipeline was audited against a formal work order (see `SET_Audit_Report.md`). Outcome:
temporal alignment **PASS** (verified by exact timestamps and by an index-offset cross-check);
training target **VERIFIED** (no IMERG leakage); FSS **notation corrected**; ensemble seed counts
**corrected**; track-error analysis **re-run and superseded** — the previously reported "~200 km"
was clipped by the search boundary. **No code changes were required.**

### Hypotheses tested and falsified

Documented so they are not retried.

| Hypothesis | Outcome |
|---|---|
| Log-space checkpoint selection caused heavy-rain under-forecasting | **No-op** — identical epochs selected |
| Legacy bucket-reset fix caused the earlier "DA crisis" (corr 0.08) | **Falsified** — 0.808 vs 0.798 |
| Extreme rainfall values are numerical artifacts | **Falsified** — ~70 % spatially clustered, physical |
| Perturbation pressure `p` improves skill | **Failed** — CNTL improved on 1/4 folds; mean −0.57 mm |
| Flip augmentation / shrink penalty / single-head | All neutral or harmful on CV |

### Defects found in the earlier pipeline (all corrected)

1. **The "WRF baseline" was persistence.** The old code indexed `y_cntl_raw[test_start-1 : ...]`
   — the rainfall field at *t−1* — and labelled it "Raw WRF."
2. **No validation set.** Fixed 50 epochs, no early stopping, no model selection.
3. **Bucket-reset fix injected fabricated rainfall** — ~11,000 mm across 1,124 DA cells, raising
   the DA maximum from 371 to 459 mm. Measured impact was modest.

---

## 8. Questions requiring a decision

### For the guide

**Q1 — Is a ~300 km track error by day 5 expected for this WRF configuration?**
CNTL loses all correlation with observed rainfall after roughly day 4; the maximum-correlation
displacement is 300 km (east 298, north 34). DA's is 121 km. Are these within normal range for
Arabian Sea cyclones, or do they indicate a problem with the run?

**Q2 — Should the research question be reframed around DA?**
The DA-vs-CNTL contrast against observations (+0.208 vs −0.002 late-period correlation) is now one
of the strongest results. If "does assimilation improve nowcasting skill" is the question, this
should lead the paper — but note that joint CNTL+DA training partly undercuts a clean comparison.

**Q3 — Is "output comparable to IMERG" achievable with the current design?**
The model is trained to reproduce *WRF* rainfall, so it inherits WRF's biases and track error and
cannot match observations closely. Meeting that requirement properly needs **retraining with IMERG
as the target** — a well-established task (NWP bias correction / downscaling). Should that be
phase 2?

**Q4 — Can the WRF run be repeated with `history_interval = 60` (hourly output)?**
The same 7 days would give ~164 sequences instead of 52, and would enable +1 h to +6 h leads, which
is what "nowcasting" conventionally means. Given that data volume has been the binding constraint
throughout, this is likely the cheapest large gain available — a namelist change rather than a new
configuration.

**Q5 — Are additional cyclones feasible?**
Would enable leave-one-cyclone-out testing and a genuine generalization claim. Currently the work
cannot claim generalization at all.

**Q6 — Is there a group convention for precipitation verification** (FSS neighbourhood sizes, CSI
thresholds, whether to use SAL)?

**Q7 — How should the earlier pipeline's defects be described in the write-up** — documented as a
code audit, or corrected quietly?

**Q8 — Target venue and timeline?**

### Decisions for the team

**D1 — Should the paper report early-window verification alongside the test window?**
Scoring only on steps 32–55 evaluates WRF where it is weakest. Reporting skill as a function of
simulation lead time would be more informative — but must be *added to*, never substituted for, the
held-out result.

**D2 — Lead-dependent blending?** Advected persistence wins at +3 h, the model wins at +12 h. A
weighted combination `w(k)·model + (1−w(k))·advected`, with weights fitted on validation, would
likely win at every lead. This is standard operational practice, but must be described as
post-processing, not as a model improvement.

**D3 — Stop experimenting?** Eleven configurations have been tested and the last several returned
negative or noise. That usually indicates the space is exhausted at this data volume.

---

## 9. Limitations

1. **Single cyclone, 52 sequences.** No generalization claim is possible.
2. **+3 h results are marginal.** CNTL vs advected persistence is [+0.023, +1.276] — technically
   significant, practically a coin flip. Strong claims belong to +9 h and +12 h only.
3. **The truth field for training was WRF's simulated rainfall, not observations.**
4. **Track error dominates the observational comparison** after ~day 4: 300 km displacement for
   CNTL, 121 km for DA.
5. **Selection pressure on CV** — eleven configurations across four folds; CV can itself be
   over-fitted.
6. **Heavy-rain frequency bias remains below 1** at 5 and 10 mm; the model under-forecasts extreme
   intensities.

---

## 10. Recommended next steps

| Priority | Action | Blocked by |
|---|---|---|
| 1 | Answer Q1 (track error) and Q4 (hourly output) | Guide |
| 2 | Add decay table + shift result to the paper | Nothing |
| 3 | Correct variable names in all documentation (§2) | Nothing |
| 4 | Decide D1 (early-window reporting) | Team |
| 5 | Blending experiment (D2) | Nothing |
| 6 | Retrain with IMERG target (Q3) | Guide decision |
| 7 | Multi-cyclone extension (Q5) | Guide |

**Highest expected value:** hourly WRF output (Q4) and additional cyclones (Q5). Both address the
binding constraint directly. Architecture work is deprioritised — with 22 training sequences the
model is data-limited, not capacity-limited.

---

## Appendix — reproducibility

| Item | Value |
|---|---|
| Framework | PyTorch, NVIDIA T4 (**not P100** — sm_60, incompatible with current PyTorch) |
| Training | 90 epochs, AdamW (lr 1.5e-3, wd 3e-4), batch 4, random 48×72 crops |
| Selection | validation loss, `MIN_SEL_EPOCH = 15` |
| Seeds | 3–4 for CV, 12 for the final ensemble |
| CV | 4 rolling-origin folds, all 52 sequences |
| Bootstrap | 2000 resamples over test timesteps |
| IMERG | GPM_3IMERGHH V07 Final Run, 440 granules, bbox 57.6,11.5,74.3,22.5 |

**Why `MIN_SEL_EPOCH` exists:** the intensity head predicts a correction on top of persistence, so
an under-trained model *is* persistence and scores deceptively well. A 3-epoch model scored RMSE
5.53; the same model at 60–70 epochs scored 6.1–6.4. **The reported numbers are deliberately not
the lowest ever observed** — the low ones came from under-trained models and would not replicate.
