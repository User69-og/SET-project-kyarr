"""Load the ERA5 multi-cyclone dataset for the generalised (leave-one-storm-out) model.

What this builds
----------------
For each storm, one array of atmospheric PREDICTORS on a common 0.25 deg grid at 3-hourly times,
and one array of rainfall TARGETS: the millimetres accumulated over the 3 hours FOLLOWING each
predictor time.

Alignment (the part that is easy to get wrong)
----------------------------------------------
ERA5 hourly total_precipitation is an ACCUMULATED field: the value stamped 01:00 is the rain that
fell between 00:00 and 01:00, i.e. the hour ENDING at the stamp. Pressure-level fields are
INSTANTaneous: the value stamped 00:00 is the state at that instant.

So the 3-hour rainfall that FOLLOWS the 00:00 state is tp(01) + tp(02) + tp(03), and this module
labels that sum with the time of the state it follows (00:00). A target row therefore never
contains rain that fell before its own predictor row - no leakage through the time axis.

Units
-----
tp is metres of water; multiplied by 1000 to give millimetres, which is what the Kyarr paper and
the IMERG comparison use.

Status
------
The single-level half is tested against the downloaded Gonu files. The pressure-level half is
written but UNVERIFIED until those downloads land - see check_storm().
"""
import os, glob
import numpy as np
import xarray as xr

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, 'Dataset-2')

STORMS = ['Gonu-2007', 'Mekunu-2018', 'Luban-2018', 'Kyarr-2019']

# The grid every storm must share, as downloaded: 0-30 N, 40-90 E at 0.25 deg.
GRID = (121, 201)

# Instantaneous surface fields, in the order the network will see them.
SFC_VARS = ['msl', 'u10', 'v10', 't2m', 'sst']

# assemble() emits one extra channel, 'seamask', straight after sst - see the note there.

# Pressure-level fields. Short names are what CDS writes; see PRESSURE_VARS in download_era5.py.
PL_VARS = ['u', 'v', 't', 'r', 'q', 'w', 'z']

STEP_H = 3          # model timestep, matching the 3-hourly pressure data and the Kyarr WRF data


def _open(pattern):
    """Open every file matching a glob as one dataset, concatenated along time."""
    paths = sorted(glob.glob(pattern))
    if not paths:
        raise FileNotFoundError(pattern)
    # Concatenated explicitly rather than with open_mfdataset, which pulls in dask and makes the
    # result lazy. These files are small enough to hold in memory, and an eager, dependency-free
    # read behaves the same on this machine and on Kaggle.
    if len(paths) == 1:
        ds = xr.open_dataset(paths[0])
    else:
        parts = [xr.open_dataset(q).load() for q in paths]
        ds = xr.concat(parts, dim='valid_time', data_vars='minimal', coords='minimal',
                       compat='equals', join='exact')
        for q in parts:
            q.close()
    # CDS writes a length-1 'number'/'expver' coordinate that only gets in the way.
    for c in ('number', 'expver'):
        if c in ds.coords and ds[c].ndim == 0:
            ds = ds.drop_vars(c)
    return ds.sortby('valid_time')


def rain_mm_following(storm, step_h=STEP_H):
    """Rainfall target: mm accumulated over the step_h hours AFTER each state time.

    Returns a DataArray on (valid_time, latitude, longitude) whose valid_time values are the
    STATE times - 00, 03, 06 ... - and whose values are the rain that falls after them.
    """
    ds = _open(os.path.join(DATA, storm, f'era5_single_{storm}_*_tp.nc'))
    tp_mm = ds['tp'] * 1000.0                      # metres -> millimetres
    tp_mm.attrs['units'] = 'mm'

    t = tp_mm['valid_time'].values
    hours = tp_mm['valid_time'].dt.hour.values

    # A state time is one whose hour is a multiple of step_h and which has step_h hourly
    # accumulations available after it.
    out_times, out_fields = [], []
    for i, (ti, hh) in enumerate(zip(t, hours)):
        if hh % step_h:
            continue
        window = slice(i + 1, i + 1 + step_h)      # hours ENDING at ti+1 .. ti+step_h
        if window.stop > len(t):
            continue
        # Guard against a gap in the time axis: the window must be exactly consecutive hours.
        span = (t[window.stop - 1] - ti) / np.timedelta64(1, 'h')
        if span != step_h:
            continue
        out_times.append(ti)
        out_fields.append(tp_mm.isel(valid_time=window).sum('valid_time'))

    da = xr.concat(out_fields, dim='valid_time').assign_coords(valid_time=out_times)
    da.name = 'rain_mm'
    da.attrs['long_name'] = f'precipitation accumulated over the {step_h} h after this time'
    da.attrs['units'] = 'mm'
    ds.close()
    return da


def surface_state(storm, step_h=STEP_H):
    """Instantaneous surface predictors, subsampled to the state times."""
    ds = _open(os.path.join(DATA, storm, f'era5_single_{storm}_*_sfc.nc'))
    ds = ds.isel(valid_time=(ds['valid_time'].dt.hour % step_h == 0))
    missing = [v for v in SFC_VARS if v not in ds.data_vars]
    if missing:
        raise KeyError(f'{storm}: surface file is missing {missing}')
    return ds[SFC_VARS]


def pressure_state(storm):
    """Instantaneous pressure-level predictors. Already 3-hourly as downloaded."""
    ds = _open(os.path.join(DATA, storm, f'era5_pressure_{storm}_*.nc'))
    missing = [v for v in PL_VARS if v not in ds.data_vars]
    if missing:
        raise KeyError(f'{storm}: pressure file is missing {missing}')
    return ds[PL_VARS]


def check_storm(storm, want_pressure=True):
    """Report what is on disk for one storm and whether it lines up. Safe to call mid-download."""
    rows = []
    try:
        rain = rain_mm_following(storm)
        rows.append(f'rain   {rain.sizes["valid_time"]:>4} steps  '
                    f'{str(rain.valid_time.values[0])[:13]} -> {str(rain.valid_time.values[-1])[:13]}  '
                    f'max {float(rain.max()):.1f} mm/{STEP_H}h')
        grid = (rain.sizes['latitude'], rain.sizes['longitude'])
        if grid != GRID:
            rows.append(f'  !! grid is {grid}, expected {GRID}')
    except FileNotFoundError:
        rows.append('rain   not downloaded yet')
    try:
        sfc = surface_state(storm)
        rows.append(f'sfc    {sfc.sizes["valid_time"]:>4} steps  {list(sfc.data_vars)}')
    except FileNotFoundError:
        rows.append('sfc    not downloaded yet')
    if want_pressure:
        try:
            pl = pressure_state(storm)
            rows.append(f'pres   {pl.sizes["valid_time"]:>4} steps  {list(pl.data_vars)}  '
                        f'{pl.sizes.get("pressure_level")} levels')
        except FileNotFoundError:
            rows.append('pres   not downloaded yet')
    return rows


if __name__ == '__main__':
    for s in STORMS:
        print(f'--- {s} ---')
        for line in check_storm(s):
            print('  ' + line)


# ---------------------------------------------------------------------------------------------
# Assembly into tensors, and the leave-one-storm-out protocol
# ---------------------------------------------------------------------------------------------

def assemble(storm, with_pressure=True, step_h=STEP_H):
    """Build (X, y, times, channels) for one storm.

    X        (time, channel, lat, lon)  float32  predictors, unnormalised
    y        (time, lat, lon)           float32  mm over the step_h hours after each time
    times    (time,)                    datetime64  the state times
    channels list[str]                  one name per channel, in X's channel order

    Only times present in EVERY input are kept, so a short or still-downloading file shrinks the
    sample rather than producing misaligned rows.
    """
    rain = rain_mm_following(storm, step_h=step_h)
    sfc = surface_state(storm, step_h=step_h)

    parts, channels = [], []
    common = set(rain['valid_time'].values) & set(sfc['valid_time'].values)
    pl = None
    if with_pressure:
        pl = pressure_state(storm)
        common &= set(pl['valid_time'].values)
    times = np.array(sorted(common))
    if len(times) == 0:
        raise ValueError(f'{storm}: inputs share no common times')

    for v in SFC_VARS:
        arr = sfc[v].sel(valid_time=times).values
        if v == 'sst':
            # sst is undefined over land. Zero-filling it would invent a hard edge along every
            # coastline and drag the channel's mean and standard deviation towards land area, so
            # instead land is filled with the sea mean of each time step and a separate sea/land
            # mask channel tells the network which pixels were real.
            sea = np.isfinite(arr)
            mask = sea[0].astype('float32') if sea.ndim == 3 else sea.astype('float32')
            filled = arr.copy()
            for i in range(filled.shape[0]):
                m = sea[i]
                filled[i][~m] = filled[i][m].mean() if m.any() else 0.0
            parts.append(filled); channels.append('sst')
            parts.append(np.broadcast_to(mask, filled.shape).copy()); channels.append('seamask')
            continue
        parts.append(arr)
        channels.append(v)
    if pl is not None:
        levels = pl['pressure_level'].values
        for v in PL_VARS:
            arr = pl[v].sel(valid_time=times).values        # (time, level, lat, lon)
            for k, lev in enumerate(levels):
                parts.append(arr[:, k])
                channels.append(f'{v}{int(lev)}')

    X = np.stack(parts, axis=1).astype('float32')
    y = rain.sel(valid_time=times).values.astype('float32')

    # sst is handled above; anything else non-finite is unexpected, so say so rather than hide it.
    if not np.isfinite(X).all():
        bad = [channels[c] for c in range(X.shape[1]) if not np.isfinite(X[:, c]).all()]
        raise ValueError(f'{storm}: non-finite values in channel(s) {bad}')
    if not np.isfinite(y).all():
        raise ValueError(f'{storm}: rainfall target contains non-finite values')
    return X, y, times, channels


def fit_norm(train_storms, with_pressure=True, step_h=STEP_H):
    """Per-channel mean and standard deviation, computed from the TRAINING storms only.

    Computing these over all four storms would let the held-out storm influence the inputs the
    network sees, which is the same leakage the Kyarr paper guards against. The held-out storm is
    therefore not touched here; leave_one_storm_out() asserts that.
    """
    tot = cnt = sq = None
    for s in train_storms:
        X, _, _, ch = assemble(s, with_pressure=with_pressure, step_h=step_h)
        flat = X.transpose(1, 0, 2, 3).reshape(X.shape[1], -1)
        if tot is None:
            tot = flat.sum(1, dtype='float64'); sq = (flat.astype('float64') ** 2).sum(1)
            cnt = flat.shape[1]; channels = ch
        else:
            tot += flat.sum(1, dtype='float64'); sq += (flat.astype('float64') ** 2).sum(1)
            cnt += flat.shape[1]
    mean = tot / cnt
    std = np.sqrt(np.maximum(sq / cnt - mean ** 2, 1e-12))
    return {'mean': mean.astype('float32'), 'std': std.astype('float32'),
            'channels': channels, 'storms': list(train_storms)}


def apply_norm(X, stats):
    m = stats['mean'][None, :, None, None]
    s = stats['std'][None, :, None, None]
    return (X - m) / s


def leave_one_storm_out(storms=None, with_pressure=True, step_h=STEP_H):
    """Yield one fold per storm: that storm is the test set, the rest are training.

    Each fold's normalisation is refitted on its own training storms, so nothing about the test
    storm reaches the model - not its values and not its statistics.
    """
    storms = list(storms or STORMS)
    for held in storms:
        train = [s for s in storms if s != held]
        stats = fit_norm(train, with_pressure=with_pressure, step_h=step_h)
        assert held not in stats['storms'], 'held-out storm leaked into normalisation'
        # Assemble each training storm once: with the pressure levels included one storm is
        # several hundred megabytes, so building it twice to pull X and y separately is costly.
        Xtr, ytr = [], []
        for s in train:
            Xs, ys, _, _ = assemble(s, with_pressure, step_h)
            Xtr.append(apply_norm(Xs, stats)); ytr.append(ys)
        Xte, yte, tte, _ = assemble(held, with_pressure, step_h)
        yield {'held_out': held, 'train_storms': train, 'stats': stats,
               'X_train': np.concatenate(Xtr), 'y_train': np.concatenate(ytr),
               'X_test': apply_norm(Xte, stats), 'y_test': yte, 'test_times': tte}
