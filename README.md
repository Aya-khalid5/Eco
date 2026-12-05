# Customer Churn Intelligence

A Streamlit data product for e-commerce customer churn: score any customer with the **Random Forest from the original notebook**, and explore which behaviours separate customers who stay from those who leave.

**Pages:** Home · Predict churn · Insights · Model

| | |
|---|---|
| Customers analysed | 49,951 (after the notebook's cleaning) |
| Test accuracy | 89.8% |
| Churn precision / recall | 89.9% / 73.6% |
| ROC-AUC / PR-AUC | 0.907 / 0.873 |

## Project structure

```
app.py                      Streamlit app (4 pages)
churn_core.py               Prediction logic: notebook's feature engineering + model loading (no Streamlit)
charts.py, theme.py         Chart helpers and the maroon/gold theme (palette lives in theme.PALETTE)
export_model.py             Separate script that extracts the model from the notebook (see below)
notebook/                   ecommerce_customer.ipynb - the ORIGINAL notebook, byte-for-byte unchanged
artifacts/
  rf_model.joblib           The notebook's fitted rf_model (preprocessing + RandomForest in one Pipeline)
  model_meta.json           Feature order, input ranges, categories, metrics, importances, example customers
  verification.json         Results of the consistency checks below
data/
  ecommerce_customer_churn_dataset.csv   Raw dataset (input of the notebook)
  customer_churn.csv                     The notebook's own final dataset (its last cell writes it); used by Insights
tests/smoke_test.py         Runs every page of app.py without a Streamlit server
.streamlit/config.toml      Theme + server settings
```

## Run locally

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

Python 3.12 or newer is recommended (the model was saved with Python 3.12, scikit-learn 1.9.1, pandas 3.0.6).

## How the original notebook was preserved

* `notebook/ecommerce_customer.ipynb` is the file you provided - never opened for writing. Its SHA-256 is recorded before and after extraction in `artifacts/verification.json` (`notebook_unchanged: true`).
* `export_model.py` reads the notebook and executes its own code cells **verbatim and in order** up to the cell that fits `rf_model`. It skips only chart cells and the Logistic Regression / SMOTE / KNN experiments, which do not influence `rf_model`. Same cleaning, same 80/20 split (`random_state=42`), same feature engineering, same Random Forest parameters.
* Nothing was re-tuned, re-engineered or "improved".

### Verification performed (see `artifacts/verification.json`)

1. Re-computed Random Forest metrics are **identical** to the numbers stored in the notebook's own output (accuracy 0.8977079…, ROC-AUC 0.9074050…, PR-AUC 0.8732694…, confusion matrix [[6801, 243], [779, 2168]]).
2. The saved `.joblib` model reloads and gives identical probabilities.
3. `churn_core.make_features()` (used by the app) reproduces the notebook's `X_test` **exactly** (same column names, order, values) and gives identical predictions on all 9,991 held-out customers.
4. The three example customers in the app are real held-out rows; the app returns exactly the notebook's probability for each (4.0%, 16.5%, 87.5%).

To regenerate the artifacts yourself: `pip install -r requirements-dev.txt && python export_model.py`.

## Things worth knowing

* **Scoring one customer.** The notebook's cleaning (IQR outliers -> missing -> group-median fill) is computed from whole-dataset statistics, so it has no single-record equivalent. The app therefore passes the entered values to the model as they are (the fitted imputer still handles any missing value) and computes the two engineered features with the notebook's formulas. To keep inputs inside what the model has seen, slider ranges are the ranges of the cleaned training data.
* **Features not asked for.** `Signup_Quarter` is dropped by the notebook before modelling, so the app does not ask for it.
* **Risk bands** (Low < 30%, Moderate 30-50%, High 50-75%, Very high 75%+) are presentation wording only. The model's own decision is the notebook's 0.5 threshold.
* **Recall is 73.6%**: about 1 in 4 customers who leave are not flagged at the 0.5 threshold. Use scores to prioritise outreach, not as a verdict.
* **Design.** The palette follows the maroon/gold identity of the Power BI dashboard (maroon = Churn series and surfaces, gold = highlights and controls). To match exact hex codes from a cover image, edit `PALETTE` in `theme.py`; every page follows.

## Deploy on Streamlit Community Cloud

1. Create a GitHub repository and push this folder (the model is ~28 MB and the CSVs ~17 MB, all under GitHub's 100 MB file limit):
   ```bash
   git init && git add . && git commit -m "Customer churn Streamlit app"
   git branch -M main
   git remote add origin https://github.com/<your-user>/<repo>.git
   git push -u origin main
   ```
2. Go to <https://share.streamlit.io>, sign in with GitHub, choose **Create app**.
3. Select the repository, branch `main`, main file path `app.py`.
4. Under **Advanced settings** choose Python 3.12 (or newer), then **Deploy**.
5. `requirements.txt` pins scikit-learn/pandas/numpy/joblib to the versions used to save the model - keep them in sync if you re-export.

## Tests

```bash
python tests/smoke_test.py
```

Runs every page of `app.py` against a lightweight stand-in for Streamlit, enforcing Streamlit's widget rules (ranges, types, option membership), and checks the example customers against the notebook's probabilities. It complements, but does not replace, `streamlit run app.py`.

---
Built by Aya Khaled Abdelaziz · Junior Data Analyst · [Portfolio](https://portfolio-hazel-seven-69.vercel.app/)
