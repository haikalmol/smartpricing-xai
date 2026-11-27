"""Paper 3 R1 core: scorecards, references, reason lists (characteristic & statement level), metrics."""
import pandas as pd, numpy as np, warnings, json, os
warnings.filterwarnings('ignore')
from optbinning import BinningProcess, Scorecard
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, roc_curve
RNG = 20261027
HELOC = './data/heloc_dataset_v1.csv'

def load(name):
    if name == 'german':
        d = pd.read_csv('./data/germancredit.csv')
        y = (d.pop('creditability') == 'bad').astype(int).values
        d = d.drop(columns=['personal_status_and_sex', 'foreign_worker', 'age_in_years'])
    elif name == 'taiwan':
        d = pd.read_csv('./data/taiwan_default.csv')
        y = d.pop('default payment next month').values
        d = d.drop(columns=['ID', 'SEX', 'MARRIAGE', 'AGE'])
    elif name == 'heloc':
        src = HELOC if os.path.exists(HELOC) else './data/carla_heloc.csv'
        d = pd.read_csv(src)
        if not pd.api.types.is_numeric_dtype(d['RiskPerformance']):
            y = (d.pop('RiskPerformance') == 'Bad').astype(int).values
            keep = ~(d == -9).all(axis=1)          # rows with no bureau record
            d, y = d[keep].reset_index(drop=True), y[keep.values]
        else:
            y = d.pop('RiskPerformance').astype(int).values   # placeholder copy (CARLA): 1 = bad assumed
    return d, y

SPECIAL = {'heloc': [-7, -8, -9]}
SPECIAL_ACTIVE = [None]
# scored but never stated as a reason (a reason must be specific; another score is not)
NOREASON = {'heloc': ['ExternalRiskEstimate']}
def eligible(S, name):
    S = S.copy()
    for c in NOREASON.get(name, []):
        if c in S.columns: S[c] = 0.0
    return S

def build(X, y, name, max_bins=6, monotonic=True, iv_min=0.02):
    cat = [c for c in X if X[c].dtype == object]
    fit_params = {}
    if monotonic:
        fit_params = {c: {'monotonic_trend': 'auto_asc_desc'} for c in X.columns if c not in cat}
    bp = BinningProcess(variable_names=list(X.columns), categorical_variables=cat, min_prebin_size=0.05, max_n_bins=max_bins,
                        special_codes=SPECIAL.get(name), selection_criteria={'iv': {'min': iv_min}},
                        binning_fit_params=fit_params or None)
    sc = Scorecard(binning_process=bp, estimator=LogisticRegression(max_iter=3000), scaling_method='pdo_odds',
                   scaling_method_params={'pdo': 20, 'odds': 50, 'scorecard_points': 600}, intercept_based=False, rounding=True)
    SPECIAL_ACTIVE[0] = SPECIAL.get(name)
    sc.fit(X, y, metric_special='empirical', metric_missing='empirical')
    return sc

def points(sc, X):
    tab = sc.table(style='detailed'); vars_ = list(tab['Variable'].unique())
    P = pd.DataFrame(index=X.index)
    for v in vars_:
        idx = np.asarray(sc.binning_process_.get_binned_variable(v).transform(X[v], metric='indices'))
        t = tab[tab.Variable == v]; pts = t['Points'].to_numpy(); bins = list(t['Bin'].astype(str))
        idx = idx.copy()
        sp = SPECIAL_ACTIVE[0]
        if sp: idx[np.asarray(X[v].isin(sp))] = bins.index('Special')        # special codes -> Special bin
        idx[np.asarray(X[v].isna())] = bins.index('Missing')
        P[v] = pts[idx]
    return P, tab

def references(Ptr, tab, s_tr, decline=0.30, band=0.05):
    cols = list(Ptr.columns)
    cut = np.quantile(s_tr, decline)
    b = (s_tr > cut) & (s_tr <= np.quantile(s_tr, min(decline + band, 0.999)))
    ref = {'max': tab.groupby('Variable')['Points'].max()[cols].astype(float),
           'all': Ptr.mean(),
           'cut': Ptr[b].mean()}
    ref['clip'] = np.minimum(ref['cut'], ref['all'])
    return ref, cut, int(b.sum()), Ptr[s_tr > cut].mean()

def reason_lists(S, k=4, tie='order', rng=None):
    """S: DataFrame of shortfalls (units = rows). top-k units with positive shortfall."""
    arr = S.to_numpy(dtype=float)
    if tie == 'random':
        arr = arr + (rng.random(arr.shape) * 1e-9)
    o = np.argsort(-arr, axis=1, kind='stable')
    lists = [[j for j in o[i] if arr[i, j] > 1e-12][:k] for i in range(len(arr))]
    tie1 = [bool(l) and (np.sum(np.isclose(arr[i], arr[i, l[0]], atol=1e-6)) > 1) for i, l in enumerate(lists)]
    return lists, np.array(tie1)

def to_statements(S, mapping):
    """aggregate characteristic shortfalls into statement shortfalls (PMML sums points missed per reason code)."""
    st = {}
    for c in S.columns:
        st.setdefault(mapping.get(c, c), []).append(c)
    return pd.DataFrame({k: S[v].sum(1) for k, v in st.items()}, index=S.index)

def wilson(p, n, z=1.96):
    if n == 0: return (np.nan, np.nan)
    d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (round(max(0.0, 100 * (c - h)), 1), round(min(100.0, 100 * (c + h)), 1))

def ks(y, s):
    fpr, tpr, _ = roc_curve(y, -s); return float(np.max(tpr - fpr))
