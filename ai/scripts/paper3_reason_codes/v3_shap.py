import json, numpy as np, shap, sys
from sklearn.model_selection import train_test_split
exec(open('./v3_core.py').read())
out = {}
for tag in sys.argv[1:]:
    name = tag.replace('_scope', ''); X, y = load(name)
    if name == 'taiwan': X = X.drop(columns=['EDUCATION'])
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.3, random_state=RNG, stratify=y)
    sc = build(Xtr, ytr, name); Ptr, tab = points(sc, Xtr); Pte, _ = points(sc, Xte)
    ref, cut, nb, appr = references(Ptr, tab, Ptr.sum(1)); dec = (Pte.sum(1) <= cut).to_numpy()
    if tag.endswith('_scope'): dec = dec & (Xte['PAY_0'] <= 0).to_numpy()
    cols = list(Ptr.columns)
    Wtr = sc.binning_process_.transform(Xtr[cols], metric='woe', metric_special='empirical', metric_missing='empirical'); Wte = sc.binning_process_.transform(Xte[cols], metric='woe', metric_special='empirical', metric_missing='empirical')[dec]
    ex = shap.LinearExplainer(sc.estimator_, shap.maskers.Independent(Wtr, max_samples=len(Wtr)))
    sv = ex.shap_values(Wte); phi = (Pte[dec] - ref['all']).to_numpy()
    W_all = Wte; 
    out[tag] = {'pearson': round(float(np.corrcoef(sv.ravel(), -phi.ravel())[0, 1]), 4),
                 'same_first_factor': round(100 * float(np.mean(np.argmax(sv, 1) == np.argmin(phi, 1))), 1), 'n': int(dec.sum())}
    print(tag, out[tag], flush=True)
json.dump(out, open('./v3_shap_' + '_'.join(sys.argv[1:]) + '.json', 'w'))
