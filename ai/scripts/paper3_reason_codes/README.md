# Paper 3 — Reference dependence of adverse-action reasons in point-based credit scorecards

Analysis code and result files for the manuscript *"Which Reasons? Reference Dependence of Adverse-Action Reasons in Point-Based Credit Scorecards"* (submitted to the Journal of Information and Organizational Sciences, 2026).

## Contents

| File | Purpose |
|---|---|
| `v3_core.py` | Data loading, scorecard development (optimal binning + logistic regression + integer scaling), references (max, all-applicant, cutoff, clipped), reason lists at characteristic and statement level, metrics |
| `v3_maps.py` | Characteristic-to-reason-statement mappings (Regulation B sample-form wording where it fits, creditor-specific "Other" statements otherwise) |
| `v3_run.py` | Main audit with five-fold stratified cross-fitting (`main`) and the sensitivity grid (`sens`) |
| `v3_boot.py` | Redevelopment stability: bootstrap refits, full and with fixed binning |
| `v3_shap.py` | Implementation check of Lemma 1 against the `shap` library |
| `v3_figs.py` | Figures |
| `v3_*_main.json`, `v3_*_sens.json`, `v3_boot_*.json`, `v3_shap_*.json`, `v3_german_*` | Result files reported in the paper |

## Data (not redistributed here)

Place the files in `./data/`:

- `germancredit.csv`: German Credit data (Hofmann, 1994), UCI Machine Learning Repository, https://doi.org/10.24432/C5NC77. The CSV with column `creditability` is the version shipped with the `scorecardpy` package.
- `taiwan_default.csv`: Default of credit card clients (Yeh, 2009), UCI, https://doi.org/10.24432/C55S3H, saved as CSV.
- `heloc_dataset_v1.csv`: FICO Explainable Machine Learning Challenge (2018) HELOC data, 10,459 records, obtained through https://huggingface.co/datasets/mstz/heloc. Please check the record and class counts against the original.

## Running

Run the scripts from this folder:

```bash
pip install optbinning==1.0.0 scikit-learn==1.9.1 shap==0.54.1 pandas numpy matplotlib
python v3_run.py german main        # also: taiwan, taiwan_scope, heloc; mode "sens" for the sensitivity grid
python v3_boot.py german 100        # bootstrap refits
python v3_shap.py german taiwan     # Lemma 1 check
python v3_figs.py
```

`taiwan_scope` restricts the explained declines to accounts that were not currently delinquent (PAY_0 ≤ 0), matching the adverse-action scope used in the paper. Versions used: optbinning 1.0.0, scikit-learn 1.9.1, shap 0.54.1, pandas 3.0.5, numpy 2.5.3. Random seed: 20261027.

## License

Same as the repository.
