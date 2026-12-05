"""
E-commerce Customer Churn Intelligence - Streamlit app
Run with:  streamlit run app.py
"""
from __future__ import annotations

import math

import streamlit as st

import charts
import churn_core as core
from theme import CSS, PALETTE as P, chart_panel, html, kpi_grid, page_title

st.set_page_config(page_title="Customer Churn Intelligence", page_icon="📊", layout="wide",
                   initial_sidebar_state="expanded")
st.markdown(CSS, unsafe_allow_html=True)

PAGES = ["Home", "Predict churn", "Insights", "Model"]
PORTFOLIO_URL = "https://portfolio-hazel-seven-69.vercel.app/"
AUTHOR = "Aya Khaled Abdelaziz"

meta = core.load_meta()
metrics = meta["metrics"]
report1 = metrics["report"]["1.0"]


# ------------------------------------------------------------------------------ data (cached)
@st.cache_data(show_spinner=False)
def get_tables():
    return core.insight_tables(core.load_customers())


@st.cache_data(show_spinner=False)
def insight_images():
    t = get_tables()
    return {
        "cart": charts.rate_bars(t["cart"]["labels"], t["cart"]["rates"], t["avg_churn"], t["cart"]["counts"]),
        "calls": charts.rate_bars(t["calls"]["labels"], t["calls"]["rates"], t["avg_churn"], t["calls"]["counts"]),
        "age": charts.rate_bars(t["age"]["labels"], t["age"]["rates"], t["avg_churn"], t["age"]["counts"]),
        "gap": charts.gap_bars(t["gap"]["labels"], t["gap"]["pct"]),
    }


@st.cache_data(show_spinner=False)
def model_images():
    imp = meta["importance_grouped"]
    return {"cm": charts.confusion(metrics["confusion_matrix"]),
            "imp": charts.importance_bars(list(imp.keys()), list(imp.values()), top=10)}


def footer():
    st.markdown(html(f"""
    <div class="footer"><span>Built by <b>{AUTHOR}</b> · Junior Data Analyst</span>
    <span><a href="{PORTFOLIO_URL}" target="_blank">Portfolio</a> · Random Forest model from the original notebook, unchanged</span></div>
    """), unsafe_allow_html=True)


def go(page: str):
    st.session_state["page"] = page


# ------------------------------------------------------------------------------ sidebar
def sidebar() -> str:
    with st.sidebar:
        st.markdown(html(f"""
        <div class="brand"><div class="logo">CI</div>
        <div class="name">Churn Intelligence<small>E-commerce analytics</small></div></div>
        """), unsafe_allow_html=True)
        st.radio("Navigation", PAGES, key="page", label_visibility="collapsed")
        st.markdown(html(f"""
        <div class="side-note">Random Forest · 200 trees<br>Accuracy {metrics['accuracy']*100:.1f}% · ROC-AUC {metrics['roc_auc']:.3f}<br>
        Trained on {metrics['n_train']:,} customers, tested on {metrics['n_test']:,}.</div>
        """), unsafe_allow_html=True)
    return st.session_state["page"]


# ------------------------------------------------------------------------------ Home
def page_home():
    t = get_tables()
    st.markdown(html(f"""
    <div class="hero"><div class="eyebrow">E-commerce analytics · Customer retention</div>
    <h1>Know who is about to leave —<br>before they do.</h1>
    <p>A churn-prediction product built on {t['n']:,} e-commerce customers. Score any customer with the
    Random Forest model, and see which behaviours separate customers who stay from those who leave.</p></div>
    """), unsafe_allow_html=True)
    st.write("")
    c1, c2, _ = st.columns([1, 1, 3])
    c1.button("Predict a customer", type="primary", on_click=go, args=("Predict churn",), key="cta1")
    c2.button("View insights", on_click=go, args=("Insights",), key="cta2")

    st.markdown(kpi_grid([
        ("Customers analysed", f"{t['n']:,}", "after cleaning"),
        ("Overall churn rate", f"{t['avg_churn']:.1f}%", "share of customers who left"),
        ("Model accuracy", f"{metrics['accuracy']*100:.1f}%", "on unseen customers", True),
        ("ROC-AUC", f"{metrics['roc_auc']:.3f}", "ranking quality", True),
    ]), unsafe_allow_html=True)

    st.markdown('<div class="section-title">How it works</div>', unsafe_allow_html=True)
    st.markdown(html("""
    <div class="steps">
    <div class="step"><div class="n">1</div><h4>Clean the data</h4><p>Outliers are flagged and filled with group medians, so extreme records do not distort the model.</p></div>
    <div class="step"><div class="n">2</div><h4>Engineer behaviour</h4><p>Purchase frequency and service-contact rate turn raw counts into comparable behaviour signals.</p></div>
    <div class="step"><div class="n">3</div><h4>Train a Random Forest</h4><p>200 decision trees vote on every customer, after scaling and encoding inside one pipeline.</p></div>
    <div class="step"><div class="n">4</div><h4>Score and act</h4><p>Get a churn probability for any customer and compare their behaviour with those who stayed.</p></div>
    </div>
    """), unsafe_allow_html=True)
    footer()


# ------------------------------------------------------------------------------ Predict
LABELS = {
    "Age": "Age", "Membership_Years": "Membership (years)", "Login_Frequency": "Login frequency",
    "Session_Duration_Avg": "Avg. session duration", "Pages_Per_Session": "Pages per session",
    "Mobile_App_Usage": "Mobile app usage", "Email_Open_Rate": "Email open rate (%)",
    "Social_Media_Engagement_Score": "Social media engagement", "Product_Reviews_Written": "Product reviews written",
    "Total_Purchases": "Total purchases", "Average_Order_Value": "Average order value",
    "Days_Since_Last_Purchase": "Days since last purchase", "Cart_Abandonment_Rate": "Cart abandonment rate (%)",
    "Wishlist_Items": "Wishlist items", "Discount_Usage_Rate": "Discount usage rate (%)",
    "Returns_Rate": "Returns rate (%)", "Payment_Method_Diversity": "Payment methods used",
    "Lifetime_Value": "Lifetime value", "Credit_Balance": "Credit balance",
    "Customer_Service_Calls": "Customer service calls", "Gender": "Gender", "Country": "Country", "City": "City",
}
TABS = {
    "Profile": ["Age", "Gender", "Country", "City", "Membership_Years"],
    "Engagement": ["Login_Frequency", "Session_Duration_Avg", "Pages_Per_Session", "Mobile_App_Usage",
                   "Email_Open_Rate", "Social_Media_Engagement_Score", "Product_Reviews_Written"],
    "Purchasing": ["Total_Purchases", "Average_Order_Value", "Days_Since_Last_Purchase", "Cart_Abandonment_Rate",
                   "Wishlist_Items", "Discount_Usage_Rate", "Returns_Rate", "Payment_Method_Diversity"],
    "Value & support": ["Lifetime_Value", "Credit_Balance", "Customer_Service_Calls"],
}
INT_FIELDS = {"Age", "Login_Frequency", "Wishlist_Items", "Total_Purchases", "Days_Since_Last_Purchase",
              "Customer_Service_Calls", "Product_Reviews_Written", "Payment_Method_Diversity"}
BOX_FIELDS = {"Average_Order_Value": "%.2f", "Lifetime_Value": "%.2f", "Credit_Balance": "%.0f"}  # typed, not slid
CAT_FIELDS = {"Gender", "Country", "City"}
MEDIAN_LABEL = "Median customer"


def key(f: str) -> str:
    return f"in_{f}"


def bounds(f: str):
    r = meta["ranges"][f]
    if f in INT_FIELDS:
        return int(math.floor(r["min"])), int(math.ceil(r["max"]))
    return math.floor(r["min"] * 10) / 10, math.ceil(r["max"] * 10) / 10


def default_values() -> dict:
    df = core.load_customers()
    vals = {f: round(meta["ranges"][f]["median"], 2) for f in meta["raw_features"] if f not in CAT_FIELDS}
    vals["Gender"] = meta["defaults"]["Gender"]
    vals["Country"] = meta["defaults"]["Country"]
    vals["City"] = str(df[df["Country"] == vals["Country"]]["City"].mode().iloc[0])
    return vals


def set_values(vals: dict):
    for f in meta["raw_features"]:
        v = vals[f]
        if f in CAT_FIELDS:
            st.session_state[key(f)] = str(v)
        elif f in INT_FIELDS:
            st.session_state[key(f)] = int(round(v))
        else:
            st.session_state[key(f)] = float(v)


def apply_preset():
    choice = st.session_state["preset"]
    vals = default_values() if choice == MEDIAN_LABEL else meta["examples"][choice]
    set_values(vals)


def number_widget(f: str, container):
    lo, hi = bounds(f)
    label = LABELS[f]
    if f in BOX_FIELDS:
        container.number_input(label, min_value=float(lo), max_value=float(hi), step=1.0,
                               format=BOX_FIELDS[f], key=key(f))
    elif f in INT_FIELDS:
        container.slider(label, min_value=lo, max_value=hi, step=1, key=key(f))
    else:
        container.slider(label, min_value=float(lo), max_value=float(hi), step=0.1, format="%.1f", key=key(f))


def collect_inputs() -> dict:
    cols = {}
    for tab, tab_name in zip(st.tabs(list(TABS)), TABS):
        with tab:
            a, b = st.columns(2, gap="large")
            for i, f in enumerate(TABS[tab_name]):
                box = a if i % 2 == 0 else b
                if f == "Gender":
                    box.selectbox(LABELS[f], meta["categories"]["Gender"], key=key(f))
                elif f == "Country":
                    box.selectbox(LABELS[f], meta["categories"]["Country"], key=key(f))
                elif f == "City":
                    cities = meta["country_cities"][st.session_state[key("Country")]]
                    if st.session_state.get(key("City")) not in cities:
                        st.session_state[key("City")] = cities[0]
                    box.selectbox(LABELS[f], cities, key=key(f))
                else:
                    number_widget(f, box)
    return {f: st.session_state[key(f)] for f in meta["raw_features"]}


def result_card(res: dict, vals: dict) -> str:
    p = res["probability"]
    band, tone = core.risk_band(p)
    color = {"low": P["ok"], "mid": P["gold"], "high": P["churn"]}[tone]
    verdict = "Likely to churn" if res["label"] == 1 else "Likely to stay"
    means = get_tables()["means_by_churn"]
    rows = ""
    for f, label, fmt in [("Login_Frequency", "Login frequency", "{:.0f}"), ("Days_Since_Last_Purchase", "Days since purchase", "{:.0f}"),
                          ("Customer_Service_Calls", "Service calls", "{:.1f}"), ("Cart_Abandonment_Rate", "Cart abandonment %", "{:.0f}"),
                          ("Email_Open_Rate", "Email open rate %", "{:.0f}")]:
        rows += (f'<tr><td>{label}</td><td class="you">{fmt.format(vals[f])}</td>'
                 f'<td>{fmt.format(means.loc[0, f])}</td><td>{fmt.format(means.loc[1, f])}</td></tr>')
    return html(f"""
    <div class="result"><div class="eyebrow">Churn prediction</div>
    <div class="ring" style="background:conic-gradient({color} 0 {p*100:.1f}%, rgba(255,255,255,.08) 0)">
    <div class="ring-in"><b>{p*100:.0f}%</b><small>churn probability</small></div></div>
    <span class="badge {tone}">{band}</span>
    <div class="verdict">{verdict}</div>
    <div class="verdict-sub">Model decision at the notebook's 50% threshold.</div>
    <table class="cmp"><tr><th>Behaviour</th><th>This customer</th><th>Stayed</th><th>Left</th></tr>{rows}</table></div>
    """)


def page_predict():
    st.markdown(page_title("Prediction", "Predict customer churn",
                           "Describe a customer. The Random Forest from the notebook scores them instantly."),
                unsafe_allow_html=True)
    if key("Age") not in st.session_state:
        set_values(default_values())
    left, right = st.columns([1.6, 1], gap="large")
    with left:
        st.selectbox("Start from", [MEDIAN_LABEL] + list(meta["examples"]), key="preset", on_change=apply_preset)
        vals = collect_inputs()
        st.markdown(html("""<div class="note"><b>How inputs are used.</b> Values go to the model exactly as entered; the two engineered
        features (purchase frequency and service-contact rate) are computed with the notebook's formulas. Slider ranges are the ranges
        seen in the cleaned training data.</div>"""), unsafe_allow_html=True)
    res = core.predict_customer(vals)
    with right:
        st.markdown(result_card(res, vals), unsafe_allow_html=True)
    footer()


# ------------------------------------------------------------------------------ Insights
def page_insights():
    t, img = get_tables(), insight_images()
    st.markdown(page_title("Insights", "What separates customers who leave",
                           "Churn rate by behaviour, from the notebook's cleaned dataset."), unsafe_allow_html=True)
    st.markdown(kpi_grid([
        ("Customers", f"{t['n']:,}", ""), ("Churn rate", f"{t['avg_churn']:.1f}%", "", True),
        ("Avg. lifetime value", f"{t['avg_ltv']:,.0f}", ""),
        ("Highest-risk band", f"{max(t['cart']['rates']):.0f}%", "cart abandonment above 85%"),
    ]), unsafe_allow_html=True)
    st.write("")
    a, b = st.columns(2, gap="medium")
    a.markdown(chart_panel("Cart abandonment", "Churn rate by abandonment band (%). The strongest single pattern.", img["cart"]), unsafe_allow_html=True)
    b.markdown(chart_panel("Customer service calls", "Churn rate by number of calls. Risk climbs after about 4 calls.", img["calls"]), unsafe_allow_html=True)
    st.write("")
    c, d = st.columns(2, gap="medium")
    c.markdown(chart_panel("Age group", "Teen ≤17 · Young adult 18–25 · Adult 26–35 · Middle aged 36–50 · Older adult 51+. Teen group is small.", img["age"]), unsafe_allow_html=True)
    d.markdown(chart_panel("Behaviour gap", "How customers who left differ from those who stayed (average, % difference).", img["gap"]), unsafe_allow_html=True)
    footer()


# ------------------------------------------------------------------------------ Model
def page_model():
    img = model_images()
    st.markdown(page_title("Model", "Random Forest performance",
                           f"Evaluated on {metrics['n_test']:,} customers the model never saw during training."),
                unsafe_allow_html=True)
    st.markdown(kpi_grid([
        ("Accuracy", f"{metrics['accuracy']*100:.1f}%", ""),
        ("Precision (churn)", f"{report1['precision']*100:.1f}%", "of flagged customers who left"),
        ("Recall (churn)", f"{report1['recall']*100:.1f}%", "of leavers the model catches", True),
        ("F1 (churn)", f"{report1['f1-score']:.3f}", ""),
        ("ROC-AUC", f"{metrics['roc_auc']:.3f}", "", True),
        ("PR-AUC", f"{metrics['pr_auc']:.3f}", ""),
    ], cols=3), unsafe_allow_html=True)
    st.write("")
    a, b = st.columns([1, 1.25], gap="medium")
    a.markdown(chart_panel("Confusion matrix", "Held-out test customers.", img["cm"]), unsafe_allow_html=True)
    b.markdown(chart_panel("What the model relies on", "Top 10 features by importance (one-hot columns grouped back to their feature).", img["imp"]), unsafe_allow_html=True)
    st.markdown('<div class="section-title">How it was built</div>', unsafe_allow_html=True)
    st.markdown(html(f"""
    <div class="note"><b>Data &amp; split.</b> 80/20 train/test split (random_state 42). Outliers (IQR rule) were set to missing and filled with
    group medians; two features were engineered: purchase frequency and service-contact rate.<br><br>
    <b>Pipeline.</b> Median imputation + standard scaling for numbers, most-frequent imputation + one-hot encoding for categories,
    then a Random Forest ({meta['model_params']['n_estimators']} trees, unlimited depth, random_state 42).<br><br>
    <b>Reading the results.</b> At the default 50% threshold the model is precise (about 9 in 10 flagged customers do leave) but misses
    roughly 1 in 4 leavers, so it is best used to prioritise outreach, not as a final verdict.</div>
    """), unsafe_allow_html=True)
    footer()


# ------------------------------------------------------------------------------ main
def main():
    st.session_state.setdefault("page", "Home")
    page = sidebar()
    {"Home": page_home, "Predict churn": page_predict, "Insights": page_insights, "Model": page_model}[page]()


main()
