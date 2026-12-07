"""Figures for the leave-one-storm-out generalisation study.

G1  held-out RMSE by storm, both leads          - "it beats the baselines on every unseen storm"
G2  the pre-committed criterion, with 95% CIs   - "and the intervals exclude zero"
G3  a spatial case from the held-out Kyarr fold - "this is what the improvement looks like"

Style is taken from make_figures.py so these sit beside the manuscript figures unchanged.
Numbers come from kaggle_out/ckpt/results.json and the stored predictions; nothing is retyped.

Run:  python make_generalisation_figures.py
"""
import os, json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm, ListedColormap
from scipy.ndimage import gaussian_filter

HERE = os.path.dirname(os.path.abspath(__file__))
CKPT = os.path.join(HERE, 'kaggle_out', 'ckpt')
OUT = os.path.join(HERE, 'figures_generalisation')
PNG_OUT = os.path.join(HERE, 'word', 'figures_png')
for d in (OUT, PNG_OUT):
    os.makedirs(d, exist_ok=True)

# ----------------------------------------------------------------- house style
INK, MUTED, GRID = '#000000', '#6e6e6e', '#dcdcdc'
C_TRANS, C_UNET, C_BLUR, C_REF = '#0033ff', '#e67e00', '#9933cc', '#7f7f7f'
C_PERS = '#000000'
GRADS = ['#78b9fa', '#96d2fa', '#b4f0fa', '#fffaaa', '#ffe878', '#ffc03c',
         '#ffa000', '#ff6000', '#e11400', '#c00000', '#a50000']
plt.rcParams.update({
    'font.family': 'serif', 'font.serif': ['Times New Roman', 'Times', 'DejaVu Serif'],
    'mathtext.fontset': 'stix', 'font.size': 9, 'axes.titlesize': 9.5, 'axes.titleweight': 'bold',
    'axes.labelsize': 9.5, 'axes.labelweight': 'bold', 'xtick.labelsize': 8.5,
    'ytick.labelsize': 8.5, 'legend.fontsize': 8.3, 'axes.edgecolor': INK, 'axes.linewidth': 0.9,
    'axes.labelcolor': INK, 'xtick.color': INK, 'ytick.color': INK,
    'xtick.major.width': 0.8, 'ytick.major.width': 0.8,
    'axes.spines.top': True, 'axes.spines.right': True, 'axes.grid': False,
    'grid.color': GRID, 'grid.linewidth': 0.5, 'grid.linestyle': '-', 'axes.axisbelow': True,
    'legend.frameon': True, 'legend.edgecolor': INK, 'legend.fancybox': False,
    'legend.framealpha': 1.0, 'lines.linewidth': 1.6, 'lines.markersize': 5,
    'savefig.dpi': 300, 'savefig.bbox': 'tight', 'savefig.pad_inches': 0.04, 'pdf.fonttype': 42,
})
FULL = float(os.environ.get('FIG_FULL_IN', 6.5))  # inches; 6.5 in = 165 mm
HALF = FULL / 2.03

STORMS = ['Gonu-2007', 'Mekunu-2018', 'Luban-2018', 'Kyarr-2019']
SHORT = {s: s.replace('-', '\n') for s in STORMS}
LEADS = [1, 2]
STEP_H = 3.0

# ERA5 request box: [north, west, south, east] at 0.25 deg
LAT = np.linspace(30, 0, 121)
LON = np.linspace(40, 90, 201)

COAST = os.path.join(HERE, 'phase2_outputs', 'ne_50m_coastline.geojson')


def panel(ax, s, x=0.5, y=1.02):
    ax.text(x, y, s, transform=ax.transAxes, fontsize=9.5, fontweight='bold',
            color=INK, ha='center', va='bottom')


def save(fig, name):
    fig.savefig(os.path.join(OUT, name), dpi=300)
    fig.savefig(os.path.join(PNG_OUT, name), dpi=300)
    plt.close(fig)
    print('  wrote', name)


def draw_coast(ax, lw=0.5, color='#3a3a38'):
    if not os.path.exists(COAST):
        return
    geo = json.load(open(COAST, encoding='utf-8'))
    for ft in geo['features']:
        g = ft['geometry']
        parts = g['coordinates'] if g['type'] == 'MultiLineString' else [g['coordinates']]
        for part in parts:
            a = np.asarray(part)
            if (a[:, 0].max() < LON.min() or a[:, 0].min() > LON.max()
                    or a[:, 1].max() < LAT.min() or a[:, 1].min() > LAT.max()):
                continue
            ax.plot(a[:, 0], a[:, 1], color=color, lw=lw, zorder=3, solid_capstyle='round')


# ----------------------------------------------------------------- results
with open(os.path.join(CKPT, 'results.json'), encoding='utf-8') as fh:
    RES = json.load(fh)


def hard_key(fold):
    return [k for k in fold if k.startswith('blurred')][0]


# ============================================================ G1  RMSE by storm
def fig_g1():
    series = [('zero', 'Zero forecast', C_REF, '///'),
              ('persistence', 'Persistence', C_PERS, None),
              ('__hard__', 'Blurred persistence', C_BLUR, None),
              ('transformer', 'Transformer', C_TRANS, None),
              ('unet', 'U-Net', C_UNET, None)]

    fig, axs = plt.subplots(1, 2, figsize=(FULL, 2.9), sharey=True)
    x = np.arange(len(STORMS))
    w = 0.16
    for ax, lead in zip(axs, LEADS):
        for j, (key, label, col, hatch) in enumerate(series):
            vals = []
            for s in STORMS:
                fold = RES[f'{lead}|{s}']
                k = hard_key(fold) if key == '__hard__' else key
                vals.append(fold[k]['RMSE'])
            off = (j - (len(series) - 1) / 2) * w
            ax.bar(x + off, vals, w * 0.88, label=label, color=col,
                   edgecolor='white', linewidth=0.6, hatch=hatch, zorder=2)
        ax.set_xticks(x)
        ax.set_xticklabels([SHORT[s] for s in STORMS])
        ax.yaxis.grid(True)
        ax.set_axisbelow(True)
        ax.set_ylim(0, 2.95)
        panel(ax, f'({"AB"[lead - 1]}) {lead * STEP_H:g} h lead', y=1.12)
    axs[0].set_ylabel('Held-out RMSE (mm / 3 h)')
    axs[0].set_xlabel('Held-out storm')
    axs[1].set_xlabel('Held-out storm')
    h, l = axs[0].get_legend_handles_labels()
    fig.legend(h, l, loc='upper center', ncol=5, columnspacing=1.1, handlelength=1.3,
               borderpad=0.4, bbox_to_anchor=(0.5, 1.13))
    fig.subplots_adjust(wspace=0.08)
    save(fig, 'figG1_rmse_by_storm.png')


# ============================================================ G2  the criterion
def fig_g2():
    rows = []
    for s in STORMS:
        for m, lab, col in (('transformer', 'Transformer', C_TRANS), ('unet', 'U-Net', C_UNET)):
            rows.append((s, m, lab, col))

    fig, axs = plt.subplots(1, 2, figsize=(FULL, 3.3), sharey=True)
    ypos = np.arange(len(rows))[::-1]

    for ax, (field, title, xlabel) in zip(axs, [
            ('dRMSE_vs_hard_CI', '(A) RMSE reduction', 'Δ RMSE vs blurred persistence (mm / 3 h)'),
            ('dFSShi_vs_hard_CI', '(B) FSS improvement', 'Δ FSS at 5 mm / 3 h')]):
        for y, (s, m, lab, col) in zip(ypos, rows):
            ci = RES[f'1|{s}'][m].get(field)
            if not ci:
                continue
            lo, hi = ci
            ax.plot([lo, hi], [y, y], color=col, lw=2.0, solid_capstyle='round', zorder=3)
            ax.plot([(lo + hi) / 2], [y], 'o', color=col, ms=5.5,
                    markeredgecolor='white', markeredgewidth=0.8, zorder=4)
        ax.axvline(0, color=INK, lw=1.0, ls='--', zorder=2)
        ax.xaxis.grid(True)
        ax.set_axisbelow(True)
        ax.set_xlabel(xlabel)
        panel(ax, title)
        ax.set_xlim(left=min(0, ax.get_xlim()[0]) - 0.01)

    axs[0].set_yticks(ypos)
    axs[0].set_yticklabels([f'{s.replace("-", " ")} · {lab}' for s, m, lab, col in rows],
                           fontsize=8)
    axs[0].set_ylim(-0.8, len(rows) - 0.2)
    fig.text(0.5, -0.04, 'Positive means the learned model is better. Bars are 95% paired-'
                         'bootstrap intervals; 3 h lead.',
             ha='center', fontsize=8, color=MUTED)
    fig.subplots_adjust(wspace=0.08)
    save(fig, 'figG2_criterion_intervals.png')


# ============================================================ G3  spatial case
def fig_g3():
    import sys
    sys.path.insert(0, HERE)
    import era5_patches as P

    held = 'Kyarr-2019'
    lead = 1
    fold = next(f for f in P.folds(lead=lead, crop=(48, 72), repeats=1)
                if f['held_out'] == held)
    test, val = fold['test'], fold['val']

    def raw(ds):
        T, ld = ds.seq_len, ds.lead
        anc, tru = [], []
        for storm, i in ds.items:
            y = ds.arrays[storm].y
            anc.append(np.asarray(y[i + T - 2], dtype=np.float32))
            tru.append(np.asarray(y[P.target_index(i, T, ld)], dtype=np.float32))
        return np.array(anc), np.array(tru)

    anc, truth = raw(test)
    va_anc, va_tru = raw(val)

    # blur width and gain fitted on validation only, exactly as in the notebook
    gains = np.arange(0.5, 2.01, 0.05)

    def cal_gain(pred, tr):
        best, err = 1.0, np.inf
        for g in gains:
            e = sum(abs(((pred * g) >= t).sum() / max((tr >= t).sum(), 1) - 1.0)
                    for t in (1.0, 5.0, 10.0))
            if e < err:
                err, best = e, float(g)
        return best

    best, err = (0.0, 1.0), np.inf
    for sig in [0.0, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 5.0, 6.0, 8.0, 10.0, 12.0]:
        b = va_anc if sig == 0 else np.stack([gaussian_filter(x, sig) for x in va_anc])
        g = cal_gain(b, va_tru)
        v = float(np.sqrt(np.mean((b * g - va_tru) ** 2)))
        if v < err:
            err, best = v, (sig, g)
    sig, g = best
    blur = (anc if sig == 0 else np.stack([gaussian_filter(x, sig) for x in anc])) * g

    pred = np.mean([np.load(os.path.join(CKPT, f'pred_lead{lead}_{held}_transformer_s{s}.npz'))['pred']
                    for s in (0, 1)], axis=0)
    assert pred.shape == truth.shape, (pred.shape, truth.shape)

    meta = P.load_meta()
    times = meta['storms'][held]['times']

    # Selection rule, stated so it cannot be mistaken for cherry-picking: of the windows inside
    # Kyarr's documented super-cyclonic phase (IMD: super cyclonic storm from 0000 UTC 27 Oct,
    # intensity maintained 51 h) and inside the Arabian Sea box where Kyarr sat, take the wettest.
    # The phase bound matters for a second reason: Maha co-existed over the same basin from
    # 30 Oct, so an unbounded search returns Maha's rain, not Kyarr's. A search over the whole
    # 40-90E domain returns monsoon rain over India instead.
    ONSET, OFFSET = '2019-10-27T00:00:00', '2019-10-29T03:00:00'
    jy = np.where((LAT >= 10) & (LAT <= 22))[0]
    jx = np.where((LON >= 55) & (LON <= 72))[0]
    box = truth[:, jy[0]:jy[-1] + 1, jx[0]:jx[-1] + 1].reshape(len(truth), -1).mean(1)

    t_idx_of = [P.target_index(i, test.seq_len, lead) for _, i in test.items]
    eligible = np.array([t < len(times) and ONSET <= times[t] <= OFFSET for t in t_idx_of])
    assert eligible.any(), 'no window inside the super-cyclonic phase'
    k = int(np.argmax(np.where(eligible, box, -np.inf)))

    t_idx = t_idx_of[k]
    stamp = times[t_idx].replace('T', ' ')[:16]

    lv = [0.5, 1, 2, 5, 10, 15, 20, 30, 40, 60, 80, 120]
    cm = ListedColormap(GRADS[:len(lv) - 1])
    cm.set_under('white')
    cm.set_over(GRADS[-1])
    norm = BoundaryNorm(lv, cm.N)

    fields = [('a) ERA5 observed', truth[k]),
              ('b) Persistence', anc[k]),
              ('c) Blurred persistence', blur[k]),
              ('d) Transformer', pred[k])]

    fig, axs = plt.subplots(1, 4, figsize=(FULL, 2.5), sharey=True)
    for ax, (title, fld) in zip(axs, fields):
        im = ax.pcolormesh(LON, LAT, fld, cmap=cm, norm=norm, shading='nearest',
                           rasterized=True)
        draw_coast(ax, lw=0.5)
        ax.set_xlim(50, 78)
        ax.set_ylim(5, 26)
        ax.set_aspect('equal')
        ax.set_xticks([55, 65, 75])
        ax.set_yticks([10, 18, 25])
        panel(ax, title, y=1.03)
    axs[0].set_ylabel('Latitude (°N)')
    for ax in axs:
        ax.set_xlabel('Longitude (°E)')
    cb = fig.colorbar(im, ax=axs, extend='both', ticks=[0.5, 2, 10, 20, 40, 80],
                      fraction=0.013, pad=0.015, aspect=22, extendfrac=0.06)
    cb.set_label('Rainfall (mm / 3 h)', fontweight='bold')
    cb.outline.set_edgecolor(INK)
    cb.outline.set_linewidth(0.8)
    fig.text(0.5, 0.0, f'Held-out storm {held.replace("-", " ")}, 3 h accumulation ending '
                       f'{stamp} UTC. Blurred persistence uses σ={sig:g}, gain={g:.2f}, '
                       f'fitted on validation only.\nThe model was never trained on this storm.',
             ha='center', va='top', fontsize=8, color=MUTED)
    save(fig, 'figG3_kyarr_case.png')


# ============================================================ shared field loader
def fold_fields(P, held, lead=1):
    """truth, persistence anchor, blurred+rescaled persistence, transformer ensemble, times."""
    fold = next(f for f in P.folds(lead=lead, crop=(48, 72), repeats=1)
                if f['held_out'] == held)
    test, val = fold['test'], fold['val']

    def raw(ds):
        T, ld = ds.seq_len, ds.lead
        anc, tru, tix = [], [], []
        for storm, i in ds.items:
            y = ds.arrays[storm].y
            anc.append(np.asarray(y[i + T - 2], dtype=np.float32))
            tru.append(np.asarray(y[P.target_index(i, T, ld)], dtype=np.float32))
            tix.append(P.target_index(i, T, ld))
        return np.array(anc), np.array(tru), tix

    anc, truth, tix = raw(test)
    va_anc, va_tru, _ = raw(val)

    gains = np.arange(0.5, 2.01, 0.05)

    def cal_gain(pred, tr):
        best, err = 1.0, np.inf
        for g in gains:
            e = sum(abs(((pred * g) >= t).sum() / max((tr >= t).sum(), 1) - 1.0)
                    for t in (1.0, 5.0, 10.0))
            if e < err:
                err, best = e, float(g)
        return best

    best, err = (0.0, 1.0), np.inf
    for sig in [0.0, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 5.0, 6.0, 8.0, 10.0, 12.0]:
        b = va_anc if sig == 0 else np.stack([gaussian_filter(x, sig) for x in va_anc])
        g = cal_gain(b, va_tru)
        v = float(np.sqrt(np.mean((b * g - va_tru) ** 2)))
        if v < err:
            err, best = v, (sig, g)
    sig, g = best
    blur = (anc if sig == 0 else np.stack([gaussian_filter(x, sig) for x in anc])) * g

    pred = np.mean([np.load(os.path.join(
        CKPT, f'pred_lead{lead}_{held}_transformer_s{s}.npz'))['pred'] for s in (0, 1)], axis=0)
    return truth, anc, blur, pred, tix, (sig, g)


RAIN_LV = [0.5, 1, 2, 5, 10, 15, 20, 30, 40, 60, 80, 120]
RAIN_CM = ListedColormap(GRADS[:len(RAIN_LV) - 1])
RAIN_CM.set_under('white')
RAIN_CM.set_over(GRADS[-1])
RAIN_NORM = BoundaryNorm(RAIN_LV, RAIN_CM.N)


def _map(ax, fld):
    im = ax.pcolormesh(LON, LAT, fld, cmap=RAIN_CM, norm=RAIN_NORM, shading='nearest',
                       rasterized=True)
    draw_coast(ax, lw=0.4)
    ax.set_xlim(50, 78)
    ax.set_ylim(5, 26)
    ax.set_aspect('equal')
    ax.set_xticks([55, 65, 75])
    ax.set_yticks([10, 18, 25])
    return im


def _rmse(a, b):
    return float(np.sqrt(np.mean((a - b) ** 2)))


# ============================================================ G4  one case per storm
def fig_g4():
    import sys
    sys.path.insert(0, HERE)
    import era5_patches as P
    meta = P.load_meta()

    # Uniform selection rule for all four storms: of the windows in the middle 60% of each
    # storm's record - dropping the first and last fifth, which are pre-genesis and post-
    # dissipation - take the wettest inside the Arabian Sea box. Applied identically to every
    # storm, with no per-storm tuning. For Kyarr it also excludes Maha, which co-existed over
    # the same basin from 30 October.
    jy = np.where((LAT >= 8) & (LAT <= 24))[0]
    jx = np.where((LON >= 52) & (LON <= 74))[0]

    fig, axs = plt.subplots(4, 4, figsize=(FULL, 1.02 * 4 + 0.9))
    cols = ['ERA5 observed', 'Persistence', 'Blurred persistence', 'Transformer']

    for r, held in enumerate(STORMS):
        truth, anc, blur, pred, tix, (sig, g) = fold_fields(P, held, lead=1)
        times = meta['storms'][held]['times']
        box = truth[:, jy[0]:jy[-1] + 1, jx[0]:jx[-1] + 1].reshape(len(truth), -1).mean(1)
        n = len(truth)
        mask = np.zeros(n, bool)
        mask[int(0.2 * n):int(0.8 * n)] = True
        k = int(np.argmax(np.where(mask, box, -np.inf)))
        stamp = times[tix[k]].replace('T', ' ')[:16]

        for c, fld in enumerate([truth[k], anc[k], blur[k], pred[k]]):
            ax = axs[r, c]
            im = _map(ax, fld)
            if r == 0:
                panel(ax, f'({"ABCD"[c]}) {cols[c]}', y=1.05)
            if c == 0:
                ax.set_ylabel(f'{held.replace("-", " ")}\n{stamp[5:]} UTC', fontsize=8.5,
                              fontweight='bold')
            else:
                ax.text(0.97, 0.05, f'RMSE {_rmse(fld, truth[k]):.2f}', transform=ax.transAxes,
                        ha='right', va='bottom', fontsize=7.5, color=INK,
                        bbox=dict(fc='white', ec='none', alpha=0.82, pad=1.4))
            if r < 3:
                ax.set_xticklabels([])
            if c > 0:
                ax.set_yticklabels([])
        print(f'    G4 {held}: {stamp} (sigma={sig:g}, gain={g:.2f})')

    cb = fig.colorbar(im, ax=axs, extend='both', ticks=[0.5, 2, 10, 20, 40, 80],
                      fraction=0.016, pad=0.012, aspect=34, extendfrac=0.05)
    cb.set_label('Rainfall (mm / 3 h)', fontweight='bold')
    cb.outline.set_edgecolor(INK)
    cb.outline.set_linewidth(0.8)
    fig.text(0.5, 0.055, 'One case per held-out storm, 3 h lead. Each row is a storm the model '
                         'never saw in training. The window is the wettest in the middle 60% of '
                         'that storm\'s record,\nchosen by the same rule for every storm. RMSE is '
                         'for the panel shown, against (A).',
             ha='center', va='top', fontsize=8, color=MUTED)
    save(fig, 'figG4_all_storms_cases.png')


# ============================================================ G5  time sequence
def fig_g5():
    import sys
    sys.path.insert(0, HERE)
    import era5_patches as P
    meta = P.load_meta()

    held = 'Kyarr-2019'
    truth, anc, blur, pred, tix, (sig, g) = fold_fields(P, held, lead=1)
    times = meta['storms'][held]['times']

    # No selection at all beyond a start time: consecutive windows at 6 h spacing from the
    # beginning of Kyarr's super-cyclonic phase (IMD: 0000 UTC 27 October 2019).
    START = '2019-10-27T00:00:00'
    order = [j for j in np.argsort(tix) if times[tix[j]] >= START]
    rows = order[::2][:8]
    assert len(rows) == 8, f'only {len(rows)} windows available'

    fig, axs = plt.subplots(len(rows), 4, figsize=(FULL, 1.02 * len(rows) + 0.9))
    cols = ['ERA5 observed', 'Persistence', 'Blurred persistence', 'Transformer']

    for r, k in enumerate(rows):
        stamp = times[tix[k]].replace('T', ' ')[:16]
        for c, fld in enumerate([truth[k], anc[k], blur[k], pred[k]]):
            ax = axs[r, c]
            im = _map(ax, fld)
            if r == 0:
                panel(ax, f'({"ABCD"[c]}) {cols[c]}', y=1.06)
            if c == 0:
                ax.set_ylabel(f'{stamp[5:]}', fontsize=8, fontweight='bold')
            else:
                ax.text(0.97, 0.05, f'RMSE {_rmse(fld, truth[k]):.2f}', transform=ax.transAxes,
                        ha='right', va='bottom', fontsize=7, color=INK,
                        bbox=dict(fc='white', ec='none', alpha=0.82, pad=1.2))
            if r < len(rows) - 1:
                ax.set_xticklabels([])
            if c > 0:
                ax.set_yticklabels([])

    cb = fig.colorbar(im, ax=axs, extend='both', ticks=[0.5, 2, 10, 20, 40, 80],
                      fraction=0.016, pad=0.012, aspect=40, extendfrac=0.05)
    cb.set_label('Rainfall (mm / 3 h)', fontweight='bold')
    cb.outline.set_edgecolor(INK)
    cb.outline.set_linewidth(0.8)
    fig.text(0.5, 0.055, 'Held-out Kyarr 2019 through its super-cyclonic phase, 3 h lead, '
                         'consecutive windows at 6 h spacing from 0000 UTC 27 October.\nNo window '
                         'was selected on how it looks.\nRMSE is for that panel against (a), in '
                         'mm / 3 h; lower is better.',
             ha='center', va='top', fontsize=8, color=MUTED)
    save(fig, 'figG5_kyarr_sequence.png')


if __name__ == '__main__':
    print('building generalisation figures')
    fig_g1()
    fig_g2()
    fig_g3()
    fig_g4()
    fig_g5()
    print('done ->', OUT)
