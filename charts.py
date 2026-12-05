"""
charts.py - compact matplotlib charts in the app's maroon/gold identity.

Charts are rendered to PNG and embedded as data-URIs inside the app's own HTML cards,
so the look is identical on every Streamlit version.
"""
from __future__ import annotations

import base64
import io

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from theme import PALETTE as P  # noqa: E402

TEXT, MUTED, GOLD, CHURN = P["text"], P["muted"], P["gold"], P["churn"]
GRID = "#ffffff18"


def _base(figsize=(6.0, 3.1)):
    fig, ax = plt.subplots(figsize=figsize, dpi=200)
    fig.patch.set_alpha(0)
    ax.set_facecolor("none")
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color("#ffffff30")
    ax.tick_params(colors=MUTED, labelsize=8, length=0)
    ax.yaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    return fig, ax


def _uri(fig) -> str:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", transparent=True, bbox_inches="tight", pad_inches=0.08)
    plt.close(fig)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def pretty(name: str) -> str:
    return name.replace("_", " ").capitalize().replace("Cart abandonment", "Cart abandonment")


def rate_bars(labels, rates_pct, avg_pct, counts=None, xlabel=None) -> str:
    """Vertical bars of churn rate (%) per group with a dashed overall-average line."""
    fig, ax = _base()
    x = np.arange(len(labels))
    colors = [CHURN if r > avg_pct else P["maroon"] for r in rates_pct]
    bars = ax.bar(x, rates_pct, width=0.62, color=colors, zorder=3)
    ax.axhline(avg_pct, color=GOLD, linestyle=(0, (4, 3)), linewidth=1.2, zorder=2)
    for b, r in zip(bars, rates_pct):
        ax.text(b.get_x() + b.get_width() / 2, r + max(rates_pct) * 0.03, f"{r:.0f}%",
                ha="center", va="bottom", color=P["gold_soft"], fontsize=8.5, fontweight="bold", zorder=6,
                bbox=dict(boxstyle="round,pad=0.12", fc="#22101a", ec="none"))
    # legend-style note above the plot (never collides with bars)
    ax.text(0.0, 1.04, "- - -  overall churn rate " + f"{avg_pct:.1f}%", transform=ax.transAxes, ha="left",
            va="bottom", color=GOLD, fontsize=8)
    tick = [f"{l}\nn={c:,}" for l, c in zip(labels, counts)] if counts is not None else labels
    ax.set_xticks(x, tick)
    ax.set_ylim(0, max(rates_pct) * 1.22)
    ax.set_yticks([])
    ax.yaxis.grid(False)
    if xlabel:
        ax.set_xlabel(xlabel, color=MUTED, fontsize=8, labelpad=6)
    return _uri(fig)


def gap_bars(labels, pct_diff) -> str:
    """Diverging horizontal bars: % difference of the churned group vs the retained group."""
    order = np.argsort(pct_diff)
    labels = [labels[i] for i in order]
    vals = np.array(pct_diff)[order]
    fig, ax = _base((5.4, 4.0))
    ax.yaxis.grid(False)
    ax.xaxis.grid(True, color=GRID, linewidth=0.8)
    y = np.arange(len(labels))
    ax.barh(y, vals, color=[CHURN if v > 0 else GOLD for v in vals], height=0.58, zorder=3)
    lim = max(abs(vals)) * 1.28
    ax.set_xlim(-lim, lim)
    for yi, v in zip(y, vals):
        ax.text(v + (lim * 0.025 if v >= 0 else -lim * 0.025), yi, f"{v:+.0f}%", va="center",
                ha="left" if v >= 0 else "right", color=TEXT, fontsize=8, fontweight="bold")
    ax.set_yticks(y, labels)
    ax.tick_params(axis="y", labelsize=8.5, colors=TEXT)
    ax.set_xticks([])
    ax.axvline(0, color="#ffffff55", linewidth=1, zorder=4)
    ax.spines["bottom"].set_visible(False)
    return _uri(fig)


def importance_bars(names, values, top=10) -> str:
    names, values = list(names)[:top][::-1], list(values)[:top][::-1]
    fig, ax = _base((6.0, 3.6))
    ax.yaxis.grid(False)
    y = np.arange(len(names))
    ax.barh(y, [v * 100 for v in values], color=P["maroon"], height=0.62, zorder=3)
    ax.barh(y[-3:], [v * 100 for v in values[-3:]], color=CHURN, height=0.62, zorder=4)
    for yi, v in zip(y, values):
        ax.text(v * 100 + 0.15, yi, f"{v*100:.1f}%", va="center", color=P["gold_soft"], fontsize=8)
    ax.set_yticks(y, [pretty(n) for n in names])
    ax.tick_params(axis="y", labelsize=8.5, colors=TEXT)
    ax.set_xticks([])
    ax.set_xlim(0, max(values) * 100 * 1.18)
    ax.spines["bottom"].set_visible(False)
    return _uri(fig)


def confusion(cm) -> str:
    cm = np.array(cm)
    fig, ax = plt.subplots(figsize=(4.2, 3.4), dpi=200)
    fig.patch.set_alpha(0)
    ax.set_facecolor("none")
    shades = np.array([[P["maroon_deep"], P["churn"]], [P["churn"], P["maroon_deep"]]])
    shades = [[P["maroon_deep"], "#7A1E39"], ["#7A1E39", P["maroon_deep"]]]
    tot = cm.sum(axis=1, keepdims=True)
    for i in range(2):
        for j in range(2):
            correct = i == j
            ax.add_patch(plt.Rectangle((j, 1 - i), 0.96, 0.96, color=GOLD if correct else P["maroon"],
                                       alpha=0.95 if correct else 0.85, zorder=2))
            ax.text(j + 0.48, 1 - i + 0.55, f"{cm[i, j]:,}", ha="center", va="center", fontsize=15,
                    fontweight="bold", color=P["bg"] if correct else TEXT, zorder=3)
            ax.text(j + 0.48, 1 - i + 0.25, f"{cm[i, j] / tot[i, 0] * 100:.0f}% of actual", ha="center",
                    va="center", fontsize=7.5, color=P["bg"] if correct else P["muted"], zorder=3)
    ax.set_xlim(0, 2)
    ax.set_ylim(0, 2)
    ax.set_xticks([0.48, 1.48], ["Predicted\nretained", "Predicted\nchurn"], color=TEXT, fontsize=8.5)
    ax.set_yticks([1.48, 0.48], ["Actually\nretained", "Actually\nchurned"], color=TEXT, fontsize=8.5)
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    return _uri(fig)
