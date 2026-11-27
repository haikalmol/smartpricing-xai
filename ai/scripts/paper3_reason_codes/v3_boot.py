import sys, json, time, numpy as np, pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
exec(open('./v3_core.py').read()); exec(open('./v3_maps.py').read())
tag = sys.argv[1]; B = int(sys.argv[2]); name = tag.replace('_scope', ''); SC = tag.endswith('_scope')
X, y = load(name)
if name == 'taiwan': X = X.drop(columns=['EDUCATION'])
Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.3, random_state=RNG, stratify=y)
sc = build(Xtr, ytr, name); Ptr, tab = points(sc, Xtr); Pte, _ = points(sc, Xte)
ref, cut, nb, appr = references(Ptr, tab, Ptr.sum(1)); dec = (Pte.sum(1) <= cut).to_numpy()
if SC: dec = dec & (Xte['PAY_0'] <= 0).to_numpy()
idx = Xte.index[dec]
cols = list(Ptr.columns)
def first(refd, P, cols_, level):
    S = eligible(refd - P, name)
    if level == 'stmt': S = to_statements(S, MAP[name])
    L, _ = reason_lists(S, 4); names = list(S.columns)
    return [names[l[0]] if l else None for l in L]
orig = {(r, lv): first(ref[r], Pte.loc[idx], cols, lv) for r in ['max', 'all', 'cut', 'clip'] for lv in ['char', 'stmt']}
headtop = lambda rf: list((rf['max'] - rf['all']).sort_values(ascending=False).index[:2])
# fixed-binning variant: unrounded points = -beta * woe * pdo/ln2 for the original bins and factor set
bp = sc.binning_process_; Wtr = bp.transform(Xtr[cols], metric='woe'); Wte = bp.transform(Xte.loc[idx, cols], metric='woe')
fac = 20 / np.log(2)
def fixed_points(beta, W): return pd.DataFrame(-W.to_numpy() * beta * fac, columns=cols, index=W.index)
lr0 = LogisticRegression(max_iter=3000).fit(Wtr, ytr)
P0tr, P0te = fixed_points(lr0.coef_[0], Wtr), fixed_points(lr0.coef_[0], Wte)
# per-bin max for fixed variant: max over attainable woe values per factor
woe_vals = {c: np.unique(Wtr[c]) for c in cols}
def fixed_refs(beta, Ptr_):
    mx = pd.Series({c: max(-w * b * fac for w in woe_vals[c]) for c, b in zip(cols, beta)})
    s = Ptr_.sum(1); c_ = np.quantile(s, 0.30); band = (s > c_) & (s <= np.quantile(s, 0.35))
    r = {'max': mx, 'all': Ptr_.mean(), 'cut': Ptr_[band].mean()}; r['clip'] = np.minimum(r['cut'], r['all']); return r
fr0 = fixed_refs(lr0.coef_[0], P0tr)
orig_fixed = {(r, lv): first(fr0[r], P0te, cols, lv) for r in ['max', 'all', 'cut', 'clip'] for lv in ['char', 'stmt']}
rng = np.random.default_rng(RNG)
res = {'full': {f'{r}_{lv}': [] for r in ['max', 'all', 'cut', 'clip'] for lv in ['char', 'stmt']},
       'fixed': {f'{r}_{lv}': [] for r in ['max', 'all', 'cut', 'clip'] for lv in ['char', 'stmt']},
       'still_declined': [], 'headroom_top2_same': [], 'factor_set_same': []}
t0 = time.time()
for b in range(B):
    ii = rng.integers(0, len(Xtr), len(Xtr)); Xb, yb = Xtr.iloc[ii].reset_index(drop=True), ytr[ii]
    try:
        scb = build(Xb, yb, name); Pbtr, tabb = points(scb, Xb); Pbte, _ = points(scb, Xte.loc[idx])
        rb, cutb, _, _ = references(Pbtr, tabb, Pbtr.sum(1))
        res['still_declined'].append(float(np.mean(Pbte.sum(1) <= cutb)))
        res['factor_set_same'].append(set(Pbtr.columns) == set(cols))
        res['headroom_top2_same'].append(headtop(rb) == headtop(ref))
        for r in ['max', 'all', 'cut', 'clip']:
            for lv in ['char', 'stmt']:
                f = first(rb[r], Pbte, list(Pbte.columns), lv)
                res['full'][f'{r}_{lv}'].append(float(np.mean([a == c for a, c in zip(f, orig[(r, lv)])])))
    except Exception as e:
        print('fail', b, e, flush=True)
    Wb = Wtr.iloc[ii]; lrb = LogisticRegression(max_iter=3000).fit(Wb, yb)
    Pb = fixed_points(lrb.coef_[0], Wb); frb = fixed_refs(lrb.coef_[0], Pb); Pbte_f = fixed_points(lrb.coef_[0], Wte)
    for r in ['max', 'all', 'cut', 'clip']:
        for lv in ['char', 'stmt']:
            f = first(frb[r], Pbte_f, cols, lv)
            res['fixed'][f'{r}_{lv}'].append(float(np.mean([a == c for a, c in zip(f, orig_fixed[(r, lv)])])))
    if b % 10 == 0: print(b, round(time.time() - t0), flush=True)
summ = {'n_declined_holdout': int(dec.sum()), 'holdout_decline_rate': round(float(dec.mean()), 3), 'B': B,
        'still_declined_mean': round(float(np.mean(res['still_declined'])), 3),
        'factor_set_same_pct': round(100 * float(np.mean(res['factor_set_same'])), 1),
        'headroom_top2_same_pct': round(100 * float(np.mean(res['headroom_top2_same'])), 1)}
for v in ['full', 'fixed']:
    for k_, arr in res[v].items():
        a = np.array(arr); summ[f'{v}_{k_}'] = [round(100 * a.mean(), 1), round(100 * np.quantile(a, .05), 1), round(100 * np.quantile(a, .5), 1), round(100 * np.quantile(a, .95), 1)]
json.dump({'summary': summ, 'raw': res}, open(f'./v3_boot_{tag}.json', 'w'))
print(json.dumps(summ, indent=0))
