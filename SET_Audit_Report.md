# SET Project — Formal Audit Report

**Scope:** verification of the existing pipeline. No model was retrained, no architecture changed,
no metric altered, no split modified. Every finding below comes from an executed audit run on the
real data.

**Audit script:** `audit_standalone.py` (self-contained, no GPU, ~4 min)

---

## A. Temporal alignment

### Status: **PASS**

No off-by-one error. Confirmed by two independent methods.

### The actual mapping

The pipeline's index conventions, read off the code:

| Operation | Meaning |
|---|---|
| `Xall = stack(vars)[1:]` | `Xall[i]` = atmospheric state at **raw step i+1** |
| `Yraw = clip(diff(rain), 0, None)` | `Yraw[i]` = accumulation over (raw *i* → raw *i+1*), i.e. the 3 h **ending at raw step i+1** |
| IMERG `acc[j]` | window `[t_{j+1} − 3h, t_{j+1})`, **ending at raw step j+1** |

Both the WRF target and the IMERG target are therefore indexed to the same physical interval:
`Yraw[j]` and `IM[j]` describe the identical 3-hour window.

### Demonstrated timestamps

| Sequence | Input raw steps | WRF target interval | IMERG target interval | Match |
|---|---|---|---|---|
| 0 | 1, 2, 3, 4 | 2019-10-24 12:00 → 15:00 | 2019-10-24 12:00 → 15:00 | **YES** |
| 28 | 29, 30, 31, 32 | 2019-10-28 00:00 → 03:00 | 2019-10-28 00:00 → 03:00 | **YES** |
| 40 | 41, 42, 43, 44 | 2019-10-29 12:00 → 15:00 | 2019-10-29 12:00 → 15:00 | **YES** |
| 51 | 52, 53, 54, 55 | 2019-10-30 21:00 → 2019-10-31 00:00 | 2019-10-30 21:00 → 2019-10-31 00:00 | **YES** |

For sequence 28, the six IMERG granules aggregated into that target are those with start
timestamps 2019-10-28 **00:00, 00:30, 01:00, 01:30, 02:00, 02:30** — the half-hours whose starts
fall in `[t−3h, t)`. Every one of the 56 windows received exactly 6 granules
(`min 6 max 6`), so no window was rescaled.

### The one line that initially looked wrong — and why it is not

The raw offset cross-check did **not** peak at zero:

| Offset | −6 | −4 | −2 | 0 | +2 | **+3** | +4 | +6 |
|---|---|---|---|---|---|---|---|---|
| corr (DA) | 0.080 | 0.137 | 0.230 | 0.404 | 0.548 | **0.568** | 0.529 | 0.373 |

This is **not** a timing error. Applying each experiment's optimal *spatial* shift collapses the
apparent time offset:

| Offset after spatial correction | −2 | **−1** | 0 | +1 | +2 |
|---|---|---|---|---|---|
| DA corr | 0.523 | **0.614** | 0.606 | 0.537 | 0.473 |

Correcting position moved the peak from +3 to ≈0. For a translating storm, spatial displacement
and temporal offset are geometrically confounded: a simulation whose cyclone lags in position
produces a rain field resembling an *earlier* observation. Removing the displacement removes the
apparent lag.

**Conclusion:** indexing is correct. The residual −1 for DA is small and within what
moving-storm geometry produces; no timing claim should be made from it.

---

## B. FSS

### Status: **NEEDS NOTATION CORRECTION** (calculation is correct)

### Actual definition in the code

```python
def fss(p, t, thr, win=5):
    pf = uniform_filter((p[i] >= thr).astype(float), size=win)
    tf = uniform_filter((t[i] >= thr).astype(float), size=win)
    return 1 - mean((pf-tf)**2) / (mean(pf**2) + mean(tf**2))
```

| Question | Answer |
|---|---|
| Threshold used | 1, 5 and 10 mm per 3 h (`thr` argument) |
| Neighbourhood | `uniform_filter(size=5)` = a **5 × 5 box of grid cells** |
| Neighbourhood in km | **85 km × 83 km** (grid: 0.15234° lat = 16.9 km; 0.15579° lon = 16.5 km at 17 °N) |
| What `@1` means in the report | the **rainfall threshold**, 1 mm — *not* the neighbourhood |
| Measured in cells or km? | cells in the code; km stated here for the first time |
| Applied identically to all fields? | **Yes** — same function, threshold and window for WRF CNTL, WRF DA, AI CNTL, AI DA and IMERG persistence |

```
Current code:    threshold = 1/5/10 mm ; neighbourhood = 5x5 cells (85 x 83 km)
Current report:  "FSS@1"
Consistent?      NO — the notation is ambiguous (reads as though @1 were the window)
```

**Recommended notation:** `FSS(1 mm, 5×5 ≈ 85 km)`, or `FSS₈₅ₖₘ @ 1 mm`.

**Do not change the calculation.** Only the label is wrong.

---

## C. Ensemble seeds

### Status: **NEEDS CLARIFICATION** — report error confirmed

Three reported results used **different** ensemble sizes. The report stated "12-seed ensemble" in
the configuration section and then presented 4-seed results without distinguishing them.

| Result | Seeds actually used | Seed values | Report says | Consistent? |
|---|---|---|---|---|
| +3 h held-out ensemble (§7.3-equivalent) | **12** | 0–11 | 12 | ✅ yes |
| Multi-lead table (+3/+6/+9/+12 h) | **4** | 0–3 (`N_SEEDS_LEAD = 4`) | not stated | ❌ ambiguous |
| IMERG verification (AI CNTL, AI DA) | **4** | 0–3 (`N_SEEDS = 4`) | implied 12 | ❌ **wrong** |

The IMERG table rows were generated as follows:

| Row | Source | Seeds |
|---|---|---|
| WRF CNTL | `Yraw['CNTL'][ti]` — raw simulation | n/a |
| WRF DA | `Yraw['DA'][ti]` — raw simulation | n/a |
| AI (CNTL run) | mean of 4 joint-trained models, inferred on CNTL | 0, 1, 2, 3 |
| AI (DA run) | mean of 4 joint-trained models, inferred on DA | 0, 1, 2, 3 |
| IMERG persistence | `IM[ti-1]` — previous observed frame | n/a |

**Correction required (documentation only, no re-run):** label the multi-lead and IMERG tables as
**4-seed ensembles**, and restrict "12-seed" to the +3 h held-out result alone.

---

## D. Track-error analysis

### Status: **VERIFIED** — and the earlier figure was wrong

The previously reported "≈200 km east" came from a scan over `range(-12, 13, 2)` whose maximum
landed at `dx = 12` — **on the search boundary**. That result was not reportable.

Rescanned over ±24 cells (±400 km) in both directions, 625 shift combinations per experiment:

| | zero-shift corr | maximum corr | at shift | displacement | boundary? | peak shape |
|---|---|---|---|---|---|---|
| **WRF CNTL** | +0.0167 | **+0.4930** | north +2, east +18 | **300 km** | no — interior | 6/625 within 0.02 → well-defined |
| **WRF DA** | +0.2321 | **+0.5652** | north −6, east +4 | **121 km** | no — interior | 4/625 within 0.02 → well-defined |

Both maxima are genuine interior optima with sharp peaks, not manually selected shifts and not
broad plateaus.

### Interpretation

Once displacement is removed, the two experiments reach comparable correlation (0.493 vs 0.565).
Both therefore simulate broadly similar rainfall *structure*; they differ chiefly in *placement*.

**Assimilation reduces the position error from 300 km to 121 km — roughly 60 %.** This is the
clearest observational evidence of DA benefit in the project.

**Correction required:** replace "~200 km eastward" with the values above wherever it appears.

---

## E. Training target

### Status: **VERIFIED**

| Question | Answer |
|---|---|
| What is `Y`? | `Yraw = clip(diff(WRF cumulative rain), 0, None)` — 3-hourly WRF rainfall increments |
| Where does it come from? | `rain_cntl.nc` / `rain_da.nc`, interpolated to the atmospheric grid |
| Is IMERG in the training loss? | **No** |
| Is IMERG used only at evaluation? | **Yes** |
| IMERG used for normalisation? | No — `mu`, `sd`, `SCALE` all from WRF training-window data |
| IMERG used for threshold/gain calibration? | No — τ and gain fitted on **WRF validation targets** |
| IMERG used for model selection? | No — checkpoint chosen on WRF validation loss |
| Any accidental leakage? | **None found** |

> **The current model is WRF-targeted ML post-processing, not IMERG-supervised rainfall
> prediction.**

The model must not be described as an observation-trained rainfall predictor. It consumes WRF
atmospheric fields, reproduces WRF-derived rainfall, and is verified independently against IMERG.

---

## F. Recommended corrections

### F1. Code corrections

**None required.** Every audited component behaves as intended. Do not modify the FSS function,
the indexing, or the calibration.

### F2. Report / documentation corrections

1. **Track error:** replace "~200 km eastward" with **CNTL 300 km (east 298, north 34)** and
   **DA 121 km (east 66, south 101)**. State that the earlier figure was clipped by the search
   boundary.
2. **Seeds:** label the multi-lead and IMERG tables as **4-seed**; reserve "12-seed" for the +3 h
   held-out result. (§C table above.)
3. **FSS notation:** `FSS(1 mm, 5×5 ≈ 85 km)` throughout; state the neighbourhood in km once.
4. **Add a space–time confounding note:** correcting displacement removes the apparent +3-step
   time offset, so no timing error should be inferred.
5. **Add the DA track-error result** as a headline finding — assimilation reduces position error
   by ~60 %.
6. **State the model's nature explicitly:** WRF-targeted post-processing, verified against IMERG,
   not an observation-trained predictor.

### F3. Additional diagnostic plots

1. **Shift-correlation maps** (produced by the audit run) — the clearest single evidence for the
   DA benefit. Save from the Kaggle output and include.
2. **Track-error summary figure** (`fig7_track_error.png`) — correlation before/after optimal
   shift, and displacement magnitude.
3. *Optional:* correlation-vs-lead-time curve using the early/mid/late decomposition, to show
   agreement degrading as the simulation runs on.

### F4. Future experiments — **not** corrections, and deliberately deferred

Listed separately so they are not confused with mandatory fixes. Per item 6 of the work order,
none of these should be started until the audit corrections are applied.

1. **Retrain with IMERG as the target.** The only route to a model that reproduces *observed*
   rainfall. Different task (NWP bias correction / downscaling), same inputs. Requires a decision
   from the guide.
2. **Hourly WRF output** (`history_interval = 60`): ~164 sequences instead of 52, and enables
   +1 h–+6 h leads. Likely the cheapest large gain available.
3. **Additional cyclones** with leave-one-cyclone-out testing — the only way to claim
   generalisation.
4. **Lead-dependent blending** of model and advected persistence. Post-processing, not a model
   improvement; must be described as such.

---

## Summary

| Item | Status |
|---|---|
| A. Temporal alignment | **PASS** |
| B. FSS | **NEEDS NOTATION CORRECTION** |
| C. Ensemble seeds | **NEEDS CLARIFICATION** (report error) |
| D. Track-error analysis | **VERIFIED** (earlier figure superseded) |
| E. Training target | **VERIFIED** |

**No code changes are required.** All corrections are to the write-up, plus two figures to add.

The audit changed one scientific conclusion: the CNTL track error is **300 km**, not ~200 km, and
DA's is **121 km** — a ~60 % reduction that strengthens rather than weakens the project's findings.
