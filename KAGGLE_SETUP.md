# Running the generalised model on Kaggle

Two Kaggle Datasets: one holds the 2.2 GB of arrays, one holds the code. They are separate so a
code change does not mean re-uploading the data.

## 1. One-time local setup

Install the CLI and put your API token at `C:\Users\Nirmit Pujara\.kaggle\kaggle.json`
(create it at <https://www.kaggle.com/settings> -> API -> Create New Token).

```powershell
py -m pip install --upgrade kaggle
```

## 2. Upload the data (once, ~2.2 GB)

```powershell
py -m kaggle datasets create -p "E:\College Work\SET Project\era5_cache"
```

## 3. Upload the code

```powershell
py -m kaggle datasets create -p "E:\College Work\SET Project\kaggle_code"
```

To push a later code change:

```powershell
py -m kaggle datasets version -p "E:\College Work\SET Project\kaggle_code" -m "update sampler"
```

## 4. In the notebook

Add both datasets via **+ Add Input**, then:

```python
import sys; sys.path.append('/kaggle/input/era5-cyclone-code')
import era5_patches as P

print(P.CACHE)                      # auto-detects /kaggle/input/era5-four-cyclones
P.assert_causal(lead=1)             # re-check the indexing on Kaggle too

for fold in P.folds(lead=1, crop=(64, 64), rain_bias=0.5, repeats=8):
    tr, te = fold['train'], fold['test']
    print(fold['held_out'], len(tr), 'train patches,', len(te), 'full-field test frames')
    # torch: DataLoader(tr, batch_size=8, shuffle=True, num_workers=2)
```

`era5_patches` needs only numpy and implements `__len__`/`__getitem__`, so a torch `DataLoader`
accepts it directly. Nothing is loaded eagerly - the arrays are memory-mapped.

## What the model receives

| name | shape | meaning |
|---|---|---|
| `x` | `(4, 76, h, w)` | 4 input frames of normalised predictors |
| `rain` | `(4, h, w)` | observed rain in the 3 h **before** each input frame |
| `anchor` | `(h, w)` | most recent observed rain - the persistence forecast |
| `y` | `(h, w)` | target: mm over the 3 h after the last input frame |

Set `N_CH = 76`, `N_LEV = 1` in the existing architecture: it only uses channels x levels
multiplicatively in its input convolution, so no model change is needed.

`train=True` returns random 64x64 crops; the test set returns the **full 121 x 201 field**, so
RMSE, CSI and FSS are computed over the whole domain as in the paper rather than over patches.

## Things to keep in mind

- **Sessions are capped at 12 hours.** Four folds will not fit in one run - checkpoint to
  `/kaggle/working` and resume. GPU quota is about 30 h/week.
- **Normalisation is refitted per fold** from training storms only, and `folds()` asserts the
  held-out storm is absent. Do not precompute one global scaling.
- **`repeats`** multiplies the base windows by re-drawing fresh random crops each epoch. The
  four folds have 217, 217, 193 and 201 training windows, so `repeats=8` gives roughly
  1,550-1,750 patches per epoch.
- **Never cast predictors to float16 before normalising.** Geopotential reaches 164,802 m^2/s^2
  and float16 tops out at 65,504, so it would silently become `inf`.

## Attribution

Generated using Copernicus Climate Change Service information (ERA5), 2026. Neither the European
Commission nor ECMWF is responsible for any use of this data.
