"""Per-request latency and cold-start import time: rule engine vs XGBoost+TreeSHAP. Read-only."""
import sys, time, json, statistics, subprocess, io, contextlib
from decimal import Decimal
from pathlib import Path
REPO = Path(sys.argv[1]); OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(REPO / "backend")); sys.path.insert(0, str(REPO / "ai" / "scripts"))
import numpy as np, pandas as pd, joblib, shap, xgboost
from app.engine.weighting import compute_recommendation, WeatherSignal, CalendarSignal, DensitySignal
with contextlib.redirect_stdout(io.StringIO()):
    import train_price_model as T
    df = T.load_and_clean(); X = T.engineer_features(df)
    if isinstance(X, tuple): X = X[0]
bundle = joblib.load(REPO / "ai" / "models" / "xgb_model.pkl")
model = bundle["model"]; feat = bundle["feature_names"]
X = X[feat]
row = X.iloc[[0]]
def stats(ts): ts = sorted(ts); return dict(n=len(ts), median_ms=round(statistics.median(ts)*1e3, 4), p95_ms=round(ts[int(.95*(len(ts)-1))]*1e3, 4), mean_ms=round(statistics.mean(ts)*1e3, 4))
w, c, d = WeatherSignal("Rain", "hujan", 26.0), CalendarSignal(False, None, False), DensitySignal(3)
for _ in range(200): compute_recommendation(Decimal(100000), Decimal(60000), w, d, c)
tr = []
for _ in range(10000):
    t = time.perf_counter(); compute_recommendation(Decimal(100000), Decimal(60000), w, d, c); tr.append(time.perf_counter() - t)
expl = shap.TreeExplainer(model)
for _ in range(50): model.predict(row); expl(row)
tp, ts_ = [], []
for _ in range(1000):
    t = time.perf_counter(); model.predict(row); t1 = time.perf_counter(); expl(row); t2 = time.perf_counter()
    tp.append(t1 - t); ts_.append(t2 - t)
res = dict(rule_engine_per_request=stats(tr), xgb_predict_only=stats(tp), xgb_predict_plus_treeshap=stats(ts_),
           n_features=len(feat), n_rows=len(X))
def cold(code, runs=10):
    out = []
    for _ in range(runs):
        r = subprocess.run([sys.executable, "-c", "import time;t=time.perf_counter();" + code + ";print(time.perf_counter()-t)"],
                           capture_output=True, text=True, cwd=str(REPO / "backend"))
        out.append(float(r.stdout.strip().splitlines()[-1]))
    return dict(runs=runs, median_s=round(statistics.median(out), 3), sd_s=round(statistics.stdev(out), 3))
res["cold_import_rule_engine"] = cold("import app.engine.weighting")
res["cold_import_ml_stack_plus_model"] = cold(f"import numpy,pandas,xgboost,shap,joblib;joblib.load(r'{REPO / 'ai' / 'models' / 'xgb_model.pkl'}')")
# TreeSHAP additivity on all rows + waterfall examples
sv = expl(X); pred = model.predict(X)
res["treeshap_max_additivity_error_log1p"] = float(np.max(np.abs(sv.base_values + sv.values.sum(1) - pred)))
y = df.loc[X.index, "Price Starts From"] if "Price Starts From" in df.columns else None
ex = {}
for idx in (384, 147, 56):
    pl = float(pred[idx]); ex[idx] = dict(pred_log1p=round(pl, 3), pred_idr=round(float(np.expm1(pl))), actual_idr=float(y.iloc[idx]) if y is not None else None)
    if y is not None: ex[idx]["ratio_pred_over_actual"] = round(float(np.expm1(pl)) / float(y.iloc[idx]), 2)
res["waterfall_examples"] = ex
res["model_params"] = {k: v for k, v in model.get_params().items() if k in ("n_estimators", "max_depth", "learning_rate", "subsample", "colsample_bytree")}
res["versions"] = dict(python=sys.version.split()[0], xgboost=xgboost.__version__, shap=shap.__version__)
json.dump(res, open(OUT / "latency_results.json", "w"), indent=1, default=str)
print(json.dumps(res, indent=1, default=str))
