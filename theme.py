"""
theme.py - colour palette, CSS and small HTML helpers.

Visual identity: the maroon / gold language of the E-commerce Power BI dashboard.
Maroon = surfaces and the Churn series, gold = highlights and interactive accents.
Change the palette in one place (PALETTE) and every page follows.
"""
from __future__ import annotations

PALETTE = {
    "bg": "#1A0911",          # page background (very dark maroon)
    "surface": "#2B0F1B",     # sidebar / ring centre
    "maroon": "#8E2443",      # primary Churn theme colour
    "maroon_deep": "#5A1429",
    "churn": "#C4405F",       # bright maroon for the Churn series on dark backgrounds
    "gold": "#D4AF5F",        # accent / retained series
    "gold_soft": "#EBD59A",
    "text": "#F6EDE4",
    "muted": "#C2AAA6",
    "ok": "#8DB596",          # low-risk sage
    "line": "rgba(212,175,95,0.22)",
}
P = PALETTE


def html(s: str) -> str:
    """Strip indentation/blank lines so Markdown never turns HTML into a code block."""
    return "\n".join(line.strip() for line in s.strip().splitlines() if line.strip())


CSS = html(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"], .stApp {{ font-family: 'Inter', 'Segoe UI', system-ui, sans-serif; }}
.stApp {{ background: radial-gradient(1200px 600px at 85% -10%, {P['maroon_deep']}55 0%, transparent 60%), {P['bg']}; }}
#MainMenu, footer {{ visibility: hidden; }}
header[data-testid="stHeader"] {{ background: transparent; }}
.block-container {{ padding-top: 2.2rem; padding-bottom: 3rem; max-width: 1180px; }}

/* ---------- sidebar ---------- */
[data-testid="stSidebar"] {{ background: linear-gradient(180deg, {P['surface']} 0%, {P['bg']} 100%); border-right: 1px solid {P['line']}; }}
.brand {{ display:flex; align-items:center; gap:.7rem; padding:.2rem 0 1.1rem; }}
.brand .logo {{ width:38px; height:38px; border-radius:11px; background:linear-gradient(135deg,{P['maroon']},{P['churn']}); display:grid; place-items:center; color:{P['gold_soft']}; font-weight:800; letter-spacing:.02em; box-shadow:0 6px 18px {P['maroon']}66; }}
.brand .name {{ font-weight:700; color:{P['text']}; line-height:1.1; }}
.brand .name small {{ display:block; font-weight:500; color:{P['muted']}; font-size:.72rem; letter-spacing:.06em; text-transform:uppercase; margin-top:.15rem; }}
[data-testid="stSidebar"] label[data-baseweb="radio"] > div:first-child {{ display:none; }}
[data-testid="stSidebar"] div[role="radiogroup"] {{ gap:.35rem; }}
[data-testid="stSidebar"] div[role="radiogroup"] > label {{ background:transparent; border:1px solid transparent; border-radius:12px; padding:.6rem .85rem; width:100%; transition:all .15s ease; }}
[data-testid="stSidebar"] div[role="radiogroup"] > label:hover {{ background:rgba(255,255,255,.05); }}
[data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked) {{ background:linear-gradient(90deg,{P['gold']}26,transparent); border-color:{P['line']}; box-shadow: inset 3px 0 0 {P['gold']}; }}
[data-testid="stSidebar"] div[role="radiogroup"] p {{ font-weight:600; color:{P['text']}; }}
.side-note {{ color:{P['muted']}; font-size:.78rem; line-height:1.5; border-top:1px solid {P['line']}; padding-top:.9rem; margin-top:1.2rem; }}

/* ---------- hero ---------- */
.hero {{ position:relative; overflow:hidden; border-radius:22px; padding:2.6rem 2.6rem 2.4rem; border:1px solid {P['line']};
  background: radial-gradient(600px 260px at 100% 0%, {P['gold']}30, transparent 65%), linear-gradient(135deg, {P['maroon']} 0%, {P['maroon_deep']} 55%, {P['bg']} 120%); box-shadow:0 24px 60px rgba(0,0,0,.35); }}
.eyebrow {{ color:{P['gold']}; font-size:.74rem; font-weight:700; letter-spacing:.16em; text-transform:uppercase; }}
.hero h1 {{ color:{P['text']}; font-size:2.55rem; line-height:1.1; font-weight:800; margin:.55rem 0 .8rem; letter-spacing:-.02em; padding:0; }}
.hero p {{ color:#EBD8D2; font-size:1.05rem; line-height:1.65; max-width:640px; margin:0; }}
.page-title {{ margin:.2rem 0 1.2rem; }}
.page-title h2 {{ color:{P['text']}; font-weight:800; font-size:1.85rem; letter-spacing:-.02em; margin:.3rem 0 .35rem; padding:0; }}
.page-title p {{ color:{P['muted']}; margin:0; font-size:.98rem; }}

/* ---------- KPI cards ---------- */
.kpi-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(190px,1fr)); gap:1rem; margin:1.4rem 0 .4rem; }}
.kpi {{ background:linear-gradient(160deg,rgba(255,255,255,.07),rgba(255,255,255,.025)); border:1px solid {P['line']}; border-radius:16px; padding:1.05rem 1.2rem; backdrop-filter:blur(6px); }}
.kpi .label {{ color:{P['muted']}; font-size:.74rem; font-weight:600; letter-spacing:.08em; text-transform:uppercase; }}
.kpi .value {{ color:{P['text']}; font-size:1.95rem; font-weight:800; letter-spacing:-.02em; margin-top:.25rem; }}
.kpi .value.gold {{ color:{P['gold_soft']}; }}
.kpi .sub {{ color:{P['muted']}; font-size:.78rem; margin-top:.15rem; }}

/* ---------- panels ---------- */
.section-title {{ color:{P['text']}; font-weight:700; font-size:1.15rem; margin:2rem 0 .8rem; display:flex; align-items:center; gap:.6rem; }}
.section-title::before {{ content:""; width:4px; height:1.05rem; border-radius:3px; background:{P['gold']}; display:inline-block; }}
.panel {{ background:linear-gradient(160deg,rgba(255,255,255,.06),rgba(255,255,255,.02)); border:1px solid {P['line']}; border-radius:18px; padding:1.1rem 1.25rem 1rem; height:100%; }}
.panel h4 {{ color:{P['text']}; font-size:.98rem; font-weight:700; margin:0 0 .25rem; padding:0; }}
.panel .cap {{ color:{P['muted']}; font-size:.8rem; margin:0 0 .6rem; line-height:1.45; }}
.panel img {{ width:100%; display:block; border-radius:8px; }}
.steps {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(200px,1fr)); gap:1rem; }}
.step {{ background:rgba(255,255,255,.04); border:1px solid {P['line']}; border-radius:16px; padding:1.1rem 1.2rem; }}
.step .n {{ width:28px; height:28px; border-radius:50%; background:{P['gold']}; color:{P['bg']}; font-weight:800; display:grid; place-items:center; font-size:.85rem; margin-bottom:.7rem; }}
.step h4 {{ color:{P['text']}; margin:0 0 .3rem; font-size:.98rem; font-weight:700; padding:0; }}
.step p {{ color:{P['muted']}; margin:0; font-size:.84rem; line-height:1.55; }}

/* ---------- prediction result ---------- */
.result {{ background:linear-gradient(160deg,rgba(255,255,255,.08),rgba(255,255,255,.02)); border:1px solid {P['line']}; border-radius:22px; padding:1.5rem 1.4rem 1.3rem; box-shadow:0 18px 50px rgba(0,0,0,.3); }}
.result .eyebrow {{ text-align:center; }}
.ring {{ width:178px; height:178px; border-radius:50%; display:grid; place-items:center; margin:1rem auto .9rem; }}
.ring-in {{ width:142px; height:142px; border-radius:50%; background:{P['surface']}; display:grid; place-content:center; text-align:center; }}
.ring-in b {{ font-size:2.35rem; font-weight:800; color:{P['text']}; letter-spacing:-.03em; line-height:1; }}
.ring-in small {{ color:{P['muted']}; font-size:.68rem; letter-spacing:.08em; text-transform:uppercase; margin-top:.35rem; }}
.badge {{ display:block; width:max-content; margin:0 auto; padding:.38rem .95rem; border-radius:999px; font-weight:700; font-size:.86rem; }}
.badge.low {{ background:{P['ok']}22; color:{P['ok']}; border:1px solid {P['ok']}66; }}
.badge.mid {{ background:{P['gold']}22; color:{P['gold_soft']}; border:1px solid {P['gold']}77; }}
.badge.high {{ background:{P['churn']}26; color:#F4A6B8; border:1px solid {P['churn']}88; }}
.verdict {{ text-align:center; color:{P['text']}; font-weight:600; margin:.9rem 0 .2rem; }}
.verdict-sub {{ text-align:center; color:{P['muted']}; font-size:.82rem; line-height:1.5; }}
.cmp {{ width:100%; border-collapse:collapse; margin-top:1.1rem; font-size:.82rem; }}
.cmp th {{ text-align:right; color:{P['muted']}; font-weight:600; font-size:.68rem; letter-spacing:.07em; text-transform:uppercase; padding:.3rem .2rem; border-bottom:1px solid {P['line']}; }}
.cmp th:first-child, .cmp td:first-child {{ text-align:left; }}
.cmp td {{ text-align:right; color:{P['text']}; padding:.5rem .2rem; border-bottom:1px solid rgba(255,255,255,.05); }}
.cmp td:first-child {{ color:{P['muted']}; }}
.cmp td.you {{ color:{P['gold_soft']}; font-weight:700; }}

/* ---------- misc ---------- */
.note {{ background:rgba(255,255,255,.04); border-left:3px solid {P['gold']}; border-radius:10px; padding:.85rem 1rem; color:{P['muted']}; font-size:.86rem; line-height:1.6; }}
.note b {{ color:{P['text']}; }}
.footer {{ margin-top:3rem; padding-top:1.1rem; border-top:1px solid {P['line']}; color:{P['muted']}; font-size:.82rem; display:flex; justify-content:space-between; flex-wrap:wrap; gap:.6rem; }}
.footer a {{ color:{P['gold']}; text-decoration:none; font-weight:600; }}
button[role="tab"] {{ font-weight:600; }}
div.stButton > button, div[data-testid="stFormSubmitButton"] > button {{ border-radius:12px; font-weight:700; border:1px solid {P['line']}; }}
div.stButton > button[kind="primary"] {{ background:linear-gradient(135deg,{P['gold']},#B8903F); color:{P['bg']}; border:none; }}
</style>
""")


def kpi(label: str, value: str, sub: str = "", gold: bool = False) -> str:
    cls = "value gold" if gold else "value"
    sub_html = f'<div class="sub">{sub}</div>' if sub else ""
    return f'<div class="kpi"><div class="label">{label}</div><div class="{cls}">{value}</div>{sub_html}</div>'


def kpi_grid(items: list[tuple], cols: int | None = None) -> str:
    style = f' style="grid-template-columns:repeat({cols},1fr)"' if cols else ""
    return f'<div class="kpi-grid"{style}>' + "".join(kpi(*i) for i in items) + "</div>"


def page_title(eyebrow: str, title: str, subtitle: str) -> str:
    return html(f'<div class="page-title"><div class="eyebrow">{eyebrow}</div><h2>{title}</h2><p>{subtitle}</p></div>')


def chart_panel(title: str, caption: str, img_uri: str) -> str:
    return html(f'<div class="panel"><h4>{title}</h4><p class="cap">{caption}</p><img src="{img_uri}" alt="{title}"/></div>')
