import sys, json, numpy as np, pandas as pd
from sklearn.model_selection import StratifiedKFold
exec(open('./v3_core.py').read()); exec(open('./v3_maps.py').read())
PAIRS = [('max', 'all'), ('cut', 'all'), ('clip', 'all'), ('max', 'cut'), ('clip', 'cut')]
REFS = ['max', 'all', 'cut', 'clip']

def crossfit(name, max_bins=6, monotonic=True, iv_min=0.02, folds=5):
    X, y = load(name)
    if name == 'taiwan': X = X.drop(columns=['EDUCATION'])
    out = []
    for f, (tr, te) in enumerate(StratifiedKFold(folds, shuffle=True, random_state=RNG).split(X, y)):
        Xtr, Xte = X.iloc[tr], X.iloc[te]
        sc = build(Xtr, y[tr], name, max_bins, monotonic, iv_min)
        Ptr, tab = points(sc, Xtr); Pte, _ = points(sc, Xte)
        tabc = tab[tab['Count'] > 0]
        med = tabc.groupby('Variable')['Points'].median()[Ptr.columns]
        scope = (Xte['PAY_0'] <= 0).to_numpy() if name == 'taiwan' else np.ones(len(te), bool)   # Reg B scope: not currently delinquent
        tb = tabc.copy(); tb['mx'] = tb.groupby('Variable')['Points'].transform('max')
        best_share = tb[tb['Points'] == tb['mx']].groupby('Variable')['Count (%)'].sum()[Ptr.columns]  # share of dev. sample in best-points bin(s)
        n_st = len(set(MAP[name].get(c, c) for c in Ptr.columns if c not in NOREASON.get(name, [])))
        out.append(dict(n_st=n_st, Ptr=Ptr, Pte=Pte, tab=tab, med=med, yte=y[te], s_tr=Ptr.sum(1), s_te=Pte.sum(1), m=Ptr.shape[1],
                        scope=scope, best_share=best_share))
    return out, y

def metrics(name, folds, decline=0.30, band=0.05, k=4, tie='order', level='char', seed=RNG, scope=False):
    rng = np.random.default_rng(seed)
    rec = {('top1',) + p: [] for p in PAIRS}; rec.update({('set',) + p: [] for p in PAIRS}); rec.update({('ov',) + p: [] for p in PAIRS})
    fav = {(r, d): [] for r in REFS for d in ['F1', 'F2', 'F3']}; fav1 = {r: [] for r in REFS}
    nre = {r: [] for r in REFS}; ties = {r: [] for r in REFS}; aucs, kss, badd = [], [], []; bands = []
    sparse = {r: [] for r in REFS}; n_dec_all = 0
    for F in folds:
        ref, cut, nb, appr = references(F['Ptr'], F['tab'], F['s_tr'], decline, band); bands.append(nb)
        dec = (F['s_te'] <= cut).to_numpy(); n_dec_all += int(dec.sum())
        if scope: dec = dec & F['scope']
        D = F['Pte'][dec]
        aucs.append(roc_auc_score(F['yte'], -F['s_te'])); kss.append(ks(F['yte'], F['s_te'])); badd.append(F['yte'][dec].mean())
        L = {}
        for r in REFS:
            S = eligible(ref[r] - D, name)
            if level == 'stmt': S = to_statements(S, MAP[name])
            L[r], t1 = reason_lists(S, k, tie, rng); ties[r] += list(t1)
            nre[r] += [len(l) for l in L[r]]
            if level == 'char':
                phi = (D - ref['all']).to_numpy(); a2 = (D - appr).to_numpy(); a3 = (D - F['med']).to_numpy()
                for i, l in enumerate(L[r]):
                    fav[(r, 'F1')].append(any(phi[i, j] >= 0 for j in l)); fav[(r, 'F2')].append(any(a2[i, j] >= 0 for j in l))
                    fav[(r, 'F3')].append(any(a3[i, j] >= 0 for j in l)); fav1[r].append(bool(l) and phi[i, l[0]] >= 0)
                    if l: sparse[r].append(float(F['best_share'].iloc[l[0]]) < 0.10)
            else:
                phiS = to_statements(D - ref['all'], MAP[name]); cols = list(phiS.columns); ph = phiS.to_numpy()
                for i, l in enumerate(L[r]):
                    fav[(r, 'F1')].append(any(ph[i, j] >= 0 for j in l)); fav1[r].append(bool(l) and ph[i, l[0]] >= 0)
        for a, b in PAIRS:
            for i in range(len(D)):
                A, B = L[a][i], L[b][i]
                rec[('top1', a, b)].append(bool(A) and bool(B) and A[0] == B[0])
                rec[('set', a, b)].append(set(A) == set(B))
                rec[('ov', a, b)].append(len(set(A) & set(B)) / max(len(A), len(B), 1))
    n = len(rec[('top1', 'max', 'all')])
    res = {'n_explained': n, 'AUC': round(float(np.mean(aucs)), 3), 'Gini': round(2 * float(np.mean(aucs)) - 1, 3), 'KS': round(float(np.mean(kss)), 3),
           'bad_rate_declined': round(float(np.mean(badd)), 3), 'band_n_mean': round(float(np.mean(bands)), 1)}
    for key, v in rec.items():
        p = float(np.mean(v)); res['_'.join(key)] = [round(100 * p, 1)] + (list(wilson(p, n)) if key[0] != 'ov' else [])
    for (r, d), v in fav.items():
        if v: p = float(np.mean(v)); res[f'fav{d}_{r}'] = [round(100 * p, 1)] + list(wilson(p, n))
    for r in REFS:
        res[f'favtop1_{r}'] = round(100 * float(np.mean(fav1[r])), 1); res[f'nreasons_{r}'] = round(float(np.mean(nre[r])), 2)
        res[f'tie1_{r}'] = round(100 * float(np.mean(ties[r])), 1)
        if sparse[r]: res[f'sparse10_{r}'] = round(100 * float(np.mean(sparse[r])), 1)
    res['n_declined_all'] = n_dec_all
    return res

if __name__ == '__main__':
    tag = sys.argv[1]; mode = sys.argv[2] if len(sys.argv) > 2 else 'main'
    name = tag.replace('_scope', ''); SC = tag.endswith('_scope')
    _m = metrics
    def metrics(*a, **kw): kw.setdefault('scope', SC); return _m(*a, **kw)
    out = {}
    if mode == 'main':
        folds, y = crossfit(name)
        out['factors_median'] = int(np.median([F['m'] for F in folds])); out['n'] = int(len(y)); out['bad_rate'] = round(float(y.mean()), 3)
        out['statements'] = len(set(MAP[name].values())); out['statements_used'] = int(np.median([F['n_st'] for F in folds]))
        out['char'] = metrics(name, folds); out['stmt'] = metrics(name, folds, level='stmt')
        out['k'] = {k: {lv: {m: metrics(name, folds, k=k, level=lv)[m] for m in ['set_max_all', 'top1_max_all', 'set_cut_all', 'favF1_max'] if m in metrics(name, folds, k=k, level=lv)} for lv in ['char', 'stmt']} for k in [1, 2, 3]}
        out['decline'] = {d: {m: v for m, v in metrics(name, folds, decline=d, level='stmt').items() if m in ['n_explained', 'top1_max_all', 'set_max_all', 'set_cut_all', 'favF1_max', 'set_clip_cut']} for d in [0.1, 0.2, 0.4, 0.5]}
        out['band'] = {b: {m: v for m, v in metrics(name, folds, band=b, level='stmt').items() if m in ['band_n_mean', 'set_cut_all', 'top1_cut_all', 'favF1_cut', 'set_clip_cut']} for b in [0.02, 0.10]}
        out['tie_random'] = {m: v for m, v in metrics(name, folds, tie='random').items() if m in ['top1_max_all', 'set_max_all', 'tie1_max', 'tie1_all']}
    else:  # binning sensitivity
        for mb in [4, 6, 8]:
            for mono in [True, False]:
                for iv in [0.02, 0.1]:
                    folds, y = crossfit(name, mb, mono, iv)
                    r = metrics(name, folds, level='stmt'); rc = metrics(name, folds)
                    out[f'bins{mb}_mono{int(mono)}_iv{iv}'] = {'factors': int(np.median([F['m'] for F in folds])), 'AUC': r['AUC'],
                        'stmt_top1_max_all': r['top1_max_all'][0], 'stmt_set_max_all': r['set_max_all'][0], 'stmt_set_cut_all': r['set_cut_all'][0],
                        'char_set_max_all': rc['set_max_all'][0], 'favF1_max': rc['favF1_max'][0]}
                    print(mb, mono, iv, out[f'bins{mb}_mono{int(mono)}_iv{iv}'], flush=True)
    json.dump(out, open(f'./v3_{tag}_{mode}.json', 'w'), indent=1, default=str)
    print(json.dumps(out if mode == 'main' else {}, indent=0, default=str)[:4000])
