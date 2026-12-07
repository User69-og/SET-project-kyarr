# =============================================================================
#  SIX-PANEL COMPARISON AGAINST IMERG  —  append as a NEW CELL at the bottom of
#  setproject.ipynb (SET_imerg_verification), AFTER cell 9 has run.
#
#  Produces the panel layout requested by the guide:
#      IMERG (observed) | WRF CNTL | WRF DA | AI-CNTL | AI-DA | AI-CNTL+DA
#
#  and stamps the exact UTC accumulation window on every panel, so all six
#  panels are provably the same 3-hour period.
#
#  ---------------------------------------------------------------------------
#  PROTOCOL DISCLOSURE — read before running.
#  This scores two NEW configurations (CNTL-only and DA-only training) on the
#  held-out test window. That is a 4th evaluation of that window. It is
#  reporting, not selection: the DEF configuration is unchanged, nothing is
#  being chosen on these numbers, and no hyperparameter depends on them.
#  This must be stated in the paper's methods section.
#  ---------------------------------------------------------------------------
#
#  Runtime: ~3x the single training run (3 variants x N_SEEDS_FIG seeds).
#  With N_SEEDS_FIG = 4 on a T4 expect roughly 25-35 min. Drop to 2 for a
#  quick look; keep 4 for anything that goes in the paper.
# =============================================================================

import time, copy, numpy as np, matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm

N_SEEDS_FIG       = 4        # seeds per variant; 4 matches the rest of the paper
JOINT_PANEL_INPUT = 'CNTL'   # which inputs the AI-CNTL+DA panel is run on
SAVE_DIR          = '/kaggle/working/figs'
ALL_TEST_STEPS    = False    # True = a 6-panel figure for every one of the 24 test steps
IMERG_HOURLY_DEMO = True     # IMERG-only hourly strip (see note below)

# -----------------------------------------------------------------------------
#  ON PLOTTING AT 1-HOUR INTERVALS
#  WRF was written with history_interval = 180, so CNTL, DA and every AI field
#  exist ONLY as 3-hour accumulations - 56 of them. They cannot be plotted
#  hourly; there is no hourly field to plot, and interpolating one would be
#  fabricating data.
#
#  IMERG is half-hourly, so observations alone CAN be shown at 1 h (or 30 min).
#  But mixing 1-hourly IMERG with 3-hourly WRF/AI panels would break the
#  same-window requirement, so the six-panel comparison stays at 3 h and the
#  hourly view below is IMERG-only and labelled as such.
#
#  Hourly six-panel figures need WRF re-run with history_interval = 60. That
#  also raises the training set from 52 to ~164 sequences. Once such a run
#  exists this script produces hourly figures unchanged.
# -----------------------------------------------------------------------------

import os; os.makedirs(SAVE_DIR, exist_ok=True)

# --- WRF time base -----------------------------------------------------------
# rain_cntl.nc: "minutes since 2019-10-24 00:00", 57 steps at 180-min spacing.
# Increment index i = accumulation over [T0 + 3i h, T0 + 3(i+1) h].
T0 = np.datetime64('2019-10-24T00:00')

def win_utc(inc):
    """(start, end) datetime64 of the 3-h accumulation window for increment inc."""
    return T0 + np.timedelta64(3 * inc, 'h'), T0 + np.timedelta64(3 * (inc + 1), 'h')

def win_label(inc):
    a, b = win_utc(inc)
    return f'{str(a)[:10]}  {str(a)[11:16]}-{str(b)[11:16]} UTC'

# --- fallbacks ---------------------------------------------------------------
# Anything this cell needs that a later notebook cell would normally have
# defined is defined here if missing, so the cell runs after cells 1-7 alone.
# Nothing is overwritten: if the notebook already defined it, its version wins.
_added = []
try: ti
except NameError: ti = TE + SEQ_LEN; _added.append('ti')
try: OBS
except NameError: OBS = IM[ti]; _added.append('OBS')

try: infer
except NameError:
    _added.append('infer/cal_tau/cal_gain')
    @torch.no_grad()
    def infer(m, e, idx, tau=0.5):
        m.eval(); out = []
        for i in idx:
            x  = torch.from_numpy(D[e]['Xn'][i:i + SEQ_LEN])[None].to(device)
            rh = torch.from_numpy(D[e]['yl'][i:i + SEQ_LEN])[None].to(device)
            o, i_ = m(x, rh)
            r = np.expm1(np.clip(i_[0].cpu().numpy(), 0, None) * D[e]['scale'])
            p = torch.sigmoid(o)[0].cpu().numpy()
            out.append(np.where(p >= tau, r, 0.0))
        return np.clip(np.array(out), 0, None)

    def cal_tau(m, e):
        truth = D[e]['yraw'][VA + SEQ_LEN]
        obs   = max((truth >= CAL_THR).sum(), 1); best, err = 0.5, np.inf
        for tau in np.arange(0.05, 0.96, 0.05):
            fb = (infer(m, e, VA, tau) >= CAL_THR).sum() / obs
            if abs(fb - 1) < err: err, best = abs(fb - 1), float(tau)
        return best

    def cal_gain(pred, truth, thrs=(1.0, 5.0, 10.0)):
        best, err = 1.0, np.inf
        for g in np.arange(0.8, 2.01, 0.05):
            p  = pred * g
            e_ = sum(abs((p >= t).sum() / max((truth >= t).sum(), 1) - 1.0) for t in thrs)
            if e_ < err: err, best = e_, float(g)
        return best

try: fss
except NameError:
    _added.append('rmse/corr/cat/fss')
    def rmse(a, b): return float(np.sqrt(np.mean((a - b) ** 2)))
    def corr(a, b):
        r = [np.corrcoef(a[i].ravel(), b[i].ravel())[0, 1] for i in range(len(a))]
        return float(np.nanmean(r))
    def cat(p, t, thr):
        P, T = p >= thr, t >= thr
        h, mi, fa = int((P & T).sum()), int((~P & T).sum()), int((P & ~T).sum())
        return dict(POD=h / max(h + mi, 1), FAR=fa / max(h + fa, 1),
                    CSI=h / max(h + mi + fa, 1), FBias=(h + fa) / max(h + mi, 1))
    def fss(p, t, thr, win=5):
        o = []
        for i in range(len(p)):
            pf = uniform_filter((p[i] >= thr).astype(float), size=win)
            tf = uniform_filter((t[i] >= thr).astype(float), size=win)
            n_ = np.mean((pf - tf) ** 2); d_ = np.mean(pf ** 2) + np.mean(tf ** 2)
            if d_ > 1e-10: o.append(1 - n_ / d_)
        return float(np.mean(o)) if o else np.nan

if _added: print('defined locally (not found in session):', ', '.join(_added))

print('test window covers:')
print(f'  first target  {win_label(ti[0])}   (increment {ti[0]})')
print(f'  last  target  {win_label(ti[-1])}   (increment {ti[-1]})')

# --- training variants -------------------------------------------------------
# Identical to train() in cell 9, except the set of experiments pooled for
# training is a parameter instead of the global EXPS.
def train_v(seed, tr_exps):
    set_seed(seed)
    st = [(D[e]['Xn'], D[e]['yl'], D[e]['yraw'], TR) for e in tr_exps]
    sv = [(D[e]['Xn'], D[e]['yl'], D[e]['yraw'], VA) for e in tr_exps]
    m   = Net(N_CH, N_LEV).to(device)
    opt = torch.optim.AdamW(m.parameters(), lr=LR, weight_decay=WD)
    sch = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=EPOCHS, eta_min=1e-5)
    tl  = DataLoader(MultiDS(st, crop=CROP), batch_size=BATCH, shuffle=True)
    vl  = DataLoader(MultiDS(sv), batch_size=2)
    bce = nn.BCEWithLogitsLoss(); best, bs = np.inf, None

    def bl(o, i_, t, raw):
        w = (raw >= WET).float(); l = bce(o, w)
        return l + ((((i_ - t) ** 2) * w).sum() / w.sum() if w.sum() > 0 else 0)

    for ep in range(EPOCHS):
        m.train()
        for x, rh, t, raw in tl:
            x, rh, t, raw = x.to(device), rh.to(device), t.to(device), raw.to(device)
            opt.zero_grad(); o, i_ = m(x, rh); l = bl(o, i_, t, raw)
            if torch.isnan(l): continue
            l.backward(); nn.utils.clip_grad_norm_(m.parameters(), 1.0); opt.step()
        sch.step(); m.eval(); v = 0.0
        with torch.no_grad():
            for x, rh, t, raw in vl:
                x, rh, t, raw = x.to(device), rh.to(device), t.to(device), raw.to(device)
                o, i_ = m(x, rh); v += bl(o, i_, t, raw).item()
        v /= max(len(vl), 1)
        if ep >= MIN_SEL_EPOCH and v < best: best, bs = v, copy.deepcopy(m.state_dict())
    if bs is None: bs = copy.deepcopy(m.state_dict())
    m.load_state_dict(bs); return m


# variant name -> (experiments pooled for training, experiments to infer on)
VARIANTS = {
    'CNTL-only' : (['CNTL'],         ['CNTL']),
    'DA-only'   : (['DA'],           ['DA']),
    'joint'     : (['CNTL', 'DA'],   ['CNTL', 'DA']),
}

t0 = time.time(); AIV = {}
for vname, (tr_exps, inf_exps) in VARIANTS.items():
    acc = {e: [] for e in inf_exps}
    for sd in range(N_SEEDS_FIG):
        m = train_v(sd, tr_exps)
        for e in inf_exps:
            tau = cal_tau(m, e)                                    # fitted on WRF validation
            g   = cal_gain(infer(m, e, VA, tau), D[e]['yraw'][VA + SEQ_LEN])
            acc[e].append(infer(m, e, TE, tau) * g)
        print(f'  {vname:<10} seed {sd} done ({time.time() - t0:.0f}s)')
    AIV[vname] = {e: np.mean(acc[e], 0) for e in inf_exps}
print(f'all variants trained in {(time.time() - t0) / 60:.1f} min')

# --- the six fields ----------------------------------------------------------
P6 = {
    'IMERG (observed)'      : OBS,
    'WRF CNTL'              : Yraw['CNTL'][ti],
    'WRF DA'                : Yraw['DA'][ti],
    'AI-CNTL'               : AIV['CNTL-only']['CNTL'],
    'AI-DA'                 : AIV['DA-only']['DA'],
    f'AI-CNTL+DA ({JOINT_PANEL_INPUT} in)': AIV['joint'][JOINT_PANEL_INPUT],
}

# --- metrics table -----------------------------------------------------------
SCORED = {k: v for k, v in P6.items() if k != 'IMERG (observed)'}
SCORED['AI-CNTL+DA (DA in)']  = AIV['joint']['DA']      # extra row, not plotted
SCORED['IMERG persistence']   = IM[ti - 1]

print()
print('=' * 96)
print('SCORED AGAINST IMERG OBSERVATIONS   (24 test timesteps, '
      f'{N_SEEDS_FIG}-seed ensembles)')
print('=' * 96)
print(f'{"field":<24}{"RMSE":>8}{"Bias":>9}{"Corr":>8}{"CSI@1":>8}'
      f'{"FBias@1":>9}{"FSS@1":>8}{"FSS@5":>8}')
print('-' * 96)
for k, v in SCORED.items():
    c = cat(v, OBS, 1.0)
    print(f'{k:<24}{rmse(v, OBS):>8.3f}{np.mean(v - OBS):>+9.3f}{corr(v, OBS):>8.3f}'
          f'{c["CSI"]:>8.3f}{c["FBias"]:>9.2f}'
          f'{fss(v, OBS, 1.0):>8.3f}{fss(v, OBS, 5.0):>8.3f}')
print('=' * 96)

# --- six-panel maps ----------------------------------------------------------
lat, lon = cn.lat.values, cn.lon.values
lv   = [0, 0.5, 1, 2, 5, 10, 20, 35, 50, 80, 120]
cmap = plt.get_cmap('YlGnBu', len(lv) - 1); norm = BoundaryNorm(lv, cmap.N)

peak  = int(np.argmax(OBS.reshape(len(OBS), -1).mean(1)))
picks = list(range(len(ti))) if ALL_TEST_STEPS else sorted({0, len(ti) // 3, peak, len(ti) - 1})
print('\nplotting test indices', picks, f'(peak observed rain at {peak})')

for k in picks:
    fig, axes = plt.subplots(2, 3, figsize=(16.5, 8.6))
    ax = axes.ravel()
    for j, (name, field) in enumerate(P6.items()):
        f  = field[k]
        im = ax[j].pcolormesh(lon, lat, f, cmap=cmap, norm=norm)
        if name == 'IMERG (observed)':
            sub = f'mean {f.mean():.2f}   max {f.max():.1f} mm'
        else:
            sub = (f'CSI@1 {cat(f[None], OBS[k][None], 1.0)["CSI"]:.2f}   '
                   f'FSS@1 {fss(f[None], OBS[k][None], 1.0):.2f}   '
                   f'max {f.max():.1f} mm')
        # every panel carries the identical accumulation window
        ax[j].set_title(f'{name}\n{sub}\n{win_label(ti[k])}', fontsize=9.5)
        ax[j].set_aspect('equal')
    for a in axes[-1]: a.set_xlabel('lon')
    for a in axes[:, 0]: a.set_ylabel('lat')
    fig.colorbar(im, ax=axes, label='3-h rainfall (mm)', fraction=0.02, pad=0.02)
    fig.suptitle(f'Cyclone Kyarr — 3-hourly rainfall, all panels {win_label(ti[k])}'
                 f'   (test timestep {k}, increment {ti[k]})', y=0.98, fontsize=12)
    out = f'{SAVE_DIR}/fig8_sixpanel_t{k:02d}.png'
    fig.savefig(out, dpi=150, bbox_inches='tight')
    print('saved', out)
    plt.show()

# --- IMERG-only hourly view (observations support 1 h; WRF/AI do not) --------
if IMERG_HOURLY_DEMO:
    import glob, re
    try:
        _RAW, _VAR = RAW_DIR, VAR          # defined by the IMERG regeneration cell
    except NameError:
        _RAW = '/kaggle/input/datasets/nirmitpujara/imerg-raw/imerg data'
        _VAR = 'GPM_3IMERGHH_07_precipitation'

    gran = {}
    for fp in sorted(glob.glob(f'{_RAW}/*.nc')):
        m = re.search(r'\.(\d{14})\.', fp)
        if m: gran[np.datetime64(
            f'{m.group(1)[:4]}-{m.group(1)[4:6]}-{m.group(1)[6:8]}T'
            f'{m.group(1)[8:10]}:{m.group(1)[10:12]}')] = fp

    # hourly windows spanning the same period as the plotted 3-h test steps
    h_end = [win_utc(ti[k])[1] for k in picks]
    hours = sorted({e - np.timedelta64(j, 'h') for e in h_end for j in (2, 1, 0)})

    built, labels = [], []
    for hE in hours:
        need = [hE - np.timedelta64(60, 'm'), hE - np.timedelta64(30, 'm')]
        if not all(t in gran for t in need):
            print(f'  skip {hE} - granules missing'); continue
        acc = sum(xr.open_dataset(gran[t])[_VAR].values[0] for t in need) * 0.5
        built.append(acc); labels.append(hE)

    if built:
        g0  = xr.open_dataset(gran[need[0]])
        ilat, ilon = g0.lat.values, g0.lon.values
        da_ = xr.DataArray(np.array(built), dims=('t', 'lat', 'lon'),
                           coords={'t': np.arange(len(built)), 'lat': ilat, 'lon': ilon})
        HR  = da_.interp(lat=cn.lat, lon=cn.lon).values     # onto the WRF grid

        ncol = 3; nrow = int(np.ceil(len(HR) / ncol))
        fig, axes = plt.subplots(nrow, ncol, figsize=(5.5 * ncol, 3.5 * nrow),
                                 squeeze=False)
        for j, a in enumerate(axes.ravel()):
            if j >= len(HR): a.axis('off'); continue
            im = a.pcolormesh(lon, lat, HR[j], cmap=cmap, norm=norm)
            s  = labels[j] - np.timedelta64(1, 'h')
            a.set_title(f'IMERG observed\n{str(s)[:10]}  '
                        f'{str(s)[11:16]}-{str(labels[j])[11:16]} UTC', fontsize=9.5)
            a.set_aspect('equal')
        fig.colorbar(im, ax=axes, label='1-h rainfall (mm)', fraction=0.02, pad=0.02)
        fig.suptitle('Hourly observed rainfall (IMERG only — WRF and AI exist '
                     'at 3-h resolution only)', y=0.99, fontsize=12)
        out = f'{SAVE_DIR}/fig9_imerg_hourly.png'
        fig.savefig(out, dpi=150, bbox_inches='tight'); print('saved', out)
        plt.show()
