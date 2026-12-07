"""Figures verifying the generalised model on Kyarr against GPM IMERG.

Column (a) is IMERG, as the guide asked, and everything is on IMERG's 0.1 deg (~11 km) grid,
zoomed to the IMERG box rather than the full ERA5 domain.

Needs imerg_fields_lead1.npz from evaluate_imerg.py.
Run:  python make_imerg_figures.py
"""
import os, json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm, ListedColormap

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'figures_generalisation')
PNG_OUT = os.path.join(HERE, 'word', 'figures_png')
for d in (OUT, PNG_OUT):
    os.makedirs(d, exist_ok=True)

INK, MUTED, GRID = '#000000', '#6e6e6e', '#dcdcdc'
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
COAST = os.path.join(HERE, 'phase2_outputs', 'ne_50m_coastline.geojson')

RAIN_LV = [0.5, 1, 2, 5, 10, 15, 20, 30, 40, 60, 80, 120]
RAIN_CM = ListedColormap(GRADS[:len(RAIN_LV) - 1])
RAIN_CM.set_under('white')
RAIN_CM.set_over(GRADS[-1])
RAIN_NORM = BoundaryNorm(RAIN_LV, RAIN_CM.N)

Z = np.load(os.path.join(HERE, 'imerg_fields_lead1.npz'), allow_pickle=False)
LAT, LON = Z['lat'], Z['lon']
STAMPS = [str(s) for s in Z['stamps']]
EXT = (LON.min(), LON.max(), LAT.min(), LAT.max())


def panel(ax, s, y=1.03):
    ax.text(0.5, y, s, transform=ax.transAxes, fontsize=8.2, fontweight='bold',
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
            if (a[:, 0].max() < EXT[0] or a[:, 0].min() > EXT[1]
                    or a[:, 1].max() < EXT[2] or a[:, 1].min() > EXT[3]):
                continue
            ax.plot(a[:, 0], a[:, 1], color=color, lw=lw, zorder=3, solid_capstyle='round')


def _map(ax, fld):
    im = ax.pcolormesh(LON, LAT, fld, cmap=RAIN_CM, norm=RAIN_NORM, shading='nearest',
                       rasterized=True)
    draw_coast(ax, lw=0.55)
    ax.set_xlim(EXT[0], EXT[1])
    ax.set_ylim(EXT[2], EXT[3])
    ax.set_aspect('equal')
    ax.set_xticks([60, 65, 70])
    ax.set_yticks([13, 17, 21])
    return im


def _rmse(a, b):
    return float(np.sqrt(np.mean((a - b) ** 2)))


COLS = [('IMERG', 'obs'),
        ('ERA5 rain', 'ERA5_rainfall'),
        ('Persistence', 'persistence'),
        ('Blurred persist.', 'blurred_persistence'),
        ('Transformer', 'transformer')]


def wettest(mask=None):
    m = Z['obs'].reshape(len(Z['obs']), -1).mean(1)
    if mask is not None:
        m = np.where(mask, m, -np.inf)
    return int(np.argmax(m))


# ===================================================== I1  single case, IMERG truth
def fig_i1():
    # Same rule as before: wettest window inside Kyarr's documented super-cyclonic phase.
    inside = np.array([('2019-10-27T00:00:00' <= s <= '2019-10-29T03:00:00') for s in STAMPS])
    k = wettest(inside)
    obs = Z['obs'][k]

    fig, axs = plt.subplots(1, 5, figsize=(FULL, 1.75))
    for c, (ax, (title, key)) in enumerate(zip(axs, COLS)):
        fld = Z[key][k] if key != 'obs' else obs
        im = _map(ax, fld)
        panel(ax, f'({"ABCDE"[c]}) {title}')
        if key != 'obs':
            ax.text(0.96, 0.05, f'RMSE {_rmse(fld, obs):.2f}', transform=ax.transAxes,
                    ha='right', va='bottom', fontsize=7, color=INK,
                    bbox=dict(fc='white', ec='none', alpha=0.85, pad=1.3))
        ax.set_xlabel('Longitude (°E)')
    axs[0].set_ylabel('Latitude (°N)')
    for ax in axs[1:]:
        ax.set_yticklabels([])
    cb = fig.colorbar(im, ax=axs, extend='both', ticks=[0.5, 2, 10, 20, 40, 80],
                      fraction=0.012, pad=0.012, aspect=18, extendfrac=0.06)
    cb.set_label('Rainfall (mm / 3 h)', fontweight='bold')
    cb.outline.set_edgecolor(INK)
    cb.outline.set_linewidth(0.8)
    fig.text(0.5, 0.02, f'Kyarr 2019, 3 h accumulation ending {STAMPS[k].replace("T", " ")[:16]} '
                         f'UTC, on the IMERG 0.1° grid. The model was trained on Gonu, Mekunu and '
                         f'Luban only,\nagainst ERA5 rainfall; it has seen neither Kyarr nor '
                         f'IMERG. RMSE is against (A), in mm / 3 h.',
             ha='center', va='top', fontsize=7.6, color=MUTED)
    save(fig, 'figI1_kyarr_imerg_case.png')
    return k


# ===================================================== I2  sequence, IMERG truth
def fig_i2(nrow=6):
    order = [j for j, s in enumerate(STAMPS) if s >= '2019-10-27T00:00:00']
    rows = order[::2][:nrow]
    fig, axs = plt.subplots(len(rows), 5, figsize=(FULL, 0.92 * len(rows) + 0.95))
    for r, k in enumerate(rows):
        obs = Z['obs'][k]
        for c, (title, key) in enumerate(COLS):
            ax = axs[r, c]
            fld = Z[key][k] if key != 'obs' else obs
            im = _map(ax, fld)
            if r == 0:
                panel(ax, f'({"ABCDE"[c]}) {title}', y=1.06)
            if c == 0:
                ax.set_ylabel(STAMPS[k].replace('T', ' ')[5:16], fontsize=7.5, fontweight='bold')
            else:
                ax.set_yticklabels([])
                ax.text(0.96, 0.05, f'{_rmse(fld, obs):.2f}', transform=ax.transAxes,
                        ha='right', va='bottom', fontsize=6.5, color=INK,
                        bbox=dict(fc='white', ec='none', alpha=0.85, pad=1.1))
            if r < len(rows) - 1:
                ax.set_xticklabels([])
    cb = fig.colorbar(im, ax=axs, extend='both', ticks=[0.5, 2, 10, 20, 40, 80],
                      fraction=0.012, pad=0.012, aspect=34, extendfrac=0.05)
    cb.set_label('Rainfall (mm / 3 h)', fontweight='bold')
    cb.outline.set_edgecolor(INK)
    cb.outline.set_linewidth(0.8)
    fig.text(0.5, 0.045, 'Kyarr 2019 through its super-cyclonic phase, consecutive windows at 6 h '
                         'spacing, verified against IMERG on the 0.1° grid.\nNumbers are RMSE '
                         'against (A), in mm / 3 h; lower is better.',
             ha='center', va='top', fontsize=7.6, color=MUTED)
    save(fig, 'figI2_kyarr_imerg_sequence.png')


if __name__ == '__main__':
    print('building IMERG-verified figures')
    fig_i1()
    fig_i2()
    print('done ->', OUT)
