"""GPM IMERG V07 half-hourly -> 3 h accumulations on IMERG's own 0.1 deg (~11 km) grid.

The guide asked for verification against IMERG rather than ERA5, at IMERG's native resolution
("3h-11km"). This module builds the observed target and regrids the 0.25 deg model fields onto
the IMERG grid so the two can be compared panel for panel.

IMERG reports a RATE in mm/h, so a 3 h accumulation is the sum of six half-hourly rates times
0.5 h. The windows are aligned to the ERA5 convention used throughout this project: y[i] is the
rain falling in the STEP_H hours AFTER state time i.
"""
import os, re, glob
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
IMERG_DIR = os.path.join(HERE, 'imerg data')
VAR = 'GPM_3IMERGHH_07_precipitation'
STEP_H = 3
HALF_PER_WINDOW = STEP_H * 2          # six half-hourly granules per 3 h window

# ERA5 cache grid (download_era5.py AREA = [30, 40, 0, 90] at 0.25 deg)
ERA5_LAT = np.linspace(30, 0, 121)
ERA5_LON = np.linspace(40, 90, 201)


def _stamp(path):
    return re.search(r'\.(\d{14})\.', os.path.basename(path)).group(1)


def load_grid():
    """IMERG lat/lon from the first granule, ascending in both."""
    import xarray as xr
    f = sorted(glob.glob(os.path.join(IMERG_DIR, '*.nc')))[0]
    with xr.open_dataset(f) as ds:
        return np.asarray(ds['lat'].values, float), np.asarray(ds['lon'].values, float)


def accumulate_cached(times, tag, step_h=STEP_H):
    """accumulate(), cached to disk - reading 440 granules is slow and never changes."""
    cache = os.path.join(HERE, f'imerg_acc_{tag}.npz')
    if os.path.exists(cache):
        z = np.load(cache, allow_pickle=False)
        if z['n'].item() == len(times):
            return z['acc'], z['ok']
    acc, ok = accumulate(times, step_h)
    np.savez_compressed(cache, acc=acc, ok=ok, n=np.array(len(times)))
    return acc, ok


def accumulate(times, step_h=STEP_H):
    """3 h IMERG accumulations (mm) for each state time in `times` (ISO strings).

    Returns (acc, ok) where acc has shape (len(times), nlat, nlon) and ok marks the windows
    for which all six granules were present. Windows without full coverage are left as NaN and
    flagged False rather than silently part-filled.
    """
    import xarray as xr
    import pandas as pd

    files = {}
    for p in glob.glob(os.path.join(IMERG_DIR, '*.nc')):
        files[_stamp(p)] = p
    if not files:
        raise FileNotFoundError(f'no IMERG granules in {IMERG_DIR}')

    lat, lon = load_grid()
    acc = np.full((len(times), lat.size, lon.size), np.nan, dtype='float32')
    ok = np.zeros(len(times), bool)

    cache = {}

    def rate(stamp):
        if stamp not in cache:
            with xr.open_dataset(files[stamp]) as ds:
                a = np.asarray(ds[VAR].values, dtype='float32')
            cache[stamp] = a[0] if a.ndim == 3 else a
        return cache[stamp]

    for i, t in enumerate(times):
        t0 = pd.Timestamp(t)
        stamps = [(t0 + pd.Timedelta(minutes=30 * k)).strftime('%Y%m%d%H%M%S')
                  for k in range(HALF_PER_WINDOW)]
        if not all(s in files for s in stamps):
            continue
        acc[i] = np.sum([rate(s) for s in stamps], axis=0) * 0.5   # mm/h over 0.5 h each
        ok[i] = True
        if len(cache) > 400:
            cache.clear()

    return acc, ok


def to_imerg_grid(field, lat_i, lon_i, lat_s=ERA5_LAT, lon_s=ERA5_LON):
    """Bilinearly resample a field on the ERA5 0.25 deg grid onto the IMERG 0.1 deg grid.

    This does not create detail the 0.25 deg field never had - it only puts both fields on one
    grid so they can be differenced. The model's intrinsic resolution is still 0.25 deg, and the
    paper says so.
    """
    from scipy.interpolate import RegularGridInterpolator
    asc = lat_s[0] > lat_s[-1]
    ls = lat_s[::-1] if asc else lat_s
    fs = field[::-1] if asc else field
    fn = RegularGridInterpolator((ls, lon_s), fs, bounds_error=False, fill_value=None)
    gy, gx = np.meshgrid(lat_i, lon_i, indexing='ij')
    return np.clip(fn(np.stack([gy.ravel(), gx.ravel()], -1)).reshape(gy.shape), 0, None
                   ).astype('float32')


def stack_to_imerg_grid(fields, lat_i, lon_i):
    return np.stack([to_imerg_grid(f, lat_i, lon_i) for f in fields])


if __name__ == '__main__':
    import json
    meta = json.load(open(os.path.join(HERE, 'era5_cache', 'meta.json'), encoding='utf-8'))
    times = meta['storms']['Kyarr-2019']['times']
    lat, lon = load_grid()
    acc, ok = accumulate_cached(times, "Kyarr-2019")
    print(f'IMERG grid {lat.size} x {lon.size}  '
          f'lat {lat.min():.2f}-{lat.max():.2f}  lon {lon.min():.2f}-{lon.max():.2f}')
    print(f'windows with full 6-granule coverage: {ok.sum()} of {len(times)}')
    print(f'first covered {times[np.argmax(ok)]}   last covered {times[len(ok)-1-np.argmax(ok[::-1])]}')
    print(f'mean {np.nanmean(acc[ok]):.3f} mm/3h   max {np.nanmax(acc[ok]):.1f} mm/3h')
