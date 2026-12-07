# =============================================================================
#  IMERG hourly figure — standalone repair cell.
#
#  The original cell crashed on `calendar 'julian'`; the fix is decode_times=False,
#  the same flag the IMERG rebuild cell already uses.
#
#  This version needs NO training and NO model. Run cells 1, 2 and 3 of
#  SET_sixpanel.ipynb (setup, IMERG rebuild, data) — about 90 seconds — then
#  run this. It does not need the six-panel cell to have run.
# =============================================================================

import glob, re, numpy as np, xarray as xr, matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm

T0 = np.datetime64('2019-10-24T00:00')
def win_utc(inc):
    return T0 + np.timedelta64(3 * inc, 'h'), T0 + np.timedelta64(3 * (inc + 1), 'h')

lat, lon = cn.lat.values, cn.lon.values
lv   = [0, 0.5, 1, 2, 5, 10, 20, 35, 50, 80, 120]
cmap = plt.get_cmap('YlGnBu', len(lv) - 1); norm = BoundaryNorm(lv, cmap.N)

# same test steps the six-panel figure uses, so the two figures line up
peak  = int(np.argmax(OBS.reshape(len(OBS), -1).mean(1)))
picks = sorted({0, len(ti) // 3, peak, len(ti) - 1})
print('hourly view around test indices', picks)

# index the granules by their start timestamp
gran = {}
for fp in sorted(glob.glob(f'{RAW_DIR}/*.nc')):
    m_ = re.search(r'\.(\d{14})\.', fp)
    if m_:
        s_ = m_.group(1)
        gran[np.datetime64(f'{s_[:4]}-{s_[4:6]}-{s_[6:8]}T{s_[8:10]}:{s_[10:12]}')] = fp
print(f'indexed {len(gran)} granules')

# each 3-h window becomes the three 1-h windows inside it
hours = sorted({win_utc(ti[k])[1] - np.timedelta64(j, 'h') for k in picks for j in (2, 1, 0)})

built, labels = [], []
for hE in hours:
    need = [hE - np.timedelta64(60, 'm'), hE - np.timedelta64(30, 'm')]
    if not all(t in gran for t in need):
        print(f'  skip {hE} — granules missing'); continue
    # IMERG is a rate in mm/hr over 30 min, so 1 hour = sum(2 granules) * 0.5
    built.append(sum(xr.open_dataset(gran[t], decode_times=False)[VAR].values[0]
                     for t in need) * 0.5)
    labels.append(hE)
print(f'built {len(built)} hourly accumulations')

if built:
    g0 = xr.open_dataset(gran[labels[0] - np.timedelta64(60, 'm')], decode_times=False)
    HR = xr.DataArray(np.array(built), dims=('t', 'lat', 'lon'),
                      coords={'t': np.arange(len(built)),
                              'lat': g0.lat.values, 'lon': g0.lon.values}
                      ).interp(lat=cn.lat, lon=cn.lon).clip(min=0).values

    ncol = 3; nrow = int(np.ceil(len(HR) / ncol))
    fig, axes = plt.subplots(nrow, ncol, figsize=(5.5 * ncol, 3.5 * nrow), squeeze=False)
    for j, a in enumerate(axes.ravel()):
        if j >= len(HR): a.axis('off'); continue
        im = a.pcolormesh(lon, lat, HR[j], cmap=cmap, norm=norm)
        s  = labels[j] - np.timedelta64(1, 'h')
        a.set_title(f'IMERG observed\n{str(s)[:10]}  '
                    f'{str(s)[11:16]}-{str(labels[j])[11:16]} UTC', fontsize=9.5)
        a.set_aspect('equal')
    fig.colorbar(im, ax=axes, label='1-h rainfall (mm)', fraction=0.02, pad=0.02)
    fig.suptitle('Hourly observed rainfall — IMERG only. WRF and every AI field exist '
                 'at 3-h resolution only.', y=0.99, fontsize=12)
    out = f'{SAVE_DIR}/fig9_imerg_hourly.png'
    fig.savefig(out, dpi=150, bbox_inches='tight'); print('saved', out)
    plt.show()
