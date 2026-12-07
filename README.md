# Deep post-processing of tropical cyclone rainfall, Arabian Sea

Code, results and manuscript for:

> Pujara, N., Kumar, N., and Singh, K. S. **What learned post-processing can and cannot correct:
> deep learning, data assimilation and satellite verification of rainfall forecasts for Super
> Cyclonic Storm Kyarr (2019).** Submitted to *Frontiers in Artificial Intelligence*
> (Machine Learning section).

The paper reports two linked studies, both verified on Super Cyclonic Storm Kyarr against GPM
IMERG:

- **Study 1** post-processes convection-permitting WRF forecasts of Kyarr, from a control run
  (CNTL) and from a run whose initial condition was improved by 3DVAR data assimilation (DA),
  under leakage-controlled rolling-origin cross-validation.
- **Study 2** holds out entire storms: models are trained on Gonu (2007), Mekunu (2018) and
  Luban (2018) and evaluated on Kyarr (2019), first against the ERA5 rainfall they were trained
  on and then against GPM IMERG, which is never seen in training or calibration.

The headline methodological result is that cross-storm transfer measured against the training
label overstates what is achieved against independent observations, and that the gap is a
measurable property of the labels: ERA5 rainfall itself departs from IMERG by about as much as
the baselines' own error, which bounds achievable measured skill.

## Reproducing the numbers

Every metric in the manuscript is read from a stored result file at build time; none is typed
by hand.

| File | Contents |
|---|---|
| `kaggle_out/ckpt/results.json` | Study 2 leave-one-storm-out scores, verified against ERA5 |
| `metrics_imerg.json` | Study 2 Kyarr fold, verified against GPM IMERG |
| `analysis_numbers.json` | Study 1 track, displacement and verification numbers |
| `era5_cache/meta.json` | Storm records and ERA5 rainfall statistics (Table 3) |

Rebuild the manuscript and the supplementary file:

```
python build_frontiers_merged.py        # word/Frontiers_manuscript.docx (+ reading copy)
python build_frontiers_supplementary.py # word/Frontiers_supplementary.docx
python export_submission.py             # submission/ : upload-ready files and figures
```

`build_frontiers_merged.py` needs the official Frontiers Word templates, which are not
redistributed here. Download
<https://www.frontiersin.org/Design/zip/Frontiers_Word_Templates.zip> and place
`Frontiers_Template.docx` and `Supplementary_Material.docx` in `word/` as
`Frontiers_Template.docx` and `Frontiers_Supp_Template.docx`.

References are generated from `overleaf/references.bib` by `frontiers_refs.py`, so volumes,
pages and DOIs are never retyped.

## Figures

```
python make_figures.py                  # Study 1 figures (needs the WRF data, see below)
python make_generalisation_figures.py   # Study 2 figures, ERA5-verified
python make_imerg_figures.py            # Study 2 figures, IMERG-verified
```

Set `FIG_FULL_IN` to change the figure canvas width in inches; the default, 6.5, is 165 mm.

## Training

`SET_generalised_loso.ipynb` is the leave-one-storm-out training notebook, run on Kaggle with a
single T4 GPU: four folds, two architectures, two seeds and two lead times, 32 runs totalling
11.0 h. Trained weights and stored predictions are in `kaggle_out/ckpt/`.

## Data not included here

The raw inputs are several gigabytes and are not redistributed. They are all openly available:

- **ERA5** reanalysis — Copernicus Climate Data Store. `download_era5.py` fetches what is
  needed; it expects your own CDS API token in `~/.cdsapirc` (never commit it).
- **GPM IMERG V07 Final Run** — NASA GES DISC, DOI `10.5067/GPM/IMERG/3B-HH/07`. Requires a
  free Earthdata login.
- **IBTrACS** best-track data — NOAA NCEI.
- **WRF CNTL and DA simulations** of Kyarr — produced for this work; available from the
  corresponding author on reasonable request. Configuration is in Table 1 of the manuscript and
  follows Ashok and Singh (2025), doi `10.1007/s00704-025-05871-8`.

## Contact

Kuvar Satya Singh, Centre for Disaster Mitigation and Management, Vellore Institute of
Technology — kuvarsatya.singh@vit.ac.in
