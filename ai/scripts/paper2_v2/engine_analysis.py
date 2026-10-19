"""Paper 2 v2 analyses on the PRODUCTION rule engine (read-only; no app code modified).
Run from anywhere: python3 engine_analysis.py <path-to-repo-root>
"""
import sys, json, itertools, statistics, time, random
from decimal import Decimal
from pathlib import Path
REPO = Path(sys.argv[1]); OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(REPO / "backend"))
from app.engine import weighting as W
from app.engine.weighting import WeatherSignal, CalendarSignal, DensitySignal, compute_recommendation

WEATHER = ["Thunderstorm", "Rain", "Snow", "Drizzle", "Clouds", "Clear", "Mist"]  # Mist -> default rule (0)
CAL = {"weekday": CalendarSignal(False, None, False), "weekend": CalendarSignal(False, None, True),
       "holiday": CalendarSignal(True, "Libur", False)}
DENS = list(range(0, 21))
P, HPP = Decimal(100000), Decimal(1)

def wpts(w): return W._WEATHER_RULES.get(w, W._WEATHER_DEFAULT)[0]
CPTS = {"weekday": 0, "weekend": -5, "holiday": -10}
def dpts(n): return -8 if n >= W.DENSITY_HIGH_THRESHOLD else (6 if n <= W.DENSITY_LOW_THRESHOLD else 0)

rows = []
for w, c, n in itertools.product(WEATHER, CAL, DENS):
    r = compute_recommendation(P, HPP, WeatherSignal(w, w.lower(), 28.0), DensitySignal(n), CAL[c])
    pts = [float(x.points) for x in r.contributions]  # order: weather, calendar, density
    assert pts == [wpts(w), CPTS[c], dpts(n)], (w, c, n, pts)
    dom = max(r.contributions, key=lambda x: abs(x.points))
    k = [x.input_name for x in r.contributions].index(dom.input_name)
    mags = [abs(p) for p in pts]
    tie = mags.count(max(mags)) > 1 and max(mags) > 0
    S = sum(pts); raw = 5 + S; delta = float(r.discount_pct)
    shown = pts[k] if max(mags) > 0 else 0.0
    conflict = (shown != 0 and S != 0 and (shown > 0) != (S > 0))
    zero_net_nonzero_reason = (shown != 0 and S == 0)
    coverage = (abs(shown) / sum(mags)) if sum(mags) > 0 else None
    rows.append(dict(weather=w, calendar=c, density=n, pw=pts[0], pc=pts[1], pd=pts[2], raw=raw, delta=delta,
                     clipped=(raw != delta), dominant=dom.input_name if max(mags) > 0 else "none", tie=tie,
                     conflict=conflict, zero_net_nonzero_reason=zero_net_nonzero_reason, coverage=coverage,
                     no_signal_msg=(max(mags) == 0)))

def summarize(rs, label):
    n = len(rs); cls = {(r["pw"], r["pc"], r["pd"]) for r in rs}
    cov = [r["coverage"] for r in rs if r["coverage"] is not None]
    return dict(label=label, scenarios=n, distinct_input_classes=len(cls),
        zero_discount=sum(r["delta"] == 0 for r in rs), clipped_low=sum(r["raw"] < 0 for r in rs),
        clipped_high=sum(r["raw"] > 25 for r in rs), max_raw=max(r["raw"] for r in rs),
        ties=sum(r["tie"] for r in rs), sign_conflicts=sum(r["conflict"] for r in rs),
        reason_shown_but_net_zero=sum(r["zero_net_nonzero_reason"] for r in rs),
        no_signal_message=sum(r["no_signal_msg"] for r in rs),
        no_signal_message_delta=sorted({r["delta"] for r in rs if r["no_signal_msg"]}),
        coverage_mean=round(statistics.mean(cov), 3), coverage_min=round(min(cov), 3),
        coverage_full_share=round(sum(c == 1 for c in cov) / len(cov), 3))

orig = [r for r in rows if r["weather"] in ("Clear", "Clouds", "Rain")]
res = {"original_grid_189": summarize(orig, "Clear/Clouds/Rain x 3 calendars x density 0-20"),
       "full_grid": summarize(rows, "all 7 weather rules x 3 calendars x density 0-20"),
       "full_grid_no_snow": summarize([r for r in rows if r["weather"] != "Snow"], "without Snow")}
res["conflict_examples"] = [ {k: r[k] for k in ("weather","calendar","density","pw","pc","pd","raw","delta","dominant")}
    for r in rows if r["conflict"] or r["zero_net_nonzero_reason"]][:12]

# ---------- B. exact interventional Shapley on the clipped engine ----------
Wv = sorted({wpts(w) for w in WEATHER if w != "Snow"}); Wd = [wpts(w) for w in WEATHER if w != "Snow"]
Cd = list(CPTS.values()); Dd = [dpts(n) for n in DENS]
f = lambda a, b, c: min(25, max(0, 5 + a + b + c))
def v(S, x):
    pools = [[x[i]] if i in S else dom for i, dom in enumerate((Wd, Cd, Dd))]
    vals = [f(a, b, c) for a in pools[0] for b in pools[1] for c in pools[2]]
    return sum(vals) / len(vals)
from math import factorial
def shap3(x):
    phi = []
    for i in range(3):
        others = [j for j in range(3) if j != i]; s = 0
        for k in range(3):
            for S in itertools.combinations(others, k):
                wgt = factorial(len(S)) * factorial(3 - len(S) - 1) / factorial(3)
                s += wgt * (v(set(S) | {i}, x) - v(set(S), x))
        phi.append(s)
    return phi
means = [statistics.mean(Wd), statistics.mean(Cd), statistics.mean(Dd)]
dev_unclipped, dev_clipped, rank_disagree, n_sc, add_err = [], [], 0, 0, []
Ef = v(set(), (0, 0, 0))
for r in rows:
    if r["weather"] == "Snow": continue
    x = (r["pw"], r["pc"], r["pd"]); phi = shap3(x); n_sc += 1
    add_err.append(abs(sum(phi) - (f(*x) - Ef)))
    lin = [x[i] - means[i] for i in range(3)]
    d = max(abs(phi[i] - lin[i]) for i in range(3))
    (dev_clipped if r["clipped"] else dev_unclipped).append(d)
    if max(abs(p) for p in x) > 0:
        if max(range(3), key=lambda i: abs(phi[i])) != max(range(3), key=lambda i: abs(x[i])): rank_disagree += 1
res["shapley_on_engine"] = dict(scenarios=n_sc, baseline_E_f=round(Ef, 3),
    max_additivity_error=max(add_err),
    unclipped_scenarios=len(dev_unclipped), max_dev_from_centered_points_unclipped=round(max(dev_unclipped), 4),
    clipped_scenarios=len(dev_clipped), mean_dev_clipped=round(statistics.mean(dev_clipped), 3),
    max_dev_clipped=round(max(dev_clipped), 3), top_factor_disagrees_with_displayed=rank_disagree)

# ---------- C. weight perturbation (+/-20%) ----------
base = dict(Thunderstorm=12, Rain=10, Drizzle=8, Clouds=-5, Clear=-5, weekend=-5, holiday=-10, dhigh=-8, dlow=6, BASE=5)
grid = [r for r in rows if r["weather"] != "Snow"]
def evalp(p, r):
    pw = {"Mist": 0}.get(r["weather"], p.get(r["weather"], 0)); pc = {"weekday": 0, "weekend": p["weekend"], "holiday": p["holiday"]}[r["calendar"]]
    pd = p["dhigh"] if r["density"] >= 15 else (p["dlow"] if r["density"] <= 5 else 0)
    pts = [pw, pc, pd]; d = min(25, max(0, p["BASE"] + sum(pts)))
    mags = [abs(t) for t in pts]; k = mags.index(max(mags)) if max(mags) > 0 else -1
    return d, k
ref = [evalp(base, r) for r in grid]
assert all(abs(a[0] - r["delta"]) < 1e-9 for a, r in zip(ref, grid))
oat = {}
for key in base:
    for s in (0.8, 1.2):
        p = dict(base); p[key] = base[key] * s
        out = [evalp(p, r) for r in grid]
        oat[f"{key}x{s}"] = dict(delta_changed=round(sum(abs(o[0]-q[0]) >= 1 for o, q in zip(out, ref)) / len(grid), 3),
                                 reason_changed=round(sum(o[1] != q[1] for o, q in zip(out, ref)) / len(grid), 3))
random.seed(42); mc = []
for _ in range(2000):
    p = {k: b * random.uniform(0.8, 1.2) for k, b in base.items()}
    out = [evalp(p, r) for r in grid]
    mc.append((statistics.mean(abs(o[0]-q[0]) for o, q in zip(out, ref)),
               sum(abs(o[0]-q[0]) >= 1 for o, q in zip(out, ref)) / len(grid),
               sum(o[1] != q[1] for o, q in zip(out, ref)) / len(grid),
               sum((o[0] == 0) != (q[0] == 0) for o, q in zip(out, ref)) / len(grid)))
def q(xs, a): xs = sorted(xs); return round(xs[int(a * (len(xs) - 1))], 3)
res["weight_perturbation"] = dict(scenarios=len(grid), draws=2000,
    mean_abs_change_pp=dict(median=q([m[0] for m in mc], .5), p95=q([m[0] for m in mc], .95)),
    share_delta_change_ge1pp=dict(median=q([m[1] for m in mc], .5), p95=q([m[1] for m in mc], .95)),
    share_reason_change=dict(median=q([m[2] for m in mc], .5), p95=q([m[2] for m in mc], .95)),
    share_zero_flip=dict(median=q([m[3] for m in mc], .5), p95=q([m[3] for m in mc], .95)),
    one_at_a_time=oat)

# ---------- D. cost-floor binding vs HPP/price ratio ----------
res["hpp_binding"] = {f"{r_:.2f}": round(sum((1 - x["delta"] / 100) < r_ for x in grid) / len(grid), 3)
                      for r_ in [0.50, 0.60, 0.70, 0.75, 0.80, 0.85, 0.90, 0.95, 0.99]}
json.dump(res, open(OUT / "engine_results.json", "w"), indent=1)
import csv
with open(OUT / "engine_grid.csv", "w", newline="") as fh:
    wr = csv.DictWriter(fh, fieldnames=list(rows[0])); wr.writeheader(); wr.writerows(rows)
print(json.dumps({k: v for k, v in res.items() if k not in ("conflict_examples",)}, indent=1)[:6000])
print("EXAMPLES", json.dumps(res["conflict_examples"]))
