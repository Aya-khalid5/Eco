"""
export_model.py
===============
Extracts the ALREADY-DEFINED Random Forest pipeline from the original notebook
so that the Streamlit app can use it.

What this script does
---------------------
* Reads  notebook/ecommerce_customer.ipynb  (never writes to it).
* Executes the notebook's own code cells, character for character, in the
  original order, up to and including the cell that fits `rf_model`.
  Cells that only draw charts or fit the *other* models (Logistic Regression,
  SMOTE, KNN) are skipped because they do not influence `rf_model`.
* Saves the fitted `rf_model` (a scikit-learn Pipeline = fitted preprocessing
  + RandomForestClassifier) with joblib.
* Re-computes the notebook's Random Forest metrics and checks them against the
  numbers stored in the notebook's own saved output.
* Checks that the app's feature-building code (churn_core.make_features)
  reproduces the notebook's X_test exactly and gives identical predictions.

Nothing about the methodology is changed: same cleaning, same split
(random_state=42), same feature engineering, same Random Forest parameters.

Usage
-----
    python export_model.py                      # uses notebook/ + data/ in this folder
    python export_model.py --csv path/to/ecommerce_customer_churn_dataset.csv
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import io
import json
import os
import platform
import re
import sys
import types
import warnings
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

import matplotlib

matplotlib.use("Agg")  # no GUI needed; plotting cells are skipped anyway

HERE = Path(__file__).resolve().parent
NOTEBOOK = HERE / "notebook" / "ecommerce_customer.ipynb"
ARTIFACTS = HERE / "artifacts"
DATA_DIR = HERE / "data"

# Cells containing any of these tokens are skipped (charts / other models).
SKIP_TOKENS = ("plt.", "sns.", "smote", "SMOTE", "logistic_model", "knn_model")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_code_cells(nb_path: Path):
    nb = json.loads(nb_path.read_text(encoding="utf-8"))
    cells = []
    for i, c in enumerate(nb["cells"]):
        if c["cell_type"] == "code":
            cells.append((i, "".join(c["source"]), c.get("outputs", [])))
    return cells


def stub_imblearn_if_missing():
    """imbalanced-learn is only used by the SMOTE experiment (skipped here).
    The notebook's import cell still imports it, so provide an inert stub if it
    is not installed. When imbalanced-learn IS installed, the real one is used."""
    try:
        import imblearn  # noqa: F401
        return False
    except ModuleNotFoundError:
        pkg = types.ModuleType("imblearn")
        over = types.ModuleType("imblearn.over_sampling")
        pipe = types.ModuleType("imblearn.pipeline")
        over.SMOTE = type("SMOTE", (), {})
        pipe.Pipeline = type("Pipeline", (), {})
        sys.modules.update({"imblearn": pkg, "imblearn.over_sampling": over,
                            "imblearn.pipeline": pipe})
        return True


def parse_notebook_rf_reference(cells):
    """Read the Random Forest numbers the notebook itself printed."""
    for _, src, outs in cells:
        if "Random Forest Accuracy" in src:
            text = "".join("".join(o.get("text", "")) for o in outs
                           if o.get("output_type") == "stream")
            acc = float(re.search(r"Random Forest Accuracy:\s*([0-9.]+)", text).group(1))
            roc = float(re.search(r"ROC-AUC:\s*([0-9.]+)", text).group(1))
            pr = float(re.search(r"PR-AUC:\s*([0-9.]+)", text).group(1))
            m = re.search(r"\[\[\s*(\d+)\s+(\d+)\]\s*\[\s*(\d+)\s+(\d+)\]\]", text)
            cm = [[int(m.group(1)), int(m.group(2))], [int(m.group(3)), int(m.group(4))]]
            return {"accuracy": acc, "roc_auc": roc, "pr_auc": pr, "confusion_matrix": cm}
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default=None, help="path to ecommerce_customer_churn_dataset.csv")
    args = ap.parse_args()

    warnings.filterwarnings("ignore")
    ARTIFACTS.mkdir(exist_ok=True)
    DATA_DIR.mkdir(exist_ok=True)

    nb_hash_before = sha256(NOTEBOOK)
    csv_path = Path(args.csv) if args.csv else None
    if csv_path is None:
        for cand in (HERE / "data" / "ecommerce_customer_churn_dataset.csv",
                     HERE / "ecommerce_customer_churn_dataset.csv"):
            if cand.exists():
                csv_path = cand
                break
    if csv_path is None or not csv_path.exists():
        sys.exit("Raw dataset not found. Pass --csv path/to/ecommerce_customer_churn_dataset.csv")

    cells = load_code_cells(NOTEBOOK)
    stubbed = stub_imblearn_if_missing()

    fit_idx = next(i for i, s, _ in cells if "rf_model.fit(X_train, y_train)" in s)
    concat_idx = next(i for i, s, _ in cells if "pd.concat([df_train_fea,df_test_fea]" in s)
    csv_out_idx = next(i for i, s, _ in cells if "df.to_csv('customer_churn.csv'" in s)

    ns = {"__name__": "__notebook__", "display": print}
    os.chdir(csv_path.parent)  # the notebook reads the CSV by bare filename
    if csv_path.name != "ecommerce_customer_churn_dataset.csv":
        sys.exit("The CSV must be named ecommerce_customer_churn_dataset.csv (as in the notebook).")

    ran, skipped = 0, []
    for idx, src, _ in cells:
        if idx > fit_idx:
            break
        is_import_cell = src.lstrip().startswith("import math")
        if not is_import_cell and any(tok in src for tok in SKIP_TOKENS):
            skipped.append(idx)
            continue
        with contextlib.redirect_stdout(io.StringIO()):
            exec(compile(src, f"<notebook cell {idx}>", "exec"), ns)
        ran += 1
    print(f"Executed {ran} notebook cells verbatim; skipped {len(skipped)} plot/other-model cells.")
    if stubbed:
        print("(imbalanced-learn not installed: inert stub used; it is not needed for the Random Forest.)")

    rf_model = ns["rf_model"]
    X_train, X_test = ns["X_train"], ns["X_test"]
    y_train, y_test = ns["y_train"], ns["y_test"]

    # ---- 1) metrics: must equal what the notebook itself printed -------------
    from sklearn.metrics import (accuracy_score, average_precision_score,
                                 classification_report, confusion_matrix, roc_auc_score)
    y_pred = rf_model.predict(X_test)
    y_prob = rf_model.predict_proba(X_test)[:, 1]
    metrics = {
        "accuracy": float(accuracy_score(y_test, y_pred)),
        "roc_auc": float(roc_auc_score(y_test, y_prob)),
        "pr_auc": float(average_precision_score(y_test, y_prob)),
        "confusion_matrix": confusion_matrix(y_test, y_pred).tolist(),
        "report": classification_report(y_test, y_pred, output_dict=True),
        "n_train": int(len(X_train)),
        "n_test": int(len(X_test)),
    }
    ref = parse_notebook_rf_reference(cells)
    verification = {"notebook_reference": ref, "reproduced": {
        k: metrics[k] for k in ("accuracy", "roc_auc", "pr_auc", "confusion_matrix")}}
    if ref:
        verification["metrics_match_notebook"] = bool(
            abs(ref["accuracy"] - metrics["accuracy"]) < 1e-9
            and abs(ref["roc_auc"] - metrics["roc_auc"]) < 1e-9
            and abs(ref["pr_auc"] - metrics["pr_auc"]) < 1e-9
            and ref["confusion_matrix"] == metrics["confusion_matrix"])
    print("Reproduced:", {k: metrics[k] for k in ("accuracy", "roc_auc", "pr_auc")})
    print("Notebook   :", ref)
    print("Metrics identical to the notebook's saved output:", verification.get("metrics_match_notebook"))

    # ---- 2) save the fitted pipeline ----------------------------------------
    model_path = ARTIFACTS / "rf_model.joblib"
    joblib.dump(rf_model, model_path, compress=3)
    reloaded = joblib.load(model_path)
    same = np.array_equal(reloaded.predict_proba(X_test), rf_model.predict_proba(X_test))
    verification["saved_model_predictions_identical"] = bool(same)
    print(f"Saved {model_path.name}: {model_path.stat().st_size/1e6:.1f} MB; "
          f"reloaded predictions identical: {same}")

    # ---- 3) metadata the app needs -----------------------------------------
    feature_order = list(X_train.columns)
    num_cols = ns["numerical_cols"]
    cat_cols = ns["categorical_cols"]
    clean_train = ns["df_train_clean"]

    ranges = {}
    for c in num_cols:
        s = X_train[c].dropna()
        ranges[c] = {"min": float(s.min()), "max": float(s.max()),
                     "median": float(s.median()),
                     "is_integer": bool(np.allclose(s, s.round()))}
    categories = {c: sorted(map(str, X_train[c].dropna().unique())) for c in cat_cols}
    country_cities = {k: sorted(map(str, v)) for k, v in
                      clean_train.groupby("Country")["City"].unique().items()}
    defaults = {c: str(X_train[c].mode().iloc[0]) for c in cat_cols}

    # grouped feature importance (one-hot columns summed back to their feature)
    pre = rf_model.named_steps["preprocessor"]
    names = list(pre.get_feature_names_out())
    imps = rf_model.named_steps["model"].feature_importances_
    grouped = {}
    for n, v in zip(names, imps):
        kind, _, rest = n.partition("__")
        base = rest
        if kind == "cat":
            base = next(c for c in cat_cols if rest.startswith(c + "_"))
        grouped[base] = grouped.get(base, 0.0) + float(v)
    grouped = dict(sorted(grouped.items(), key=lambda kv: -kv[1]))

    # a few real held-out customers to use as example profiles in the app
    # (already cleaned by the notebook; no values are altered)
    raw_cols = [c for c in feature_order if c not in ("Purchase_Frequency", "Service_Contact_Rate")]
    order = np.argsort(y_prob)
    picks = {
        "Loyal customer (low risk)": order[len(order) // 20],
        "Typical customer": order[len(order) // 2],
        "At-risk customer (high risk)": order[-len(order) // 20],
    }
    examples = {}
    for label, pos in picks.items():
        row = X_test.iloc[int(pos)][raw_cols]
        examples[label] = {k: (v.item() if hasattr(v, "item") else v) for k, v in row.items()}
        examples[label]["_notebook_churn_probability"] = float(y_prob[int(pos)])

    meta = {
        "feature_order": feature_order,
        "raw_features": raw_cols,
        "numeric_features": list(num_cols),
        "categorical_features": list(cat_cols),
        "ranges": ranges,
        "categories": categories,
        "country_cities": country_cities,
        "defaults": defaults,
        "importance_grouped": grouped,
        "metrics": metrics,
        "examples": examples,
        "versions": {"python": platform.python_version(),
                     "scikit-learn": __import__("sklearn").__version__,
                     "pandas": pd.__version__, "numpy": np.__version__,
                     "joblib": joblib.__version__},
        "model_params": ns["rf_model"].named_steps["model"].get_params(),
    }
    (ARTIFACTS / "model_meta.json").write_text(json.dumps(meta, indent=2, default=str))

    # ---- 4) the app's feature code must reproduce X_test exactly -------------
    sys.path.insert(0, str(HERE))
    import churn_core  # noqa: E402
    raw_test = ns["df_test_fea"].loc[X_test.index, raw_cols]
    rebuilt = churn_core.make_features(raw_test, feature_order)
    pd.testing.assert_frame_equal(rebuilt, X_test[feature_order], check_exact=True)
    app_prob = reloaded.predict_proba(rebuilt)[:, 1]
    verification["app_features_equal_notebook_X_test"] = True
    verification["app_predictions_equal_notebook"] = bool(np.array_equal(app_prob, y_prob))
    verification["rows_checked"] = int(len(rebuilt))
    print("App feature builder == notebook X_test:", True,
          "| predictions identical on", len(rebuilt), "held-out rows:",
          verification["app_predictions_equal_notebook"])

    # ---- 5) notebook's own final dataset (used for the Insights page) --------
    for idx, src, _ in cells:
        if idx in (concat_idx,):
            with contextlib.redirect_stdout(io.StringIO()):
                exec(compile(src, f"<notebook cell {idx}>", "exec"), ns)
    os.chdir(DATA_DIR)
    for idx, src, _ in cells:
        if idx == csv_out_idx:  # df.to_csv('customer_churn.csv', index=False)
            exec(compile(src, f"<notebook cell {idx}>", "exec"), ns)

    verification["notebook_file_sha256_before"] = nb_hash_before
    verification["notebook_file_sha256_after"] = sha256(NOTEBOOK)
    verification["notebook_unchanged"] = nb_hash_before == sha256(NOTEBOOK)
    (ARTIFACTS / "verification.json").write_text(json.dumps(verification, indent=2))
    print("Notebook file unchanged:", verification["notebook_unchanged"])
    print("Done.")


if __name__ == "__main__":
    main()
