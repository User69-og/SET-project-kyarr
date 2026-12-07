"""Assemble the four ERA5 storms once and cache them as .npy, ready to upload to Kaggle.

Why cache at all
----------------
Reading the netCDFs and rebuilding the 3-hourly rainfall targets takes minutes and needs xarray.
Training re-reads the data every epoch and every fold, so it is done once here instead. The .npy
files load instantly, can be opened with mmap_mode='r' so a patch sampler never holds a whole
storm in RAM, and need nothing but numpy on Kaggle.

Layout written to era5_cache/
-----------------------------
  <storm>_X.npy      (N, 76, 121, 201) float32   predictors at each state time, UNNORMALISED
  <storm>_y.npy      (N, 121, 201)     float32   mm of rain over the 3 h AFTER each state time
  meta.json                                      times, channel names, grid, per-storm stats

The predictors are deliberately left unnormalised: normalisation has to be refitted per
leave-one-storm-out fold from the training storms only, so baking it in here would leak the
held-out storm into every fold. era5_patches.py applies it at sampling time.

Rain history comes for free
---------------------------
y[t] is the rain in (t, t+3h], so the rain in the 3 h BEFORE t is just y[t-1]. The model's rain
input and its persistence anchor can both be read off y with an index shift - no second array.

Run:  py prepare_cache.py            (all four storms)
      py prepare_cache.py --check    (verify an existing cache, write nothing)
"""
import os, sys, json
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get('ERA5_CACHE') or os.path.join(HERE, 'era5_cache')

sys.path.insert(0, HERE)
import era5_loader as L


def write_cache():
    os.makedirs(OUT, exist_ok=True)
    meta = {'storms': {}, 'channels': None, 'step_h': L.STEP_H,
            'target': 'mm accumulated over the STEP_H hours after each state time',
            'rain_history_note': 'rain in the STEP_H hours before time t equals y[t-1]'}
    for storm in L.STORMS:
        X, y, times, channels = L.assemble(storm)
        meta['channels'] = channels
        np.save(os.path.join(OUT, f'{storm}_X.npy'), X)
        np.save(os.path.join(OUT, f'{storm}_y.npy'), y)
        meta['storms'][storm] = {
            'n': int(X.shape[0]),
            'grid': [int(X.shape[2]), int(X.shape[3])],
            'times': [str(t)[:19] for t in times],
            'rain_mean': float(y.mean()), 'rain_max': float(y.max()),
            'wet_fraction_1mm': float((y > 1.0).mean()),
            'X_mb': round(X.nbytes / 1e6, 1),
        }
        print(f'  {storm:<12} X {X.shape} {X.nbytes/1e6:7.1f} MB   y max {y.max():6.1f} mm/3h')
        del X, y
    with open(os.path.join(OUT, 'meta.json'), 'w', encoding='utf-8') as f:
        json.dump(meta, f, indent=1)
    return meta


def check_cache():
    with open(os.path.join(OUT, 'meta.json'), encoding='utf-8') as f:
        meta = json.load(f)
    nch = len(meta['channels'])
    ok = True
    total = 0
    for storm, m in meta['storms'].items():
        X = np.load(os.path.join(OUT, f'{storm}_X.npy'), mmap_mode='r')
        y = np.load(os.path.join(OUT, f'{storm}_y.npy'), mmap_mode='r')
        want_X = (m['n'], nch, *m['grid'])
        want_y = (m['n'], *m['grid'])
        good = X.shape == want_X and y.shape == want_y and len(m['times']) == m['n']
        ok &= good
        total += m['n']
        print(f"  {'ok ' if good else 'BAD'} {storm:<12} X {X.shape} y {y.shape} "
              f"{m['n']} times  wet>1mm {m['wet_fraction_1mm']:.3f}")
        # mmap means this reads only the first frame, not the whole storm
        if not np.isfinite(np.asarray(X[0])).all():
            print(f'      !! non-finite values in first frame'); ok = False
    print(f'\n{total} samples, {nch} channels, cache {"VALID" if ok else "INVALID"}')
    return ok


if __name__ == '__main__':
    if '--check' in sys.argv:
        sys.exit(0 if check_cache() else 1)
    print('assembling four storms (a few minutes) ...')
    write_cache()
    print()
    check_cache()
