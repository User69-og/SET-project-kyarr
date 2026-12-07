"""Analyses and figures for the Kyarr manuscript.

Every figure in overleaf/figures/ is produced here from files in this folder, and every number
quoted in the manuscript that is not already in results_*.md is written to analysis_numbers.json.
Run:  python make_figures.py
"""
import json, os
import numpy as np, pandas as pd, xarray as xr
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm, LinearSegmentedColormap
from matplotlib.patches import FancyBboxPatch, Rectangle
from scipy.ndimage import uniform_filter, gaussian_filter, shift as ndshift

HERE = os.path.dirname(os.path.abspath(__file__))
OUT  = os.path.join(HERE, 'overleaf', 'figures')
P2   = os.path.join(HERE, 'phase2_outputs')
os.makedirs(OUT, exist_ok=True)
NUM = {}

# ----------------------------------------------------------------------------- style
# Matches the supervisor's figure conventions: Times New Roman with bold labels, full black frames,
# observations in red, the two WRF experiments in black (CNTL) and green (DA), the GrADS rainfall
# colour table, and "a) Title" panel headings. Blue, orange and purple are added for the learned
# models and the smoothing baseline, each paired with its own marker shape.
INK, INK2, MUTED, GRID = '#000000', '#222222', '#6e6e6e', '#dcdcdc'
AXIS = INK
C_OBS   = '#ff0000'   # IMERG, IBTrACS
C_CNTL  = '#000000'   # WRF CNTL
C_DA    = '#00b000'   # WRF DA
C_TRANS = '#0033ff'   # transformer
C_UNET  = '#e67e00'   # U-Net
C_BLUR  = '#9933cc'   # blurred WRF
C_REF   = '#7f7f7f'   # zero forecast
GRADS = ['#78b9fa', '#96d2fa', '#b4f0fa', '#fffaaa', '#ffe878', '#ffc03c',
         '#ffa000', '#ff6000', '#e11400', '#c00000', '#a50000']       # sampled from the supervisor's colour bar
plt.rcParams.update({
    'font.family': 'serif', 'font.serif': ['Times New Roman', 'Times', 'DejaVu Serif'],
    'mathtext.fontset': 'stix', 'font.size': 9, 'axes.titlesize': 9.5, 'axes.titleweight': 'bold',
    'axes.labelsize': 9.5, 'axes.labelweight': 'bold', 'xtick.labelsize': 8.5, 'ytick.labelsize': 8.5,
    'legend.fontsize': 8.3, 'axes.edgecolor': INK, 'axes.linewidth': 0.9, 'axes.labelcolor': INK,
    'xtick.color': INK, 'ytick.color': INK, 'xtick.major.width': 0.8, 'ytick.major.width': 0.8,
    'axes.spines.top': True, 'axes.spines.right': True, 'axes.grid': False,
    'grid.color': GRID, 'grid.linewidth': 0.5, 'grid.linestyle': '-', 'axes.axisbelow': True,
    'legend.frameon': True, 'legend.edgecolor': INK, 'legend.fancybox': False, 'legend.framealpha': 1.0,
    'lines.linewidth': 1.6, 'lines.markersize': 5,
    'savefig.dpi': 300, 'savefig.bbox': 'tight', 'savefig.pad_inches': 0.04, 'pdf.fonttype': 42,
})
FULL = float(os.environ.get('FIG_FULL_IN', 6.5))  # inches; 6.5 in = 165 mm
HALF = FULL / 2.03

def panel(ax, s, x=0.5, y=1.02):
    """Supervisor-style heading, e.g. 'a) WRF CNTL', centred above the panel."""
    ax.text(x, y, s, transform=ax.transAxes, fontsize=9.5, fontweight='bold', color=INK, ha='center', va='bottom')

PREV = os.environ.get('FIG_PREVIEW_DIR')
PNG_OUT = os.path.join(HERE, 'word', 'figures_png')          # 300-dpi copies for the Word figures file
os.makedirs(PNG_OUT, exist_ok=True)
def save(fig, name):
    fig.savefig(os.path.join(OUT, name))
    fig.savefig(os.path.join(PNG_OUT, name.replace('.pdf', '.png')), dpi=300)
    if PREV:
        os.makedirs(PREV, exist_ok=True); fig.savefig(os.path.join(PREV, name.replace('.pdf', '.png')), dpi=130)
    plt.close(fig); print('  wrote', name)

# ----------------------------------------------------------------------------- data
cn   = xr.open_dataset(os.path.join(HERE, 'Dataset', 'CN.nc'), decode_times=False)
dan  = xr.open_dataset(os.path.join(HERE, 'Dataset', 'DA.nc'), decode_times=False)
LAT, LON = cn.lat.values, cn.lon.values
Y = {e: np.clip(np.diff(xr.open_dataset(os.path.join(HERE, 'Dataset', f), decode_times=False)
                        .interp(lat=cn.lat, lon=cn.lon).rain.values, axis=0), 0, None).astype(np.float64)
     for e, f in [('CNTL', 'rain_cntl.nc'), ('DA', 'rain_da.nc')]}
IM = xr.open_dataset(os.path.join(P2, 'imerg_3hourly.nc')).precip_3h.values.astype(np.float64)
assert IM.shape == Y['CNTL'].shape == (56, 68, 102)
T0 = pd.Timestamp('2019-10-24 00:00')
TR, VA, TE = np.arange(0, 22), np.arange(22, 28), np.arange(28, 52)
TI = TE + 4                                    # increment indices of the held-out targets
OBS = IM[TI]
DLAT_KM = float(np.mean(np.abs(np.diff(LAT)))) * 111.2
DLON_KM = float(np.mean(np.abs(np.diff(LON)))) * 111.2 * np.cos(np.deg2rad(LAT.mean()))
NUM['grid_km'] = dict(dlat=round(DLAT_KM, 2), dlon=round(DLON_KM, 2))

def win_end(inc):   return T0 + pd.Timedelta(hours=3 * (inc + 1))
def win_label(inc):
    a = T0 + pd.Timedelta(hours=3 * inc); b = win_end(inc)
    return f'{a:%d %b} {a:%H}-{b:%H} UTC'

coast = json.load(open(os.path.join(P2, 'ne_50m_coastline.geojson')))
def draw_coast(ax, lw=0.5, color='#3a3a38'):
    for ft in coast['features']:
        g = ft['geometry']
        parts = g['coordinates'] if g['type'] == 'MultiLineString' else [g['coordinates']]
        for part in parts:
            a = np.asarray(part)
            if a[:, 0].max() < 50 or a[:, 0].min() > 80 or a[:, 1].max() < 5 or a[:, 1].min() > 28:
                continue
            ax.plot(a[:, 0], a[:, 1], color=color, lw=lw, zorder=3, solid_capstyle='round')

# ----------------------------------------------------------------------------- metrics
def rmse(a, b): return float(np.sqrt(np.mean((a - b) ** 2)))
def corr_steps(a, b):
    with np.errstate(all='ignore'):
        return np.array([np.corrcoef(a[i].ravel(), b[i].ravel())[0, 1] for i in range(len(a))])
def fss_steps(p, t, q, w):
    out = np.full(len(p), np.nan)
    for i in range(len(p)):
        pf = uniform_filter((p[i] >= q).astype(float), w)
        tf = uniform_filter((t[i] >= q).astype(float), w)
        d = np.mean(pf ** 2) + np.mean(tf ** 2)
        if d > 1e-10: out[i] = 1 - np.mean((pf - tf) ** 2) / d
    return out
def counts(p, t, q):
    P, O = p >= q, t >= q
    return ((P & O).reshape(len(p), -1).sum(1), (~P & O).reshape(len(p), -1).sum(1),
            (P & ~O).reshape(len(p), -1).sum(1))

# ============================================================================ 1. reproduction
print('reproducing audit numbers')
corr_full = {e: corr_steps(Y[e], IM) for e in ['CNTL', 'DA']}
periods = {'early': (0, 18), 'mid': (18, 36), 'late': (36, 56)}
NUM['corr_periods'] = {e: {k: round(float(np.nanmean(corr_full[e][a:b])), 3) for k, (a, b) in periods.items()}
                       for e in corr_full}
print('  period correlation', NUM['corr_periods'])
assert abs(NUM['corr_periods']['CNTL']['late'] - (-0.002)) < 0.003
assert abs(NUM['corr_periods']['DA']['early'] - 0.566) < 0.003

SH = 24
shiftmap = {}
CACHE = os.path.join(P2, 'shiftmap_cache.npz')
cached = np.load(CACHE) if os.path.exists(CACHE) else None
for e in ['CNTL', 'DA']:
    if cached is not None and e in cached.files:
        M = cached[e]
    else:
        M = np.full((2 * SH + 1, 2 * SH + 1), np.nan)
        for dy in range(-SH, SH + 1):
            for dx in range(-SH, SH + 1):
                s = np.stack([ndshift(Y[e][j], (dy, dx), order=0, mode='constant', cval=0.0) for j in TI])
                M[dy + SH, dx + SH] = np.nanmean(corr_steps(s, OBS))
    shiftmap[e] = M
    iy, ix = np.unravel_index(int(np.nanargmax(M)), M.shape); dy, dx = iy - SH, ix - SH
    NUM.setdefault('shift', {})[e] = dict(
        zero=round(float(M[SH, SH]), 4), best=round(float(M[iy, ix]), 4), north_cells=int(dy), east_cells=int(dx),
        north_km=round(dy * DLAT_KM, 0), east_km=round(dx * DLON_KM, 0),
        dist_km=round(float(np.hypot(dy * DLAT_KM, dx * DLON_KM)), 0),
        within_002=int((M >= M[iy, ix] - 0.02).sum()))
np.savez(CACHE, **shiftmap)
print('  shift scan (every cell, 2401 shifts)', NUM['shift'])
# The audit scanned 25 x 25 = 625 shifts, i.e. every second cell. Restricting this map to that grid
# must reproduce its optima exactly; the full-resolution optimum is then the reported value.
for e, (wdy, wdx, wr) in {'CNTL': (2, 18, 0.4930), 'DA': (-6, 4, 0.5652)}.items():
    M = shiftmap[e]; ev = M[::2, ::2]
    iy, ix = np.unravel_index(int(np.nanargmax(ev)), ev.shape)
    got = (2 * iy - SH, 2 * ix - SH, round(float(ev[iy, ix]), 4))
    NUM['shift'][e]['audit_grid'] = dict(north_cells=got[0], east_cells=got[1], best=got[2],
        dist_km=round(float(np.hypot(got[0] * DLAT_KM, got[1] * DLON_KM)), 0))
    assert got[:2] == (wdy, wdx) and abs(got[2] - wr) < 0.0006, (e, got)
print('  2-cell-grid optima reproduce the audit exactly')
NUM['shift']['DA_reduction_pct'] = round(100 * (1 - NUM['shift']['DA']['dist_km'] / NUM['shift']['CNTL']['dist_km']), 0)

# ============================================================================ 2. tracks
print('tracking storm centres')
ib = pd.read_csv(os.path.join(P2, 'kyarr_ibtracs.csv'), parse_dates=['ISO_TIME']).set_index('ISO_TIME')
def hav(a1, o1, a2, o2):
    a1, o1, a2, o2 = map(np.radians, (a1, o1, a2, o2))
    return 2 * 6371.0 * np.arcsin(np.sqrt(np.sin((a2 - a1) / 2) ** 2 +
                                          np.cos(a1) * np.cos(a2) * np.sin((o2 - o1) / 2) ** 2))
LL_LAT, LL_LON = np.meshgrid(LAT, LON, indexing='ij')
def track(ds, first_radius=400.0, radius=250.0):
    p = ds['p'].values[:, 2]                     # perturbation pressure on 850 hPa
    pos = []
    for i in range(p.shape[0]):
        f = gaussian_filter(np.where(np.isnan(p[i]), np.nanmax(p[i]), p[i]), 1.5)
        ref = (ib.loc[T0, 'LAT'], ib.loc[T0, 'LON']) if i == 0 else pos[-1]
        d = hav(ref[0], ref[1], LL_LAT, LL_LON)
        f = np.where(d <= (first_radius if i == 0 else radius), f, np.inf)
        r, c = np.unravel_index(int(np.argmin(f)), f.shape)
        pos.append((float(LAT[r]), float(LON[c])))
    return np.array(pos)
TRK = {'CNTL': track(cn), 'DA': track(dan)}
times = [T0 + pd.Timedelta(hours=3 * i) for i in range(57)]
obs_trk = np.array([(ib.loc[t, 'LAT'], ib.loc[t, 'LON']) for t in times])
TERR = {e: hav(TRK[e][:, 0], TRK[e][:, 1], obs_trk[:, 0], obs_trk[:, 1]) for e in TRK}
NUM['track_error_km'] = {e: dict(mean=round(float(TERR[e].mean()), 0),
                                 by_day=[round(float(TERR[e][d * 8:d * 8 + 8].mean()), 0) for d in range(7)],
                                 final_72h=round(float(TERR[e][32:].mean()), 0)) for e in TERR}
NUM['track_error_km']['DA_reduction_pct'] = round(100 * (1 - TERR['DA'].mean() / TERR['CNTL'].mean()), 0)
NUM['track_error_km']['DA_reduction_pct_test_window'] = round(100 * (1 - TERR['DA'][32:].mean() / TERR['CNTL'][32:].mean()), 0)
print('  track error', NUM['track_error_km'])

# ============================================================================ 3. phase-2 fields
PRED = {k: np.load(os.path.join(P2, f'{k}.npy')).astype(np.float64)
        for k in ['transformer__WRF__CNTL', 'transformer__WRF__DA', 'unet__WRF__CNTL', 'unet__WRF__DA',
                  'transformer__IMERG__DA', 'unet__both__DA']}
for k, want in [('transformer__WRF__DA', 4.468), ('unet__WRF__CNTL', 6.266)]:
    assert abs(rmse(PRED[k], OBS) - want) < 0.002, k

def blur_fit(e, va, te):
    vt, best = IM[va + 4], None
    for sg in [0, 1, 2, 3, 4, 6, 8]:
        bv = np.stack([gaussian_filter(f, sg) for f in Y[e][va + 4]]) if sg else Y[e][va + 4]
        g = float((bv * vt).sum() / max((bv * bv).sum(), 1e-9)); r = rmse(g * bv, vt)
        if best is None or r < best[0]: best = (r, sg, g)
    _, sg, g = best
    bt = np.stack([gaussian_filter(f, sg) for f in Y[e][te + 4]]) if sg else Y[e][te + 4]
    return g * bt, sg, g
BLUR = {}
for e in ['CNTL', 'DA']:
    BLUR[e], sg, g = blur_fit(e, VA, TE)
    NUM.setdefault('blur_fit', {})[e] = dict(sigma_cells=sg, gain=round(g, 2), rmse=round(rmse(BLUR[e], OBS), 3))

def advected(Ystack, idx, m=8):
    out = []
    for i in idx:
        t = i + 3; a, b = np.log1p(Ystack[t - 1]), np.log1p(Ystack[t]).ravel(); best, bs = -np.inf, (0, 0)
        for dy in range(-m, m + 1):
            for dx in range(-m, m + 1):
                with np.errstate(all='ignore'):
                    v = np.corrcoef(ndshift(a, (dy, dx), order=0, cval=0.0).ravel(), b)[0, 1]
                if np.isfinite(v) and v > best: best, bs = v, (dy, dx)
        out.append(ndshift(Ystack[t], bs, order=0, cval=0.0))
    return np.clip(np.array(out), 0, None)
ADV = advected(IM, TE)
NUM['imerg_advected_rmse'] = round(rmse(ADV, OBS), 3)
assert abs(NUM['imerg_advected_rmse'] - 3.087) < 0.002

FIELDS = {
    'WRF CNTL (raw)': Y['CNTL'][TI], 'WRF DA (raw)': Y['DA'][TI],
    'Blurred WRF CNTL': BLUR['CNTL'], 'Blurred WRF DA': BLUR['DA'],
    'Transformer CNTL': PRED['transformer__WRF__CNTL'], 'Transformer DA': PRED['transformer__WRF__DA'],
    'U-Net CNTL': PRED['unet__WRF__CNTL'], 'U-Net DA': PRED['unet__WRF__DA'],
    'IMERG advected': ADV,
}

# categorical scores with bootstrap
rng = np.random.default_rng(0); NB = 1000
BOOT = [rng.integers(0, len(TE), len(TE)) for _ in range(NB)]
def pod_sr(p, t, q):
    h, m, f = counts(p, t, q)
    def one(k):
        H, M_, F_ = h[k].sum(), m[k].sum(), f[k].sum()
        return H / max(H + M_, 1), H / max(H + F_, 1)
    base = one(np.arange(len(p))); bs = np.array([one(k) for k in BOOT])
    return base, np.percentile(bs, [2.5, 97.5], axis=0)
CAT = {q: {n: pod_sr(v, OBS, q) for n, v in FIELDS.items()} for q in [1.0, 5.0]}
for q in CAT:
    NUM.setdefault('categorical', {})[f'{q:g}mm'] = {
        n: dict(POD=round(b[0], 3), SR=round(b[1], 3), CSI=round(1 / (1 / b[0] + 1 / b[1] - 1), 3) if b[0] > 0 and b[1] > 0 else 0,
                FBias=round(b[0] / b[1], 3) if b[1] > 0 else None) for n, (b, _) in CAT[q].items()}

WINDOWS = [1, 3, 5, 9, 15, 25, 35]
FSSW = {q: {n: [float(np.nanmean(fss_steps(v, OBS, q, w))) for w in WINDOWS] for n, v in FIELDS.items()}
        for q in [1.0, 5.0]}
NUM['fss_scale'] = {f'{q:g}mm': {n: [round(x, 3) for x in vals] for n, vals in d.items()} for q, d in FSSW.items()}
NUM['fss_useful'] = {f'{q:g}mm': round(0.5 + float((OBS >= q).mean()) / 2, 3) for q in [1.0, 5.0]}

# ============================================================================ 4. CV scaling
cv = pd.read_csv(os.path.join(P2, 'cv_results.csv'))
STARTS = [22, 30, 37, 44]; NTRAIN = [s - 4 for s in STARTS]
SCAL = {e: {k: [] for k in ['Transformer', 'U-Net', 'Blurred WRF', 'Raw WRF', 'Zero forecast', 'IMERG advected']}
        for e in ['CNTL', 'DA']}
for k, s in enumerate(STARTS):
    va, te = np.arange(s - 4, s), np.arange(s, STARTS[k + 1] if k + 1 < 4 else 52)
    for e in ['CNTL', 'DA']:
        q = lambda m, src: float(cv[(cv.model == m) & (cv.source == src) & (cv.fold == k) & (cv.exp == e)].rmse.iloc[0])
        SCAL[e]['Transformer'].append(q('transformer', 'WRF')); SCAL[e]['U-Net'].append(q('unet', 'WRF'))
        SCAL[e]['Raw WRF'].append(q('WRF raw', '-')); SCAL[e]['IMERG advected'].append(q('IMERG advected', '-'))
        SCAL[e]['Blurred WRF'].append(rmse(blur_fit(e, va, te)[0], IM[te + 4]))
        SCAL[e]['Zero forecast'].append(rmse(0 * IM[te + 4], IM[te + 4]))
NUM['cv_scaling'] = {e: {k: [round(x, 3) for x in v] for k, v in d.items()} for e, d in SCAL.items()}
NUM['cv_scaling']['n_train'] = NTRAIN

json.dump(NUM, open(os.path.join(HERE, 'analysis_numbers.json'), 'w'), indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
print('wrote analysis_numbers.json')

# ============================================================================ FIGURES
from matplotlib.colors import ListedColormap
from matplotlib.lines import Line2D
import matplotlib.patheffects as pe
HALO = [pe.withStroke(linewidth=2.6, foreground='white')]

def grads_cmap(levels):
    cm = ListedColormap(GRADS[:len(levels) - 1] if len(levels) - 1 <= len(GRADS) else GRADS)
    cm.set_under('white'); cm.set_over(GRADS[-1])
    return cm, BoundaryNorm(levels, cm.N)
RAIN_LV = [0.5, 1, 2, 5, 10, 15, 20, 30, 40, 60, 80, 120]            # 11 bins, white below 0.5 mm
RAIN_CM, RAIN_NORM = grads_cmap(RAIN_LV)
EXT = [LON[0], LON[-1], LAT[0], LAT[-1]]

def lon_lab(v): return f'{v:g}E'
def lat_lab(v): return f'{v:g}N'
def map_axes(ax, left=True, bottom=True, xt=(60, 64, 68, 72), yt=(12, 16, 20), ext=None):
    e = ext or EXT
    ax.set_xlim(e[0], e[1]); ax.set_ylim(e[2], e[3]); ax.set_aspect('equal'); ax.grid(False)
    ax.set_xticks(xt); ax.set_yticks(yt)
    ax.set_xticklabels([lon_lab(v) for v in xt] if bottom else [])
    ax.set_yticklabels([lat_lab(v) for v in yt] if left else [])
    ax.tick_params(direction='out', length=3)

def colorbar(fig, im, ax, label, ticks, **kw):
    cb = fig.colorbar(im, ax=ax, extend='both', ticks=ticks, extendfrac=0.06, **kw)
    cb.set_label(label, fontweight='bold'); cb.outline.set_edgecolor(INK); cb.outline.set_linewidth(0.8)
    cb.ax.set_yticklabels([f'{t:g}' for t in ticks])
    return cb

# ---- Fig 1: case overview ----------------------------------------------------
fig, ax = plt.subplots(figsize=(FULL, 3.75))
acc = IM.sum(0)
ACC_LV = [10, 25, 50, 75, 100, 150, 200, 250, 300, 400, 500, 600]
acm, anorm = grads_cmap(ACC_LV)
im = ax.pcolormesh(LON, LAT, acc, cmap=acm, norm=anorm, shading='nearest', rasterized=True)
draw_coast(ax, lw=0.7, color=INK)
# The track is clipped to the simulation window so that it covers the same period as the
# rainfall shading. IBTrACS runs from 22 Oct to 3 Nov, but 23 Oct is before the simulations
# start and 1-2 Nov is after they end, so those positions are not part of this study.
wide = ib.loc['2019-10-24':'2019-10-31']
ax.plot(wide.LON, wide.LAT, color=C_OBS, lw=1.8, zorder=4,
        label='IBTrACS best track, 24-31 Oct 2019')
DATE_OFF = {'24 Oct': (5, -9, 'left'), '25 Oct': (7, -3, 'left'),
            '26 Oct': (-4, 7, 'right'), '27 Oct': (3, 7, 'left'), '28 Oct': (6, -4, 'left'),
            '29 Oct': (5, 6, 'left'), '30 Oct': (-3, 7, 'right'), '31 Oct': (-7, -1, 'right')}
for t, r in wide.iterrows():
    if t.hour == 0:
        ax.plot(r.LON, r.LAT, 'o', ms=4.5, mfc='white', mec=C_OBS, mew=1.2, zorder=5)
        lab = f'{t:%d %b}'
        if lab in DATE_OFF:
            dx_, dy_, ha_ = DATE_OFF[lab]
            ax.annotate(lab, (r.LON, r.LAT), xytext=(dx_, dy_), textcoords='offset points', ha=ha_,
                        va='center', fontsize=8, fontweight='bold', color=INK, zorder=6, path_effects=HALO)
ax.add_patch(Rectangle((EXT[0], EXT[2]), EXT[1] - EXT[0], EXT[3] - EXT[2], fill=False, ec=INK, lw=1.1, ls='--', zorder=6))
ax.text(EXT[1] - 0.2, EXT[2] + 0.25, 'Analysis domain', ha='right', va='bottom', fontsize=8, fontweight='bold',
        color=INK, zorder=6, path_effects=HALO)
map_axes(ax, xt=range(56, 77, 4), yt=range(8, 25, 4), ext=[54, 76, 8, 24])
ax.set_xlabel('Longitude'); ax.set_ylabel('Latitude')
ax.legend(loc='lower left', handlelength=2.0)
colorbar(fig, im, ax, 'Accumulated rainfall (mm)', ACC_LV, fraction=0.03, pad=0.02)
save(fig, 'fig01_case.pdf')

# ---- Fig 2: architecture schematic ---------------------------------------------
# The limits carry a margin on every side: the boxes are drawn with rounded corners and a 0.3
# pad, which extends past the rectangle given to box() and was being clipped by the axes.
fig, ax = plt.subplots(figsize=(FULL, 2.75)); ax.set_axis_off()
ax.set_xlim(-3, 149); ax.set_ylim(-4, 43.5)
def box(x, y, w, h, title, lines, fc='#f2f2f2', ec=INK):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.3,rounding_size=1.0', fc=fc, ec=ec, lw=0.9))
    n = len(lines); top = y + h / 2 + (n * 2.55) / 2 + 1.4
    ax.text(x + w / 2, top, title, ha='center', va='center', fontsize=7.8, color=INK, fontweight='bold')
    for i, ln in enumerate(lines):
        ax.text(x + w / 2, top - 3.4 - i * 3.0, ln, ha='center', va='center', fontsize=7.3, color=INK2)
def arrow(x0, y0, x1, y1):
    ax.annotate('', (x1, y1), (x0, y0), arrowprops=dict(arrowstyle='-|>', color=INK, lw=1.0, shrinkA=0, shrinkB=0))
box(0, 23, 28, 16, 'Atmospheric state', ['u, v, θ′, T, RH', '10 levels × 4 times', '+ validity mask'])
box(0, 1, 28, 16, 'Rainfall history', ['4 times', '+ first difference', '(motion cue)'])
box(32, 23, 25, 16, '3-D convolution', ['collapses levels', '24 channels'])
box(32, 1, 25, 16, '2-D convolution', ['12 channels'])
box(61, 11, 23, 18, 'Encoder', ['concatenate (36)', '2 strided convs', '1/4 resolution'])
box(88, 11, 26, 18, 'Transformer', ['attention over time', 'at each grid cell', '2 layers, 4 heads'], fc='#dbe6ff', ec=C_TRANS)
box(119, 11, 14, 18, 'Decoder', ['upsample', '+ skips'])
box(123, 31, 23, 9, 'Occurrence', ['P(rain ≥ 0.1 mm)'])
box(123, -1, 23, 9, 'Intensity', ['last frame + Δ'])
arrow(28.6, 31, 31.4, 31); arrow(28.6, 9, 31.4, 9)
arrow(57.6, 31, 60.4, 24); arrow(57.6, 9, 60.4, 16)
arrow(84.6, 20, 87.4, 20); arrow(114.6, 20, 118.4, 20)
arrow(129.5, 29.6, 131.5, 30.4); arrow(129.5, 10.4, 131.5, 8.6)
save(fig, 'fig02_architecture.pdf')

# ---- Fig 3: lead-time skill (perfect-model experiment) -------------------------
LEADS = [3, 6, 9, 12]
LT = {'CNTL': dict(eul=[6.398, 9.290, 10.603, 11.343], adv=[5.850, 8.346, 9.847, 10.700], mod=[5.155, 7.698, 7.933, 8.290],
                   ci=[(0.05, 1.28), (-0.18, 1.40), (1.23, 2.59), (1.67, 3.11)]),
      'DA':   dict(eul=[5.969, 8.038, 9.144, 9.850], adv=[5.690, 7.392, 8.342, 9.070], mod=[5.807, 7.387, 7.529, 7.558],
                   ci=[(-0.79, 0.57), (-0.83, 0.73), (-0.00, 1.58), (0.88, 2.12)])}
fig, axs = plt.subplots(2, 2, figsize=(FULL, 4.9), sharex=True, gridspec_kw=dict(height_ratios=[1.35, 1], hspace=0.22, wspace=0.26))
for j, e in enumerate(['CNTL', 'DA']):
    a = axs[0, j]; d = LT[e]; a.grid(True)
    a.plot(LEADS, d['eul'], color=C_REF, marker='s', ms=6, mec='white', mew=0.7, label='Eulerian persistence')
    a.plot(LEADS, d['adv'], color=C_DA, marker='^', ms=6.5, mec='white', mew=0.7, label='Advected persistence')
    a.plot(LEADS, d['mod'], color=C_TRANS, marker='o', ms=6, mec='white', mew=0.7, label='Transformer')
    a.set_ylim(4.5, 12)
    if j == 0: a.set_ylabel('RMSE (mm/3 h)')
    for arr in [d['eul'], d['adv'], d['mod']]:
        a.annotate(f'{arr[-1]:.1f}', (12, arr[-1]), xytext=(5, 0), textcoords='offset points', va='center', fontsize=8)
    panel(a, f'{"a" if j == 0 else "b"}) {e} experiment')
    b = axs[1, j]; b.grid(True)
    pt = [aa - mm for aa, mm in zip(d['adv'], d['mod'])]
    for x, (lo, hi), p in zip(LEADS, d['ci'], pt):
        sig = lo > 0
        b.plot([x, x], [lo, hi], color=C_TRANS if sig else MUTED, lw=2.4, solid_capstyle='butt')
        b.plot(x, p, 'o', ms=7, mfc=C_TRANS if sig else 'white', mec=C_TRANS if sig else MUTED, mew=1.3)
    b.axhline(0, color=INK, lw=0.9); b.set_ylim(-1.2, 3.4); b.set_xticks(LEADS); b.set_xticklabels([f'+{x} h' for x in LEADS])
    b.set_xlabel('Lead time')
    if j == 0: b.set_ylabel('Improvement over\nadvected persistence (mm)')
    panel(b, f'{"c" if j == 0 else "d"}) {e}: model minus baseline')
axs[0, 1].legend(loc='upper left', handlelength=2.2)
axs[1, 1].text(0.03, 0.95, 'Filled: 95% CI above zero', transform=axs[1, 1].transAxes, fontsize=8, va='top')
save(fig, 'fig03_leadtime.pdf')

# ---- Fig 4: tracks and track error ---------------------------------------------
fig, axs = plt.subplots(1, 2, figsize=(FULL, 2.95), gridspec_kw=dict(width_ratios=[1.45, 1], wspace=0.3))
a = axs[0]
draw_coast(a, lw=0.7, color=INK)
for arr, col, mk, lab, z in [(obs_trk, C_OBS, 'o', 'Observed (IBTrACS)', 5), (TRK['CNTL'], C_CNTL, 's', 'WRF CNTL', 6),
                             (TRK['DA'], C_DA, '^', 'WRF DA', 7)]:
    a.plot(arr[:, 1], arr[:, 0], color=col, lw=1.8, zorder=z)
    a.plot(arr[::8, 1], arr[::8, 0], mk, ms=5, mfc='white', mec=col, mew=1.2, zorder=z + 1)
    a.plot([], [], color=col, lw=1.8, marker=mk, ms=5, mfc='white', mec=col, mew=1.2, label=lab)
a.annotate('Start\n24 Oct 00 UTC', (obs_trk[0, 1], obs_trk[0, 0]), xytext=(72.2, 13.0), textcoords='data',
           fontsize=8, fontweight='bold', ha='center', arrowprops=dict(arrowstyle='-', color=INK, lw=0.7))
map_axes(a); a.set_xlabel('Longitude'); a.set_ylabel('Latitude')
a.legend(loc='lower left', handlelength=2.2, fontsize=7.8); panel(a, 'a) Storm tracks')
b = axs[1]; hrs = np.arange(57) * 3; b.grid(True)
b.axvspan(96, 168, color='#eeeeee', zorder=0); b.text(132, 398, 'Held-out window', ha='center', fontsize=8)
b.plot(hrs, TERR['CNTL'], color=C_CNTL, marker='s', markevery=8, ms=4.5, mfc='white', mew=1.1,
       label=f"CNTL (mean {NUM['track_error_km']['CNTL']['mean']:.0f} km)")
b.plot(hrs, TERR['DA'], color=C_DA, marker='^', markevery=8, ms=5, mfc='white', mew=1.1,
       label=f"DA (mean {NUM['track_error_km']['DA']['mean']:.0f} km)")
b.set_xlim(0, 168); b.set_xticks(range(0, 169, 24)); b.set_ylim(0, 420)
b.set_xlabel('Simulation hour'); b.set_ylabel('Track error (km)')
b.legend(loc='upper left', bbox_to_anchor=(0.0, 0.92), handlelength=2.2, fontsize=7.8); panel(b, 'b) Track error')
save(fig, 'fig04_track.pdf')

# ---- Fig 5: rainfall agreement and displacement --------------------------------
# Panel (a) carries dates as well as simulation hours and shades the held-out window; panels
# (b)-(d) all describe that same window, 0000 UTC 28 Oct to 0000 UTC 31 Oct 2019, so (b) shows the
# IMERG rainfall actually observed over it next to the two shift maps computed from it.
HO_LO, HO_HI = 3 * int(TI[0]), 3 * (int(TI[-1]) + 1)          # simulation hours of the held-out window
HO_A, HO_B = T0 + pd.Timedelta(hours=HO_LO), T0 + pd.Timedelta(hours=HO_HI)
HO_LABEL = f'{HO_A:%d} - {HO_B:%d %b %Y}'
HO_FULL = f'{HO_A:%H%M} UTC {HO_A:%d %b} to {HO_B:%H%M} UTC {HO_B:%d %b %Y}'
NUM['heldout_window'] = HO_FULL

fig = plt.figure(figsize=(FULL, 5.15))
gs = fig.add_gridspec(2, 3, height_ratios=[0.80, 1.0], width_ratios=[1.32, 1.0, 1.0],
                      hspace=0.60, wspace=0.42, left=0.065, right=0.880, top=0.94, bottom=0.10)
a = fig.add_subplot(gs[0, :]); a.grid(True)
x = np.arange(56) * 3 + 3
a.axvspan(HO_LO, HO_HI, color='#f0f0f0', zorder=0)
a.plot(x, corr_full['CNTL'], color=C_CNTL, lw=1.4, marker='s', markevery=6, ms=4, mfc='white', mew=1.0, label='WRF CNTL')
a.plot(x, corr_full['DA'], color=C_DA, lw=1.4, marker='^', markevery=6, ms=4.5, mfc='white', mew=1.0, label='WRF DA')
fmt2 = lambda v: '0.00' if abs(v) < 0.005 else f'{v:+.2f}'
for k, (lo, hi) in periods.items():
    a.axvline(lo * 3, color=MUTED, lw=0.7)
    a.text((lo + hi) / 2 * 3 + 1.5, 0.9, f"{k.capitalize()}: CNTL {fmt2(NUM['corr_periods']['CNTL'][k])}, DA {fmt2(NUM['corr_periods']['DA'][k])}",
           ha='center', fontsize=8)
a.text((HO_LO + HO_HI) / 2, -0.30, 'held-out window', ha='center', fontsize=7.6, style='italic', color=INK2)
a.axhline(0, color=INK, lw=0.8); a.set_xlim(0, 168); a.set_ylim(-0.35, 1.0)
HRS = list(range(0, 169, 24))
a.set_xticks(HRS)
a.set_xticklabels([f'{h}\n{T0 + pd.Timedelta(hours=h):%d %b}' for h in HRS])
a.set_xlabel('Simulation hour (end of 3-h accumulation) and date at 0000 UTC')
a.set_ylabel('Correlation\nwith IMERG')
a.legend(loc='lower left', ncol=2, handlelength=2.2); panel(a, 'a) Spatial correlation of 3-h rainfall with IMERG')

# (b) what was actually observed over the held-out window
b = fig.add_subplot(gs[1, 0])
ho_acc = OBS.sum(0)
HO_LV = [5, 10, 20, 30, 50, 75, 100, 150, 200, 250, 300, 400]
hcm, hnorm = grads_cmap(HO_LV)
imb = b.pcolormesh(LON, LAT, ho_acc, cmap=hcm, norm=hnorm, shading='nearest', rasterized=True)
draw_coast(b, lw=0.6, color=INK)
map_axes(b, xt=(60, 66, 72), yt=(12, 16, 20))
panel(b, 'b) IMERG observed rainfall')
b.text(0.035, 0.055, HO_LABEL, transform=b.transAxes, ha='left', va='bottom', fontsize=7.4,
       fontweight='bold', color=INK, bbox=dict(fc='white', ec=INK, lw=0.6, pad=1.5), zorder=7)

COR_LV = [0.0, 0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4, 0.45, 0.5, 0.55]
ccm, cnorm = grads_cmap(COR_LV)
ext_km = [-SH * DLON_KM, SH * DLON_KM, -SH * DLAT_KM, SH * DLAT_KM]
shift_axes = []
for j, e in enumerate(['CNTL', 'DA']):
    a2 = fig.add_subplot(gs[1, j + 1]); shift_axes.append(a2)
    M = shiftmap[e]; sft = NUM['shift'][e]
    im = a2.imshow(M, origin='lower', extent=ext_km, cmap=ccm, norm=cnorm, aspect='auto', rasterized=True)
    a2.plot(0, 0, '+', color=INK, ms=9, mew=1.5)
    a2.plot(sft['east_cells'] * DLON_KM, sft['north_cells'] * DLAT_KM, 'o', ms=7, mfc='white', mec=INK, mew=1.4)
    a2.annotate(f"Max r = {sft['best']:.2f}\n{sft['dist_km']:.0f} km",
                (sft['east_cells'] * DLON_KM, sft['north_cells'] * DLAT_KM),
                xytext=(-10, -28) if e == 'CNTL' else (-9, 14), ha='right',
                textcoords='offset points', fontsize=8, fontweight='bold')
    a2.text(0.03, 0.96, f"Unshifted r = {sft['zero']:.2f}", transform=a2.transAxes, fontsize=7.8, va='top',
            fontweight='bold', bbox=dict(fc='white', ec=INK, lw=0.6, pad=1.5))
    a2.set_xlabel('Eastward shift (km)')
    a2.set_ylabel('Northward (km)' if j == 0 else '')
    if j == 1: a2.set_yticklabels([])
    a2.text(0.03, 0.04, HO_LABEL, transform=a2.transAxes, fontsize=7.4, va='bottom', ha='left',
            fontweight='bold', bbox=dict(fc='white', ec=INK, lw=0.6, pad=1.5))
    panel(a2, f'{"c" if j == 0 else "d"}) WRF {e} shift')

fig.canvas.draw()
pb = b.get_position(original=False)
cax1 = fig.add_axes([pb.x0, pb.y0 - 0.085, pb.width, 0.016])
cb1 = fig.colorbar(imb, cax=cax1, orientation='horizontal', extend='both', ticks=HO_LV[::2], extendfrac=0.06)
cb1.set_label('Observed rainfall (mm)', fontweight='bold', fontsize=8)
cb1.ax.tick_params(labelsize=7.2); cb1.outline.set_edgecolor(INK); cb1.outline.set_linewidth(0.8)

p1, p2 = shift_axes[0].get_position(original=False), shift_axes[1].get_position(original=False)
cax2 = fig.add_axes([p2.x1 + 0.016, p1.y0, 0.014, p1.height])
cb2 = fig.colorbar(im, cax=cax2, extend='both', ticks=COR_LV[::2], extendfrac=0.06)
cb2.set_label('Mean spatial correlation', fontweight='bold'); cb2.outline.set_edgecolor(INK)
save(fig, 'fig05_displacement.pdf')

# ---- Fig 6 and 7: maps ----------------------------------------------------------
MAP8 = [('IMERG observed', OBS), ('WRF CNTL', FIELDS['WRF CNTL (raw)']), ('WRF DA', FIELDS['WRF DA (raw)']),
        ('Blurred WRF DA', FIELDS['Blurred WRF DA']), ('IMERG advected', ADV),
        ('Transformer CNTL', FIELDS['Transformer CNTL']), ('Transformer DA', FIELDS['Transformer DA']),
        ('U-Net DA', FIELDS['U-Net DA'])]
H, W = OBS.shape[1:]
def peak_rc(f): r, c = np.unravel_index(int(np.argmax(f)), f.shape); return r, c
rows = []
for k in range(len(TE)):
    pk = [peak_rc(f[k]) for _, f in MAP8]
    rows.append(dict(k=k, weakest=min(float(f[k].max()) for _, f in MAP8), edge=min(min(r, H - 1 - r, c, W - 1 - c) for r, c in pk)))
elig = sorted([r for r in rows if r['edge'] >= 6], key=lambda r: -r['weakest'])
KSEL = elig[0]['k']; NUM['map_timestep'] = dict(test_index=KSEL, window=win_label(TI[KSEL]), weakest_peak=round(elig[0]['weakest'], 1))
KLATE = 23; NUM['late_timestep'] = dict(test_index=KLATE, window=win_label(TI[KLATE]))
def score_label(f, k):
    fs = fss_steps(f[k][None], OBS[k][None], 5.0, 5)[0]
    return f'FSS {fs:.2f}, max {f[k].max():.0f} mm'
def maps(panels, k, ncol, fname, h):
    nrow = int(np.ceil(len(panels) / ncol))
    fig, axs = plt.subplots(nrow, ncol, figsize=(FULL, h), squeeze=False,
                            gridspec_kw=dict(wspace=0.08, hspace=0.36 if nrow > 1 else 0.1))
    for i, a in enumerate(axs.ravel()):
        if i >= len(panels): a.set_axis_off(); continue
        name, f = panels[i]
        im = a.pcolormesh(LON, LAT, f[k], cmap=RAIN_CM, norm=RAIN_NORM, shading='nearest', rasterized=True)
        draw_coast(a, lw=0.55, color=INK)
        map_axes(a, left=(i % ncol == 0), bottom=(i // ncol == nrow - 1))
        a.tick_params(labelsize=7.5)
        a.text(0.5, 1.13, f'{chr(97 + i)}) {name}', transform=a.transAxes, fontsize=8.3, fontweight='bold', ha='center', va='bottom')
        a.text(0.5, 1.02, f'max {f[k].max():.0f} mm' if i == 0 else score_label(f, k),
               transform=a.transAxes, fontsize=7.2, ha='center', va='bottom')
    colorbar(fig, im, axs, 'Rainfall (mm/3 h)', RAIN_LV if nrow > 1 else [0.5, 2, 10, 20, 40, 80],
             fraction=0.016, pad=0.012, shrink=0.92 if nrow > 1 else 1.0, aspect=30 if nrow > 1 else 11)
    save(fig, fname)
maps(MAP8, KSEL, 4, 'fig06_maps.pdf', 2.72)
maps([MAP8[0], MAP8[1], MAP8[2], MAP8[6]], KLATE, 4, 'fig07_maps_late.pdf', 2.05)

# ---- Fig 8: performance diagrams ------------------------------------------------
PD_SERIES = [('WRF CNTL (raw)', C_CNTL, 'o', False), ('WRF DA (raw)', C_CNTL, 'o', True),
             ('Blurred WRF CNTL', C_BLUR, 's', False), ('Blurred WRF DA', C_BLUR, 's', True),
             ('Transformer CNTL', C_TRANS, 'D', False), ('Transformer DA', C_TRANS, 'D', True),
             ('U-Net CNTL', C_UNET, '^', False), ('U-Net DA', C_UNET, '^', True),
             ('IMERG advected', C_OBS, '*', True)]
fig, axs = plt.subplots(1, 2, figsize=(FULL, 3.35), gridspec_kw=dict(wspace=0.24))
sr = np.linspace(0.01, 1, 200); pod = np.linspace(0.01, 1, 200); SR, POD = np.meshgrid(sr, pod)
CSI = 1 / (1 / SR + 1 / POD - 1)
for a, q, lab in zip(axs, [1.0, 5.0], ['a', 'b']):
    cs = a.contour(SR, POD, CSI, levels=np.arange(0.1, 1.0, 0.1), colors='#b5b5b5', linewidths=0.7)
    a.clabel(cs, levels=[0.2, 0.4, 0.6, 0.8], fmt='CSI %.1f', fontsize=7, colors=MUTED, inline_spacing=2)
    for b_ in [0.5, 0.8, 1, 1.25, 2, 4]:
        a.plot([0, min(1, 1 / b_)], [0, min(1, b_)], color='#9a9a9a', lw=0.6, ls='--', zorder=1)
        xy = (1 / b_, 1.0) if b_ >= 1 else (1.0, b_)
        a.text(xy[0] + (0 if b_ >= 1 else 0.015), xy[1] + (0.012 if b_ >= 1 else 0), f'{b_:g}',
               ha='center' if b_ >= 1 else 'left', va='bottom' if b_ >= 1 else 'center', fontsize=7, color=MUTED)
    for n, col, mk, filled in PD_SERIES:
        (p_, s_), ci = CAT[q][n]
        a.plot([ci[0][1], ci[1][1]], [p_, p_], color=col, lw=1.0)
        a.plot([s_, s_], [ci[0][0], ci[1][0]], color=col, lw=1.0)
        a.plot(s_, p_, mk, ms=10 if mk == '*' else 6.5, mfc=col if filled else 'white', mec=col, mew=1.4, zorder=5)
    a.set_xlim(0, 1); a.set_ylim(0, 1); a.set_aspect('equal')
    a.set_xlabel('Success ratio (1 − FAR)')
    panel(a, f'{lab}) Threshold {q:g} mm/3 h', y=1.07)
axs[0].set_ylabel('Probability of detection')
hand = [Line2D([], [], color=C_CNTL, marker='o', ls='', mfc=C_CNTL, label='Raw WRF'),
        Line2D([], [], color=C_BLUR, marker='s', ls='', mfc=C_BLUR, label='Blurred WRF'),
        Line2D([], [], color=C_TRANS, marker='D', ls='', mfc=C_TRANS, label='Transformer'),
        Line2D([], [], color=C_UNET, marker='^', ls='', mfc=C_UNET, label='U-Net'),
        Line2D([], [], color=C_OBS, marker='*', ls='', ms=10, label='IMERG advected'),
        Line2D([], [], color=C_REF, marker='h', ls='', ms=7, mfc='white', mew=1.4, label='Open: CNTL inputs'),
        Line2D([], [], color=C_REF, marker='h', ls='', ms=7, mfc=C_REF, label='Filled: DA inputs')]
fig.legend(handles=hand, loc='upper center', ncol=4, bbox_to_anchor=(0.5, 0.0), handletextpad=0.3, columnspacing=1.2)
save(fig, 'fig08_performance.pdf')

# ---- Fig 9: FSS against spatial scale -------------------------------------------
km = [w * (DLAT_KM + DLON_KM) / 2 for w in WINDOWS]
fig, axs = plt.subplots(2, 2, figsize=(FULL, 4.75), sharex=True, gridspec_kw=dict(hspace=0.3, wspace=0.2))
for i, q in enumerate([1.0, 5.0]):
    for j, e in enumerate(['CNTL', 'DA']):
        a = axs[i, j]; a.grid(True)
        for n, col, mk, lab in [(f'WRF {e} (raw)', C_CNTL, 'o', 'Raw WRF'), (f'Blurred WRF {e}', C_BLUR, 's', 'Blurred WRF'),
                                (f'Transformer {e}', C_TRANS, 'D', 'Transformer'), (f'U-Net {e}', C_UNET, '^', 'U-Net')]:
            a.plot(km, FSSW[q][n], color=col, marker=mk, ms=5, mec='white', mew=0.6, label=lab)
        a.plot(km, FSSW[q]['IMERG advected'], color=C_OBS, lw=1.3, ls='--', marker='*', ms=7, label='IMERG advected')
        u = NUM['fss_useful'][f'{q:g}mm']; a.axhline(u, color=MUTED, lw=1.1, label='Useful-skill threshold')
        a.set_xscale('log'); a.set_xticks([20, 50, 100, 200, 500]); a.set_xticklabels(['20', '50', '100', '200', '500'])
        a.minorticks_off(); a.set_ylim(0, 1.02)
        if i == 1: a.set_xlabel('Neighbourhood width (km)')
        if j == 0: a.set_ylabel('Fractions Skill Score')
        panel(a, f'{chr(97 + 2 * i + j)}) {e} inputs, {q:g} mm')
h_, l_ = axs[0, 0].get_legend_handles_labels()
fig.legend(h_, l_, loc='upper center', ncol=3, bbox_to_anchor=(0.5, 0.03), columnspacing=1.6, handlelength=2.2)
save(fig, 'fig09_fss_scale.pdf')

# ---- Fig 10: training-set size ----------------------------------------------------
fig, axs = plt.subplots(1, 2, figsize=(FULL, 2.9), sharey=True, gridspec_kw=dict(wspace=0.1))
CAP = 12.5
for j, e in enumerate(['CNTL', 'DA']):
    a = axs[j]; d = SCAL[e]; a.grid(True)
    for n, col, mk, ls in [('Raw WRF', C_CNTL, 'o', '-'), ('Zero forecast', C_REF, 'x', '--'),
                           ('Blurred WRF', C_BLUR, 's', '-'), ('U-Net', C_UNET, '^', '-'),
                           ('Transformer', C_TRANS, 'D', '-'), ('IMERG advected', C_OBS, '*', '--')]:
        y = np.array(d[n]); yc = np.minimum(y, CAP)
        a.plot(NTRAIN, yc, color=col, marker=mk, ms=7 if mk == '*' else 5.5, mec=col if mk == 'x' else 'white',
               mew=1.2 if mk == 'x' else 0.6, ls=ls, lw=1.5, label=n)
        for xx, yy in zip(NTRAIN, y):
            if yy > CAP:
                a.plot(xx, CAP, marker='^', ms=7, color=col, mec='white', mew=0.6, clip_on=False, zorder=6)
                a.annotate(f'{yy:.1f}', (xx, CAP), xytext=(6, -4), textcoords='offset points', fontsize=8, fontweight='bold')
    a.set_ylim(0, CAP); a.set_xticks(NTRAIN); a.set_xlabel('Training sequences in fold')
    panel(a, f'{"a" if j == 0 else "b"}) {e} inputs')
axs[0].set_ylabel('Cross-validated RMSE (mm/3 h)')
h_, l_ = axs[0].get_legend_handles_labels()
fig.legend(h_, l_, loc='upper center', ncol=6, bbox_to_anchor=(0.5, -0.07), columnspacing=1.0, handlelength=2.2)
save(fig, 'fig10_scaling.pdf')

json.dump(NUM, open(os.path.join(HERE, 'analysis_numbers.json'), 'w'), indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
print('done')
