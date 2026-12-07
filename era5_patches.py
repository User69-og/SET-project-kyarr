"""Sequence + patch sampling over the cached ERA5 storms, for the generalised model.

Shapes handed to the model (matching SET_phase3_hourly.ipynb exactly)
---------------------------------------------------------------------
  x      (T, C, L, h, w)   T=SEQ_LEN frames of normalised predictors; L=1 for ERA5
  rain   (T, 1, h, w)      log1p(mm)/scale of the rain BEFORE each input frame
  yl     (h, w)            target in the same log space - what the loss uses
  yraw   (h, w)            target in millimetres - what the metrics use

The model does x.reshape(B, T*C*L, H, W) and adds its intensity head to rain[:, -1, anchor], so
ERA5's flat predictors work with N_CH=76, N_LEV=1 and anchor=0 without touching the architecture.

Time indexing - the part that must not be wrong
-----------------------------------------------
In this cache y[t] is the rain accumulated over the STEP_H hours AFTER state time t. That is one
step out from the notebooks' convention, where y[k] is the rain at step k, so the indices here are
derived from scratch rather than copied.

For an input window starting at i, with T frames and a lead of `lead` steps:

  input frames    i .. i+T-1              states at those times
  rain input      y[i-1] .. y[i+T-2]      each the rain BEFORE its own frame (hence i >= 1)
  anchor          y[i+T-2]                rain before the last input frame: known at forecast time
  target          y[i+T-2+lead]           lead=1 is the window immediately after the last frame

Everything fed in is observed at or before the last input frame; the target starts after it. So
usable starts run from i=1 to i=N-T-lead+1. assert_causal() checks the arithmetic rather than
trusting it.

Every fitted quantity - channel mean/std and the rain log scale - comes from training storms and
training windows only, streamed off the memory-mapped cache so a whole storm is never resident.

Run `py era5_patches.py` for a self-test.
"""
import os, json
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))


def _find_cache():
    """Locate the cache locally or on Kaggle.

    Set ERA5_CACHE to override. Otherwise the local era5_cache/ wins, then any Kaggle input
    directory holding a meta.json - the dataset slug can change without touching this file.
    """
    env = os.environ.get('ERA5_CACHE')
    if env:
        return env
    local = os.path.join(HERE, 'era5_cache')
    if os.path.exists(os.path.join(local, 'meta.json')):
        return local
    import glob as _glob
    for c in sorted(_glob.glob('/kaggle/input/*/meta.json')
                    + _glob.glob('/kaggle/input/*/*/meta.json')):
        return os.path.dirname(c)
    return local


CACHE = _find_cache()

SEQ_LEN = 4          # matches the existing notebooks
CROP = (48, 72)      # training patch size - the same crop the phase-2/3 notebooks used
VAL_FRAC = 0.2       # tail of each training storm held back for model selection


def load_meta():
    with open(os.path.join(CACHE, 'meta.json'), encoding='utf-8') as f:
        return json.load(f)


class StormArrays:
    """Memory-mapped predictors and targets for one storm."""

    def __init__(self, storm):
        self.storm = storm
        self.X = np.load(os.path.join(CACHE, f'{storm}_X.npy'), mmap_mode='r')
        self.y = np.load(os.path.join(CACHE, f'{storm}_y.npy'), mmap_mode='r')
        self.n = self.X.shape[0]


# ---------------------------------------------------------------------------------------------
# Index arithmetic
# ---------------------------------------------------------------------------------------------

def target_index(i, seq_len=SEQ_LEN, lead=1):
    return i + seq_len - 2 + lead


def usable_starts(n, seq_len=SEQ_LEN, lead=1):
    """Window starts for which every input and the target exist. See the module docstring."""
    last = n - seq_len - lead + 1
    return np.arange(1, last + 1) if last >= 1 else np.arange(0)


def assert_causal(seq_len=SEQ_LEN, lead=1, n=40):
    """Prove no input index ever reaches the target window."""
    for i in usable_starts(n, seq_len, lead):
        rain_idx = list(range(i - 1, i + seq_len - 1))      # y indices used as INPUT
        tgt = target_index(i, seq_len, lead)                # y index used as TARGET
        assert max(rain_idx) < tgt, (i, rain_idx, tgt)
        assert tgt >= i + seq_len - 1, (i, tgt)
    return True


def split_starts(starts, seq_len=SEQ_LEN, lead=1, val_frac=VAL_FRAC):
    """Split one storm's windows into train and a time-tail validation block, with an embargo.

    Validation is a block at the END of the storm, and enough windows are dropped between the two
    that no training TARGET overlaps any validation INPUT. Splitting by time inside each training
    storm keeps all three storms in training; holding a whole storm back for validation instead
    would leave only two, which is too thin at this sample size.
    """
    starts = np.asarray(starts)
    if len(starts) == 0:
        return starts, starts
    n_val = max(1, int(round(len(starts) * val_frac)))
    va = starts[-n_val:]
    first_val_input = int(va[0]) - 1                  # rain history reaches one step back
    tr = np.array([i for i in starts[:-n_val]
                   if target_index(i, seq_len, lead) < first_val_input])
    if len(tr):
        assert target_index(tr.max(), seq_len, lead) < first_val_input, 'embargo failed'
    return tr, va


# ---------------------------------------------------------------------------------------------
# Quantities fitted on training data only
# ---------------------------------------------------------------------------------------------

def fit_norm(items):
    """Per-channel mean/std over the given (storm, start) training windows, streamed.

    Only frames that training windows actually read are used, so neither the held-out storm nor
    the validation tail influences the scaling.
    """
    frames = {}
    for storm, i in items:
        frames.setdefault(storm, set()).update(range(i, i + SEQ_LEN))
    tot = sq = None
    cnt = 0
    for storm, idx in frames.items():
        A = StormArrays(storm)
        for k in sorted(idx):
            f = np.asarray(A.X[k], dtype=np.float64)
            flat = f.reshape(f.shape[0], -1)
            if tot is None:
                tot = flat.sum(1); sq = (flat ** 2).sum(1)
            else:
                tot += flat.sum(1); sq += (flat ** 2).sum(1)
            cnt += flat.shape[1]
    mean = tot / cnt
    std = np.sqrt(np.maximum(sq / cnt - mean ** 2, 1e-12))
    return mean.astype('float32'), std.astype('float32')


def fit_rain_scale(items, seq_len=SEQ_LEN, lead=1):
    """Scale for the log rain space: std of log1p(target mm) over training targets only.

    Mirrors `sc` in the notebooks, which is fitted on training targets rather than all frames.
    """
    vals = []
    for storm, i in items:
        A = StormArrays(storm)
        vals.append(np.log1p(np.asarray(A.y[target_index(i, seq_len, lead)], dtype=np.float64)).ravel())
    return float(np.concatenate(vals).std() + 1e-6)


# ---------------------------------------------------------------------------------------------
# Dataset
# ---------------------------------------------------------------------------------------------

class Era5Patches:
    """Duck-typed torch Dataset (``__len__`` / ``__getitem__``) over (storm, start) windows.

    crop set    -> a random patch per item, optionally biased towards raining areas (training)
    crop None   -> the full 121 x 201 field, so metrics cover the whole domain as in the paper
    """

    def __init__(self, items, mean, std, rain_scale, seq_len=SEQ_LEN, lead=1,
                 crop=None, rain_bias=0.0, repeats=1, seed=0):
        self.items = [(s, int(i)) for s, i in items] * repeats
        self.arrays = {s: StormArrays(s) for s in {s for s, _ in items}}
        self.seq_len, self.lead, self.crop = seq_len, lead, crop
        self.rain_bias = rain_bias
        self.scale = rain_scale
        self.rng = np.random.default_rng(seed)
        self._m = mean[:, None, None]
        self._s = std[:, None, None]

    def __len__(self):
        return len(self.items)

    def _pick_crop(self, y_target):
        ch, cw = self.crop
        H, W = y_target.shape
        wet = np.argwhere(y_target > 1.0)
        if len(wet) and self.rng.random() < self.rain_bias:
            # centre the patch on a raining pixel, then clamp so it stays inside the domain
            r, c = wet[self.rng.integers(len(wet))]
            a = int(np.clip(r - ch // 2, 0, H - ch))
            b = int(np.clip(c - cw // 2, 0, W - cw))
        else:
            a = int(self.rng.integers(0, H - ch + 1))
            b = int(self.rng.integers(0, W - cw + 1))
        return a, b

    def __getitem__(self, k):
        storm, i = self.items[k]
        A = self.arrays[storm]
        T, lead = self.seq_len, self.lead

        x = np.array(A.X[i:i + T], dtype=np.float32)                        # (T, C, H, W)
        rain_mm = np.array(A.y[i - 1:i + T - 1], dtype=np.float32)          # (T, H, W)
        # np.array, not asarray: asarray on a memmap slice of matching dtype returns a
        # read-only view, and torch warns that writing to such a tensor is undefined.
        yraw = np.array(A.y[target_index(i, T, lead)], dtype=np.float32)   # (H, W)

        if self.crop:
            a, b = self._pick_crop(yraw)
            ch, cw = self.crop
            x = x[..., a:a + ch, b:b + cw]
            rain_mm = rain_mm[..., a:a + ch, b:b + cw]
            yraw = yraw[a:a + ch, b:b + cw]

        x = (x - self._m) / self._s
        rain = np.log1p(rain_mm) / self.scale
        yl = np.log1p(yraw) / self.scale
        return (np.ascontiguousarray(x[:, :, None]),      # (T, C, 1, h, w): L axis for Conv3d
                np.ascontiguousarray(rain[:, None]),      # (T, 1, h, w):   single rain source
                np.ascontiguousarray(yl),
                np.ascontiguousarray(yraw))


def folds(storms=None, seq_len=SEQ_LEN, lead=1, crop=CROP, rain_bias=0.5,
          repeats=1, val_frac=VAL_FRAC, seed=0):
    """Yield one leave-one-storm-out fold: patch-sampled train, full-field val and test."""
    meta = load_meta()
    all_storms = list(storms or meta['storms'])
    counts = {s: meta['storms'][s]['n'] for s in all_storms}

    for held in all_storms:
        train_storms = [s for s in all_storms if s != held]
        tr_items, va_items = [], []
        for s in train_storms:
            tr, va = split_starts(usable_starts(counts[s], seq_len, lead), seq_len, lead, val_frac)
            tr_items += [(s, int(i)) for i in tr]
            va_items += [(s, int(i)) for i in va]
        te_items = [(held, int(i)) for i in usable_starts(counts[held], seq_len, lead)]

        mean, std = fit_norm(tr_items)
        scale = fit_rain_scale(tr_items, seq_len, lead)

        assert held not in {s for s, _ in tr_items}, 'held-out storm leaked into training'
        assert held not in {s for s, _ in va_items}, 'held-out storm leaked into validation'

        mk = lambda items, **kw: Era5Patches(items, mean, std, scale, seq_len, lead, **kw)
        yield {
            'held_out': held,
            'train_storms': train_storms,
            'mean': mean, 'std': std, 'rain_scale': scale,
            'train': mk(tr_items, crop=crop, rain_bias=rain_bias, repeats=repeats, seed=seed),
            'val': mk(va_items),
            'test': mk(te_items),
        }


if __name__ == '__main__':
    meta = load_meta()
    print('cache:', CACHE)
    print('channels:', len(meta['channels']), '| step_h:', meta['step_h'])
    for lead in (1, 2, 3):
        assert_causal(lead=lead)
    print('causality assertions pass for leads 1-3')

    counts = {s: len(usable_starts(m['n'])) for s, m in meta['storms'].items()}
    print('usable windows:', counts, '=', sum(counts.values()), 'total')

    for f in folds(lead=1, repeats=4):
        tr, va, te = f['train'], f['val'], f['test']
        x, rain, yl, yraw = tr[0]
        print(f"  hold out {f['held_out']:<12} train {len(tr):>5} patches  val {len(va):>3}  "
              f"test {len(te):>3}  scale {f['rain_scale']:.3f}")
        assert x.shape == (SEQ_LEN, 76, 1, *CROP), x.shape
        assert rain.shape == (SEQ_LEN, 1, *CROP), rain.shape
        assert yl.shape == yraw.shape == CROP
    print('\nshapes and leakage assertions pass for all four folds')
    xf = te[0][0]
    print('full-field test item x', xf.shape)
