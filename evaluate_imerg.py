"""Verify the generalised model on Kyarr against GPM IMERG, on IMERG's own 0.1 deg grid.

Design, and the reason the result means something:
  * the network is trained on Gonu, Mekunu and Luban only - it never sees Kyarr;
  * it is trained against ERA5 rainfall - it never sees IMERG, in training or in calibration;
  * it is then scored on Kyarr against IMERG.
No IMERG value is used to fit anything, so nothing here is tuned to the field being verified.

Outputs metrics_imerg.json and the figures the guide asked for (IMERG as the reference column,
zoomed to the IMERG box).
Run:  python evaluate_imerg.py
"""
import os, sys, json
import numpy as np
from scipy.ndimage import gaussian_filter, uniform_filter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
CKPT = os.path.join(HERE, 'kaggle_out', 'ckpt')
OUT_JSON = os.path.join(HERE, 'metrics_imerg.json')

HELD = 'Kyarr-2019'
LEADS = [1, 2]
THR_LOW, THR_HI = 1.0, 5.0
SEEDS = (0, 1)


# ------------------------------------------------------------------ metrics
def rmse(a, b):
    return float(np.sqrt(np.mean((a - b) ** 2)))


def bias(a, b):
    return float(np.mean(a - b))


def corr(a, b):
    x, y = a.ravel(), b.ravel()
    if x.std() == 0 or y.std() == 0:
        return float('nan')
    return float(np.corrcoef(x, y)[0, 1])


def csi(a, b, thr):
    pa, pb = a >= thr, b >= thr
    hits = np.logical_and(pa, pb).sum()
    denom = np.logical_or(pa, pb).sum()
    return float(hits / denom) if denom else float('nan')


def fbias(a, b, thr):
    obs = (b >= thr).sum()
    return float((a >= thr).sum() / obs) if obs else float('nan')


def fss(a, b, thr, win):
    """Fractions skill score over a square neighbourhood of `win` cells."""
    pa = uniform_filter((a >= thr).astype('float32'), size=win, mode='constant')
    pb = uniform_filter((b >= thr).astype('float32'), size=win, mode='constant')
    num = np.mean((pa - pb) ** 2)
    den = np.mean(pa ** 2) + np.mean(pb ** 2)
    return float(1 - num / den) if den > 0 else float('nan')


def score(pred, obs):
    return {
        'RMSE': rmse(pred, obs),
        'Bias': bias(pred, obs),
        'Corr': corr(pred, obs),
        'CSIlow': csi(pred, obs, THR_LOW),
        'CSIhi': csi(pred, obs, THR_HI),
        'FBiaslow': fbias(pred, obs, THR_LOW),
        'FSS5': fss(pred, obs, THR_LOW, 5),
        'FSShi5': fss(pred, obs, THR_HI, 5),
    }


def boot_ci(model, base, obs, n=2000, seed=0):
    """95% CI on RMSE(base) - RMSE(model), resampling whole windows.

    RMSE over a set of windows depends only on each window's summed squared error and its cell
    count, so those are precomputed once and the resample is a sum over windows. This is exactly
    the same statistic as recomputing the full fields, at a fraction of the cost.
    """
    rng = np.random.default_rng(seed)
    k = len(obs)
    cells = obs[0].size
    se_m = np.array([np.sum((model[i] - obs[i]) ** 2) for i in range(k)], dtype='float64')
    se_b = np.array([np.sum((base[i] - obs[i]) ** 2) for i in range(k)], dtype='float64')
    j = rng.integers(0, k, (n, k))
    d = (np.sqrt(se_b[j].sum(1) / (k * cells)) - np.sqrt(se_m[j].sum(1) / (k * cells)))
    return [float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))]


def _fss_parts(pred, obs, thr, win):
    """Per-window (numerator, denominator) pieces of the FSS, so resampling is a sum."""
    num, den = [], []
    for i in range(len(obs)):
        pa = uniform_filter((pred[i] >= thr).astype('float32'), size=win, mode='constant')
        pb = uniform_filter((obs[i] >= thr).astype('float32'), size=win, mode='constant')
        num.append(float(np.sum((pa - pb) ** 2)))
        den.append(float(np.sum(pa ** 2) + np.sum(pb ** 2)))
    return np.array(num), np.array(den)


def boot_ci_fss(model, base, obs, thr=THR_HI, win=5, n=2000, seed=0):
    rng = np.random.default_rng(seed)
    k = len(obs)
    nm, dm = _fss_parts(model, obs, thr, win)
    nb, db = _fss_parts(base, obs, thr, win)
    j = rng.integers(0, k, (n, k))
    fm = 1.0 - nm[j].sum(1) / np.maximum(dm[j].sum(1), 1e-12)
    fb = 1.0 - nb[j].sum(1) / np.maximum(db[j].sum(1), 1e-12)
    d = fm - fb
    return [float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))]


# ------------------------------------------------------------------ fields
def build(lead):
    import era5_patches as P
    import imerg_loader as IM

    fold = next(f for f in P.folds(lead=lead, crop=(48, 72), repeats=1)
                if f['held_out'] == HELD)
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

    anc, era_truth, tix = raw(test)
    va_anc, va_tru, _ = raw(val)

    # blur width and gain fitted on VALIDATION (training storms, ERA5) only - never on IMERG
    gains = np.arange(0.5, 2.01, 0.05)

    def cal_gain(p, t):
        best, err = 1.0, np.inf
        for g in gains:
            e = sum(abs(((p * g) >= th).sum() / max((t >= th).sum(), 1) - 1.0)
                    for th in (THR_LOW, THR_HI, 2 * THR_HI))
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

    preds = {}
    for kind in ('transformer', 'unet'):
        preds[kind] = np.mean([np.load(os.path.join(
            CKPT, f'pred_lead{lead}_{HELD}_{kind}_s{s}.npz'))['pred'] for s in SEEDS], axis=0)

    meta = P.load_meta()
    times = meta['storms'][HELD]['times']
    lat_i, lon_i = IM.load_grid()
    acc, ok_all = IM.accumulate_cached(times, HELD)

    keep = [n for n, t in enumerate(tix) if t < len(ok_all) and ok_all[t]]
    keep = np.array(keep, int)
    if keep.size == 0:
        raise RuntimeError('no test window has full IMERG coverage')

    obs = acc[[tix[n] for n in keep]]

    # IMERG persistence: the observed field one lead earlier. This baseline is drawn from the
    # same product as the verifying truth, so it has an advantage the model does not - the model
    # never sees IMERG at all. It is reported because it is the reference an operational user
    # with recent satellite data would actually have.
    im_prev_idx = [tix[n] - lead for n in keep]
    im_prev_ok = all(0 <= j < len(ok_all) and ok_all[j] for j in im_prev_idx)
    fields = {
        'persistence': IM.stack_to_imerg_grid(anc[keep], lat_i, lon_i),
        'blurred persistence': IM.stack_to_imerg_grid(blur[keep], lat_i, lon_i),
        'transformer': IM.stack_to_imerg_grid(preds['transformer'][keep], lat_i, lon_i),
        'unet': IM.stack_to_imerg_grid(preds['unet'][keep], lat_i, lon_i),
        'ERA5 rainfall': IM.stack_to_imerg_grid(era_truth[keep], lat_i, lon_i),
    }
    if im_prev_ok:
        fields['IMERG persistence'] = acc[im_prev_idx]
    zero = np.zeros_like(obs)
    stamps = [times[tix[n]] for n in keep]
    return dict(obs=obs, zero=zero, fields=fields, lat=lat_i, lon=lon_i,
                stamps=stamps, sigma=sig, gain=g, n=len(keep), total=len(tix))


def main():
    results = {}
    store = {}
    for lead in LEADS:
        d = build(lead)
        store[lead] = d
        obs = d['obs']
        row = {'zero': score(d['zero'], obs)}
        for name, f in d['fields'].items():
            row[name] = score(f, obs)
        base = d['fields']['blurred persistence']
        for kind in ('transformer', 'unet'):
            row[kind]['dRMSE_vs_hard_CI'] = boot_ci(d['fields'][kind], base, obs)
            row[kind]['dFSShi_vs_hard_CI'] = boot_ci_fss(d['fields'][kind], base, obs)
        row['_meta'] = {'windows_scored': d['n'], 'windows_total': d['total'],
                        'blur_sigma': d['sigma'], 'blur_gain': d['gain'],
                        'first': d['stamps'][0], 'last': d['stamps'][-1]}
        results[str(lead)] = row
        print(f'lead {lead}: {d["n"]} of {d["total"]} windows have full IMERG coverage')
        for name in ['zero', 'persistence', 'blurred persistence', 'IMERG persistence',
                     'ERA5 rainfall', 'transformer', 'unet']:
            if name not in row: continue
            r = row[name]
            print(f'   {name:<22} RMSE {r["RMSE"]:6.3f}  Corr {r["Corr"]:6.3f}  '
                  f'CSI5 {r["CSIhi"]:5.3f}  FSS5 {r["FSShi5"]:5.3f}  Bias {r["Bias"]:+6.3f}')

    with open(OUT_JSON, 'w', encoding='utf-8') as fh:
        json.dump(results, fh, indent=1)
    print('wrote', OUT_JSON)
    np.savez_compressed(os.path.join(HERE, 'imerg_fields_lead1.npz'),
                        obs=store[1]['obs'], lat=store[1]['lat'], lon=store[1]['lon'],
                        stamps=np.array(store[1]['stamps']),
                        **{k.replace(' ', '_'): v for k, v in store[1]['fields'].items()})
    print('wrote imerg_fields_lead1.npz')


if __name__ == '__main__':
    main()
