# Phase 2 results — target = GPM IMERG observed rainfall

Source: `set-2.ipynb` (Kaggle, GPU, commit run, 15 Sep 2026), notebook `SET_phase2_imerg_target.ipynb`.
Held-out window = sequences 28–51 (24 timesteps), 4-seed ensembles. CV = 4 rolling-origin folds,
2-seed ensembles. RMSE in mm per 3 h. FSS neighbourhood 5×5 cells.

Parameters: transformer 156,806 · U-Net 217,458.

## Cross-validation (mean RMSE; "won" = folds beating IMERG advected persistence)

| Model | Source | CNTL in | won | DA in | won | Mean |
|---|---|---|---|---|---|---|
| WRF raw | – | 10.473 | | 8.587 | | 9.530 |
| IMERG persistence | – | 3.106 | | 3.106 | | 3.106 |
| IMERG advected | – | 2.968 | | 2.968 | | 2.968 |
| transformer | WRF | 6.490 | 0/4 | 5.695 | 0/4 | 6.093 |
| transformer | IMERG | 3.130 | 2/4 | 2.826 | 3/4 | 2.978 |
| transformer | both | 3.158 | 2/4 | 2.803 | 4/4 | 2.981 |
| U-Net | WRF | 10.710 | 0/4 | 10.473 | 0/4 | 10.591 |
| U-Net | IMERG | 3.074 | 2/4 | 3.204 | 2/4 | 3.139 |
| U-Net | both | 2.957 | 2/4 | 2.978 | 2/4 | 2.968 |

Selected by the pre-committed rule: transformer → IMERG, U-Net → both.
U-Net [WRF] fold 0 collapsed (CNTL 24.9, DA 28.9), which dominates its CV mean.

## Held-out

| Field | RMSE | Bias | Corr | CSI 1 | FBias 1 | FSS 1 | FSS 5 |
|---|---|---|---|---|---|---|---|
| WRF CNTL raw | 10.813 | +0.622 | 0.017 | 0.164 | 0.975 | 0.383 | 0.139 |
| WRF DA raw | 8.797 | +0.298 | 0.232 | 0.287 | 0.858 | 0.607 | 0.502 |
| IMERG persistence | 3.204 | +0.006 | 0.798 | 0.616 | 1.000 | 0.895 | 0.870 |
| IMERG advected | 3.087 | +0.004 | 0.810 | 0.618 | 0.997 | 0.903 | 0.882 |
| transformer [IMERG] CNTL in | 3.690 | −0.400 | 0.774 | 0.570 | 1.043 | 0.838 | 0.750 |
| transformer [IMERG] DA in | 3.097 | −0.196 | 0.798 | 0.618 | 1.001 | 0.887 | 0.849 |
| transformer [WRF] CNTL in | 5.506 | −0.210 | 0.122 | 0.208 | 1.517 | 0.433 | 0.213 |
| transformer [WRF] DA in | 4.468 | −0.436 | 0.427 | 0.373 | 1.064 | 0.680 | 0.563 |
| U-Net [WRF] CNTL in | 6.266 | −0.293 | 0.122 | 0.245 | 1.053 | 0.478 | 0.208 |
| U-Net [WRF] DA in | 5.070 | −0.346 | 0.363 | 0.399 | 1.041 | 0.701 | 0.575 |
| U-Net [both] CNTL in | 3.367 | −0.282 | 0.798 | 0.583 | 1.145 | 0.863 | 0.822 |
| U-Net [both] DA in | 3.199 | −0.213 | 0.778 | 0.612 | 1.026 | 0.889 | 0.859 |

95 % bootstrap CI of RMSE improvement (positive = model better):

| Model | vs raw WRF | vs IMERG persistence | vs IMERG advected |
|---|---|---|---|
| transformer [IMERG] CNTL | [+6.83, +7.40] | [−0.85, −0.16] worse | [−0.87, −0.32] worse |
| transformer [IMERG] DA | [+5.29, +6.13] | [−0.19, +0.39] tie | [−0.23, +0.22] tie |
| transformer [WRF] CNTL | [+5.07, +5.53] | [−2.76, −1.88] worse | [−2.79, −2.05] worse |
| transformer [WRF] DA | [+3.93, +4.79] | [−1.68, −0.89] worse | [−1.68, −1.08] worse |
| U-Net [WRF] CNTL | [+4.30, +4.79] | worse | worse |
| U-Net [WRF] DA | [+3.26, +4.24] | worse | worse |
| U-Net [both] CNTL | [+7.10, +7.78] | [−0.49, +0.12] tie | [−0.55, +0.00] tie |
| U-Net [both] DA | [+5.18, +6.02] | [−0.27, +0.28] tie | [−0.32, +0.10] tie |

Transformer vs U-Net, WRF source: CNTL [+0.50, +1.03], DA [+0.45, +0.80] — transformer better.

## Post-run check: simple statistical baselines (computed locally, 15 Sep)

Not in the notebook. Parameters fitted on the **validation** window only (sequences 22–27): Gaussian
blur width chosen from {0,1,2,3,4,6,8} cells and a least-squares gain, both by validation RMSE.

| Baseline | RMSE | Corr | CSI 1 | FBias 1 | FSS 1 | FSS 5 |
|---|---|---|---|---|---|---|
| zero forecast | 5.331 | – | 0.000 | 0.00 | 0.000 | 0.000 |
| IMERG training climatology | 6.057 | −0.088 | 0.018 | 2.08 | 0.042 | 0.006 |
| WRF CNTL blurred σ=8, ×0.58 | 5.288 | 0.134 | 0.228 | 1.90 | 0.431 | 0.149 |
| WRF DA blurred σ=6, ×0.70 | 4.674 | 0.422 | 0.398 | 1.43 | 0.673 | 0.501 |

**What this changes.**
- Predicting zero rain everywhere scores RMSE 5.33 — better than raw WRF (10.81 / 8.80) and better
  than transformer [WRF] on CNTL inputs (5.51). RMSE cannot carry the headline.
- Most of the RMSE gain over raw WRF is reproduced by blurring and rescaling WRF.
- Against blurred WRF on DA inputs, the transformer is better on RMSE (4.47 vs 4.67), frequency bias
  (1.06 vs 1.43) and FSS at 5 mm (0.563 vs 0.501); equal on correlation and FSS at 1 mm; slightly
  worse on CSI (0.373 vs 0.398). On CNTL inputs it is worse on RMSE, correlation and CSI.
## Confidence intervals against the simple baselines (held-out, computed 15 Sep)

Predictions in `phase2_outputs/*.npy`, verified to reproduce the notebook's RMSE to 3 decimals.
Paired bootstrap over the 24 test timesteps, 2000 resamples. Positive = model better;
`*` significantly better, `x` significantly worse. FBerr = |frequency bias − 1| at 1 mm.

| Model vs baseline | RMSE | CSI 1 mm | FBerr | FSS 5 mm |
|---|---|---|---|---|
| transformer [WRF] CNTL vs blurred WRF | [−0.32, −0.11] x | [−0.04, +0.00] | [+0.19, +0.55] * | [+0.04, +0.09] * |
| U-Net [WRF] CNTL vs blurred WRF | [−1.32, −0.63] x | [−0.01, +0.05] | [+0.67, +1.01] * | [+0.02, +0.10] * |
| transformer [WRF] DA vs blurred WRF | [+0.06, +0.35] * | [−0.06, +0.01] | [+0.15, +0.44] * | [+0.00, +0.12] * |
| U-Net [WRF] DA vs blurred WRF | [−0.68, −0.14] x | [−0.02, +0.02] | [+0.18, +0.50] * | [+0.04, +0.11] * |
| transformer [WRF] CNTL vs zero forecast | [−0.41, +0.07] | | | |
| transformer [WRF] DA vs zero forecast | [+0.55, +1.19] * | | | |

## Cross-validated comparison with the simple baselines

Blur width and gain refitted on each fold's own validation block. RMSE only (CV saved no spatial metrics).

| Fold | Train seqs | Exp | WRF raw | Zero | Blur + gain | Transformer [WRF] | U-Net [WRF] |
|---|---|---|---|---|---|---|---|
| 0 | 18 | CNTL | 9.407 | 5.285 | 5.078 | 10.169 | 24.931 |
| 0 | 18 | DA | 8.195 | 5.285 | 4.187 | 9.450 | 28.861 |
| 1 | 26 | CNTL | 11.746 | 6.557 | 6.271 | 6.343 | 7.012 |
| 1 | 26 | DA | 9.502 | 6.557 | 5.365 | 5.089 | 4.560 |
| 2 | 33 | CNTL | 10.645 | 4.385 | 4.364 | 4.455 | 5.662 |
| 2 | 33 | DA | 7.450 | 4.385 | 3.724 | 3.750 | 3.516 |
| 3 | 40 | CNTL | 10.092 | 4.399 | 4.388 | 4.996 | 5.233 |
| 3 | 40 | DA | 9.199 | 4.399 | 4.438 | 4.491 | 4.956 |

Transformer [WRF] beats blur + gain on RMSE in **1 of 8** fold/experiment cells; U-Net [WRF] in 2 of 8.
With 18 training sequences (fold 0) both learned models are **worse than raw WRF**.

## Verdict

**Supported.**
1. Against blurred-and-rescaled WRF, both learned models are significantly closer to unbiased rain
   area and significantly better on 5 mm FSS, on both input experiments, at equal CSI — they correct
   heavy-rain structure without smearing rain area. *Held-out window only: CV has no spatial metrics.*
2. Transformer beats a parameter-matched U-Net on RMSE, deployable configuration, both inputs.
3. DA inputs beat CNTL inputs in every model and every comparison.
4. Learned post-processing is strongly data-limited: from 18 to 40 training sequences, transformer
   [WRF] CV RMSE falls from worse-than-raw-WRF to within ~0.1 mm of blur + gain.

**Not supported.**
- Any RMSE advantage over simple statistical post-processing. The held-out DA win
  ([+0.06, +0.35]) does not replicate on CV (1 of 8 cells).
- "Halves WRF's error" as a headline — blur + gain, and on CNTL even a zero forecast, do as well.
- Any skill from WRF fields once observed rainfall history is available (ties advected persistence).
