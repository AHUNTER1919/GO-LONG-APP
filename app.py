"""
ACCT 3343 · Go Long!
Value screening of US-listed Consumer Discretionary and Consumer Staples companies.
By Ava Hunter · Saint Mary's University

Pages
  Pre-Game Brief   daily news, market scoreboard, discretionary vs staples, the philosophy
  Draft Board      the value screen: Forensic accounting -> Valuation -> Quality -> Signals
  Game Film        backtest: monthly or quarterly rebalanced version of the screen, point-in-time
  Stat Sheet       histograms of monthly returns with a normal curve, mean / skew / kurtosis by group
  Playbook         every formula, assumption and limitation
"""
import datetime as dt
import email.utils
import html
import math
import os
import re
import urllib.request
import xml.etree.ElementTree as ET
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

st.set_page_config(page_title="Go Long! · Value Investing", page_icon="🏈", layout="wide")

# --------------------------------------------------------------------------------------
# My 60 Second Pitch company can never be recommended. EOG Resources is an energy company,
# so it isn't in these sectors anyway, but it is removed here as a safeguard.
EXCLUDE = ["EOG"]
BENCHMARKS = {"XLY": "Consumer Discretionary ETF (XLY)", "XLP": "Consumer Staples ETF (XLP)",
              "SPY": "S&P 500 ETF (SPY)"}
# --------------------------------------------------------------------------------------

# ======================================================================================
# 0 · LOOK AND FEEL  (Saint Mary's burgundy + football brown and turf green)
# ======================================================================================
BURG, BURG_2, ROSE = "#7A1F35", "#A4485E", "#F6ECEE"
INK, GREY, LINE = "#2B1A1F", "#8A8086", "#E7DCDF"
GREEN, BROWN, TAN, SLATE = "#2E6B3F", "#7B4A2A", "#C8A27A", "#5B6770"
POS, GOLD = GREEN, BROWN          # older names used below
TZ = ZoneInfo("America/Halifax")
SUN, NAVY = "#F2C230", "#1F2F6B"   # from the Go Long! artwork
HERO = "go_long.jpg"               # the Go Long! illustration (upload it to GitHub next to app.py)

# A simple football drawn in SVG (leather body, white stripes and laces)
FOOTBALL = """<svg viewBox="0 0 120 72" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
<ellipse cx="60" cy="36" rx="56" ry="31" fill="#7B4A2A" stroke="#4E2E19" stroke-width="3"/>
<path d="M20 18 Q30 36 20 54" stroke="#F4EDE4" stroke-width="4" fill="none" stroke-linecap="round"/>
<path d="M100 18 Q90 36 100 54" stroke="#F4EDE4" stroke-width="4" fill="none" stroke-linecap="round"/>
<line x1="40" y1="36" x2="80" y2="36" stroke="#F4EDE4" stroke-width="3.5" stroke-linecap="round"/>
<g stroke="#F4EDE4" stroke-width="3" stroke-linecap="round">
<line x1="45" y1="30" x2="45" y2="42"/><line x1="52.5" y1="30" x2="52.5" y2="42"/><line x1="60" y1="30" x2="60" y2="42"/>
<line x1="67.5" y1="30" x2="67.5" y2="42"/><line x1="75" y1="30" x2="75" y2="42"/></g></svg>"""

st.markdown(f"""
<style>
  .block-container {{ padding-top: 1.6rem; max-width: 1280px; }}
  h1, h2, h3 {{ color: {INK}; letter-spacing: -0.01em; }}
  h3 {{ border-left: 5px solid {GREEN}; padding-left: 10px; }}
  .banner {{ background: repeating-linear-gradient(90deg, transparent 0 88px, rgba(255,255,255,.07) 88px 90px), {BURG};
             color: #fff; padding: 22px 28px; border-radius: 12px; margin-bottom: 18px;
             border-bottom: 7px solid {GREEN}; display: flex; align-items: center; justify-content: space-between; }}
  .banner h1 {{ color: #fff; margin: 0; font-size: 1.95rem; }}
  .banner .kick {{ color: {TAN}; font-weight: 700; letter-spacing: .12em; font-size: .75rem; text-transform: uppercase; }}
  .banner p {{ color: #F3DDE2; margin: 6px 0 0 0; font-size: 0.95rem; }}
  .banner svg {{ width: 118px; transform: rotate(-20deg); filter: drop-shadow(0 4px 6px rgba(0,0,0,.25)); flex-shrink: 0; }}
  .kpi {{ border: 1px solid {LINE}; border-top: 4px solid {GREEN}; border-radius: 10px; padding: 12px 16px; background: #fff; }}
  .kpi .v {{ font-size: 1.55rem; font-weight: 700; color: {BURG}; line-height: 1.2; }}
  .kpi .v.up {{ color: {GREEN}; }} .kpi .v.down {{ color: {BURG}; }}
  .kpi .l {{ font-size: 0.78rem; color: {GREY}; text-transform: uppercase; letter-spacing: 0.04em; }}
  .explain {{ background: #F8F4EE; border-left: 4px solid {BROWN}; border-radius: 6px; padding: 9px 14px;
              color: {INK}; font-size: 0.88rem; margin: -4px 0 14px 0; line-height: 1.45; }}
  .explain b {{ color: {BROWN}; }}
  .note {{ background: {ROSE}; border-left: 4px solid {BURG}; padding: 12px 16px; border-radius: 6px;
           color: {INK}; font-size: 0.93rem; }}
  .lead {{ border: 1px solid {LINE}; border-radius: 12px; padding: 16px 18px; height: 100%; background: #fff;
           border-top: 5px solid {BURG}; }}
  .lead .tag {{ color: {GREEN}; font-weight: 700; font-size: .72rem; letter-spacing: .08em; text-transform: uppercase; }}
  .lead a {{ display: block; color: {INK}; text-decoration: none; font-weight: 700; font-size: 1.08rem;
             line-height: 1.3; margin: 6px 0; }}
  .lead a:hover, .news-i a:hover {{ color: {BURG}; }}
  .lead .s, .news-i .s {{ color: #4A3F43; font-size: .85rem; line-height: 1.4; }}
  .news-h {{ display: flex; justify-content: space-between; align-items: baseline; border-bottom: 3px solid {BURG};
             padding-bottom: 6px; margin: 10px 0 4px 0; }}
  .news-h span {{ color: {BURG}; font-weight: 800; text-transform: uppercase; font-size: 0.9rem; letter-spacing: .06em; }}
  .news-h em {{ color: {GREY}; font-style: normal; font-size: .75rem; }}
  .news-i {{ padding: 10px 0; border-bottom: 1px solid {LINE}; }}
  .news-i a {{ color: {INK}; text-decoration: none; font-weight: 650; font-size: 0.97rem; line-height: 1.3; }}
  .news-m {{ color: {GREY}; font-size: 0.75rem; margin-top: 3px; }}
  .team {{ border: 1px solid {LINE}; border-radius: 12px; padding: 16px 18px; height: 100%; }}
  .team.off {{ border-top: 5px solid {BURG}; }} .team.def {{ border-top: 5px solid {GREEN}; }}
  .team h4 {{ margin: 0 0 2px 0; }} .team .pos {{ color: {BROWN}; font-weight: 700; font-size: .78rem;
              text-transform: uppercase; letter-spacing: .08em; }}
  .team p, .team li {{ font-size: .9rem; color: {INK}; line-height: 1.45; }}
  .step {{ display: inline-block; background: {BURG}; color: #fff; border-radius: 50%; width: 1.6rem;
           height: 1.6rem; text-align: center; line-height: 1.6rem; font-weight: 700; margin-right: 8px; }}
  [data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3 {{ color: {BURG}; border: none; padding-left: 0; }}
  [data-testid="stImage"] img {{ border-radius: 14px; }}
  .hero-k {{ color: {GREEN}; font-weight: 700; letter-spacing: .12em; font-size: .75rem; text-transform: uppercase; }}
  .hero-t {{ font-size: 2.6rem; font-weight: 800; color: {BURG}; line-height: 1.05; margin: 6px 0 4px 0; }}
  .hero-t span {{ background: linear-gradient(transparent 62%, {SUN} 62%, {SUN} 88%, transparent 88%); padding: 0 4px; }}
  .hero-d {{ color: {GREY}; font-size: .95rem; margin-bottom: 12px; }}
  .hero-p {{ font-size: 1rem; line-height: 1.55; color: {INK}; }}
  .plays {{ display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-top: 14px; }}
  .play {{ border: 1px solid {LINE}; border-left: 5px solid {SUN}; border-radius: 10px; padding: 10px 12px; }}
  .play b {{ color: {BURG}; }} .play div {{ font-size: .85rem; color: #4A3F43; margin-top: 2px; }}
  .side-logo {{ display: flex; align-items: center; gap: 10px; }}
  .side-logo svg {{ width: 46px; transform: rotate(-20deg); }}
  .side-logo b {{ color: {BURG}; font-size: 1.45rem; }}
</style>""", unsafe_allow_html=True)


def banner(title, sub, kick="ACCT 3343 · Saint Mary's University"):
    st.markdown(f'<div class="banner"><div><div class="kick">{kick}</div><h1>{title}</h1><p>{sub}</p></div>'
                f'{FOOTBALL}</div>', unsafe_allow_html=True)


def kpis(items):
    """items: (label, value) or (label, value, 'up'/'down') for green/burgundy numbers."""
    cols = st.columns(len(items))
    for c, it in zip(cols, items):
        label, value, cls = (it + ("",))[:3]
        c.markdown(f'<div class="kpi"><div class="v {cls}">{value}</div><div class="l">{label}</div></div>',
                   unsafe_allow_html=True)


def explain(text, where=None):
    """Plain-English box under a chart: what the visual is showing."""
    (where or st).markdown(f'<div class="explain"><b>What this shows:</b> {text}</div>', unsafe_allow_html=True)


def style(fig, height=380, legend=True):
    """One chart style for the whole app: white, thin grid, burgundy first, then turf green and leather brown."""
    fig.update_layout(template="plotly_white", height=height, margin=dict(l=10, r=10, t=50, b=20),
                      font=dict(family="Arial", color=INK, size=13), title_font=dict(size=15),
                      colorway=[BURG, GREEN, BROWN, SLATE, TAN], showlegend=legend,
                      legend=dict(orientation="h", yanchor="top", y=-0.24, xanchor="left", x=0, title=None),
                      hoverlabel=dict(bgcolor="white", font_size=12))
    fig.update_xaxes(gridcolor="#F1ECEE", zeroline=False)
    fig.update_yaxes(gridcolor="#F1ECEE", zeroline=False)
    return fig


def pct(v, d=1):
    return "—" if v is None or pd.isna(v) else f"{v * 100:.{d}f}%"


def updown(v):
    return "" if v is None or pd.isna(v) else ("up" if v >= 0 else "down")


# ======================================================================================
# 1 · DATA AND MEASURES
# Missing inputs give a missing measure: no statement line is filled with zero, except
# minority interest and preferred stock, which Yahoo leaves out when a company has none.
# ======================================================================================
def safe_div(a, b):
    """a / b, but missing when b is missing or zero."""
    return a / b.where(b != 0)


def norm_cdf(x):
    return x.apply(lambda v: 0.5 * (1 + math.erf(v / math.sqrt(2))) if pd.notna(v) else np.nan)


def add_measures(f):
    """Firm-year measures that don't depend on the stock price (calculated once)."""
    f = f.sort_values(["ticker", "fiscal_year_end"]).copy()
    f["gp"] = f["gross_profit"].fillna(f["revenue"] - f["cogs"])
    f["fcf"] = f["free_cash_flow"].fillna(f["operating_cash_flow"] - f["capex"].abs())

    # prior fiscal year, only if it really is about one year earlier
    g = f.groupby("ticker")
    gap = (f["fiscal_year_end"] - g["fiscal_year_end"].shift(1)).dt.days
    ok = gap.between(300, 430)
    for c in ["total_assets", "current_assets", "net_ppe", "receivables", "revenue", "gp", "sga",
              "depreciation", "current_liabilities", "long_term_debt", "shares"]:
        f[c + "_lag"] = g[c].shift(1).where(ok)

    ta = f["total_assets"].where(f["total_assets"] > 0)
    ta_l = f["total_assets_lag"].where(f["total_assets_lag"] > 0)

    # Quality / earnings-quality measures
    f["STA"] = safe_div(f["net_income"] - f["operating_cash_flow"], ta)          # scaled total accruals
    mi, ps = f["minority_interest"].fillna(0), f["preferred_stock"].fillna(0)
    op_assets = f["total_assets"] - f["cash_sti"]
    op_liabs = f["total_assets"] - f["total_debt"] - mi - ps - f["common_equity"]
    f["SNOA"] = safe_div(op_assets - op_liabs, ta_l)                              # scaled net operating assets
    f["GPA"] = safe_div(f["gp"], ta)                                              # gross profitability
    f["ROA"] = safe_div(f["net_income"], ta)                                      # return on assets

    # Beneish M-score (8 variables) and PMAN
    rev, rev_l = f["revenue"], f["revenue_lag"]
    dsri = safe_div(safe_div(f["receivables"], rev), safe_div(f["receivables_lag"], rev_l))
    gmi = safe_div(safe_div(f["gp_lag"], rev_l), safe_div(f["gp"], rev))
    aqi = safe_div(1 - safe_div(f["current_assets"] + f["net_ppe"], ta),
                   1 - safe_div(f["current_assets_lag"] + f["net_ppe_lag"], ta_l))
    sgi = safe_div(rev, rev_l)
    depi = safe_div(safe_div(f["depreciation_lag"], f["depreciation_lag"] + f["net_ppe_lag"]),
                    safe_div(f["depreciation"], f["depreciation"] + f["net_ppe"]))
    sgai = safe_div(safe_div(f["sga"], rev), safe_div(f["sga_lag"], rev_l))
    lvgi = safe_div(safe_div(f["current_liabilities"] + f["long_term_debt"], ta),
                    safe_div(f["current_liabilities_lag"] + f["long_term_debt_lag"], ta_l))
    tata = safe_div(f["net_income"] - f["operating_cash_flow"], ta)
    f["M_score"] = (-4.84 + 0.920 * dsri + 0.528 * gmi + 0.404 * aqi + 0.892 * sgi + 0.115 * depi
                    - 0.172 * sgai + 4.679 * tata - 0.327 * lvgi)
    f["PMAN"] = norm_cdf(f["M_score"])

    # Altman Z without the market-value term (added on each date, once the price is known)
    wc = f["current_assets"] - f["current_liabilities"]
    f["z_base"] = (1.2 * safe_div(wc, ta) + 1.4 * safe_div(f["retained_earnings"], ta)
                   + 3.3 * safe_div(f["ebit"], ta) + 1.0 * safe_div(rev, ta))

    # Share actions: % change in shares outstanding (negative = net buyback)
    f["share_change"] = safe_div(f["shares"], f["shares_lag"]) - 1
    return f


@st.cache_data
def load_data():
    comp = pd.read_csv("companies.csv")
    comp = comp[~comp["ticker"].isin(EXCLUDE)].drop_duplicates("ticker").copy()
    comp["industry"] = comp["industry"].fillna("Unclassified")
    comp["sector"] = comp["sector"].replace({"Consumer Cyclical": "Discretionary",
                                             "Consumer Defensive": "Staples"}).fillna("Unclassified")
    comp["usd"] = comp["financial_currency"].fillna("USD").eq("USD")
    for c in ["short_pct_float", "insider_net_pct_6m", "insider_buys_6m", "insider_sells_6m", "activist_13d_24m"]:
        if c not in comp:
            comp[c] = np.nan

    fund = pd.read_csv("fundamentals.csv", parse_dates=["fiscal_year_end"])
    fund = add_measures(fund[fund["ticker"].isin(comp["ticker"])])

    def month_end(p):
        p.index = pd.to_datetime(p.index).to_period("M").to_timestamp(how="end").normalize()
        return p[~p.index.duplicated()].sort_index()

    adj = month_end(pd.read_csv("prices_adj.csv", index_col=0))
    close = month_end(pd.read_csv("prices_close.csv", index_col=0))
    rets = adj.pct_change(fill_method=None)
    return comp, fund, close, rets


def add_price_measures(cs, mcap):
    """Valuation and Altman Z need a market cap, so they are added for a specific date."""
    cs = cs.copy()
    cs["mcap"] = mcap
    book = cs["common_equity"].where(cs["common_equity"] > 0)        # negative book: B/M left missing
    ev = cs["mcap"] + cs["total_debt"] - cs["cash_sti"]               # enterprise value
    ev = ev.where(ev > 0)
    usd = cs["usd"]                                                    # price and statements in one currency
    cs["BM"] = safe_div(book, cs["mcap"]).where(usd)
    cs["EY"] = safe_div(cs["ebit"], ev).where(usd)                     # earnings yield, EBIT / EV
    cs["FCFY"] = safe_div(cs["fcf"], ev).where(usd)                    # free cash flow yield, FCF / EV
    cs["Altman_Z"] = (cs["z_base"] + 0.6 * safe_div(cs["mcap"], cs["total_liabilities"])).where(usd)
    return cs


def latest_statements(fund, comp, asof=None, lag_months=4, max_age_months=18):
    """Most recent annual statements per company that were public at `asof` (point-in-time)."""
    f = fund
    if asof is not None:
        avail = f["fiscal_year_end"] + pd.DateOffset(months=lag_months)
        f = f[(avail <= asof) & (avail > asof - pd.DateOffset(months=max_age_months))]
    cs = f.sort_values("fiscal_year_end").groupby("ticker").tail(1).set_index("ticker")
    meta = comp.set_index("ticker")[["name", "sector", "industry", "usd", "market_cap", "shares_outstanding",
                                     "short_pct_float", "insider_net_pct_6m", "insider_buys_6m",
                                     "insider_sells_6m", "activist_13d_24m"]]
    return cs.join(meta, how="inner")


def prank(s, higher_is_better=True):
    """Percentile rank 0–100 inside the current group; missing stays missing."""
    return (s if higher_is_better else -s).rank(pct=True) * 100


def mean_if(df, min_n):
    """Average of the available percentiles, only if at least `min_n` are available."""
    return df.mean(axis=1).where(df.notna().sum(axis=1) >= min_n)


def run_screen(cs, p, live_signals=True):
    """The four-step pipeline. Returns the table at each step and the final ranking."""
    d = cs.copy()
    steps = {"Universe": len(d)}

    # ---- Step 1 · Forensic accounting: remove red flags --------------------------------
    d["STA_pct"] = prank(d["STA"])
    d["SNOA_pct"] = prank(d["SNOA"])
    d["flag_Beneish"] = (d["M_score"] > p["m_cut"]) if p["use_m"] else False
    d["flag_AltmanZ"] = (d["Altman_Z"] < p["z_cut"]) if p["use_z"] else False
    d["flag_STA"] = (d["STA_pct"] > p["sta_cut"]) if p["use_sta"] else False
    d["flag_SNOA"] = (d["SNOA_pct"] > p["snoa_cut"]) if p["use_snoa"] else False
    flags = ["flag_Beneish", "flag_AltmanZ", "flag_STA", "flag_SNOA"]
    d["red_flags"] = d[flags].sum(axis=1)                # a missing measure never raises a flag
    s1 = d[d["red_flags"] <= p["max_flags"]].copy()
    steps["1 · Forensic"] = len(s1)

    # ---- Step 2 · Valuation: keep the cheapest X% --------------------------------------
    for m in ["BM", "EY", "FCFY"]:
        s1[m + "_pct"] = prank(s1[m])
    s1["value_score"] = mean_if(s1[["BM_pct", "EY_pct", "FCFY_pct"]], 2)
    keep = s1["value_score"].rank(pct=True) * 100 > 100 - p["value_keep"]
    s2 = s1[keep].copy()
    steps["2 · Valuation"] = len(s2)

    # ---- Step 3 · Quality: rank the cheap survivors on quality -------------------------
    s2["GPA_pct"] = prank(s2["GPA"])
    s2["ROA_pct"] = prank(s2["ROA"])
    s2["lowSTA_pct"] = prank(s2["STA"], higher_is_better=False)
    s2["lowSNOA_pct"] = prank(s2["SNOA"], higher_is_better=False)
    s2["quality_score"] = mean_if(s2[["GPA_pct", "ROA_pct", "lowSTA_pct", "lowSNOA_pct"]], 2)
    s3 = s2[s2["quality_score"] >= p["q_min"]].copy()
    steps["3 · Quality"] = len(s3)

    # ---- Step 4 · Signals ---------------------------------------------------------------
    s3["buyback_pct"] = prank(-s3["share_change"])                     # shrinking share count = good
    sig = ["buyback_pct"]
    if live_signals:
        s3["insider_pct"] = prank(s3["insider_net_pct_6m"])            # net insider buying = good
        s3["activist_pct"] = np.where(s3["activist_13d_24m"].isna(), np.nan,
                                      np.where(s3["activist_13d_24m"] > 0, 100.0, 50.0))
        s3["short_pct"] = prank(s3["short_pct_float"], higher_is_better=False)   # low short interest = good
        sig += ["insider_pct", "activist_pct", "short_pct"]
    s3["signal_score"] = mean_if(s3[sig], 1)

    # weighted final score; a missing component drops out of the weighting
    w = pd.Series({"value_score": p["w_value"], "quality_score": p["w_quality"], "signal_score": p["w_signal"]})
    parts = s3[w.index]
    wsum = parts.notna().mul(w, axis=1).sum(axis=1)
    s3["final_score"] = parts.mul(w, axis=1).sum(axis=1).where(wsum > 0) / wsum.where(wsum > 0)
    s3 = s3.sort_values("final_score", ascending=False)
    picks = s3.head(p["top_n"])
    steps["4 · Portfolio"] = len(picks)
    return {"all": d, "s1": s1, "s2": s2, "s3": s3, "picks": picks, "steps": steps}


def perf_stats(r, rf=0.04):
    r = r.dropna()
    if len(r) < 2:
        return dict(CAGR=np.nan, Volatility=np.nan, Sharpe=np.nan, MaxDD=np.nan, Total=np.nan)
    wealth = (1 + r).cumprod()
    cagr = wealth.iloc[-1] ** (12 / len(r)) - 1
    vol = r.std() * np.sqrt(12)
    sharpe = (r.mean() * 12 - rf) / vol if vol > 0 else np.nan
    mdd = (wealth / wealth.cummax() - 1).min()
    return dict(CAGR=cagr, Volatility=vol, Sharpe=sharpe, MaxDD=mdd, Total=wealth.iloc[-1] - 1)


@st.cache_data(show_spinner=False)
def backtest(p, start, freq, lag_months, min_cap_m, sectors):
    """Monthly or quarterly rebalanced screen using only data public on each rebalance date."""
    comp, fund, close, rets = load_data()
    months = rets.index[(rets.index >= pd.Timestamp(start))]
    step = 1 if freq == "Monthly" else 3
    rebal = list(months[:-1][::step])
    port, univ, holdings = [], [], []
    for i, d in enumerate(rebal):
        cs = latest_statements(fund, comp, asof=d, lag_months=lag_months)
        cs = cs[cs["sector"].isin(sectors)]
        if d not in close.index:
            continue
        mcap = close.loc[d].reindex(cs.index) * cs["shares_outstanding"]
        cs = add_price_measures(cs, mcap)
        cs = cs[cs["mcap"] >= min_cap_m * 1e6]
        if len(cs) < 20:
            continue
        res = run_screen(cs, p, live_signals=False)
        picks = res["picks"].index
        holdings.append({"date": d, "n": len(picks), "tickers": ", ".join(picks[:25])})
        nxt = rebal[i + 1] if i + 1 < len(rebal) else months[-1]
        for m in months[(months > d) & (months <= nxt)]:
            rm = rets.loc[m]
            port.append((m, rm.reindex(picks).mean()))        # equal weight, held until next rebalance
            univ.append((m, rm.reindex(cs.index).mean()))
    port = pd.Series(dict(port), name="Value screen")
    univ = pd.Series(dict(univ), name="Equal-weight universe")
    out = pd.concat([port, univ], axis=1)
    for tk, label in BENCHMARKS.items():
        if tk in rets:
            out[label] = rets[tk].reindex(out.index)
    return out, pd.DataFrame(holdings)


@st.cache_data(ttl=3 * 3600, show_spinner=False)
def news(day):
    """Top headlines from public RSS feeds, with a short summary where the feed gives one.
    `day` makes the cache refresh at least once a day (and every 3 hours within the day)."""
    gn = "https://news.google.com/rss"
    feeds = {
        "Markets & Finance": [
            f"{gn}/headlines/section/topic/BUSINESS?hl=en-US&gl=US&ceid=US:en",
            "https://www.cnbc.com/id/10000664/device/rss/rss.html",
            "https://finance.yahoo.com/news/rssindex"],
        "Consumer & Retail": [
            f"{gn}/search?q=%22consumer%20spending%22%20OR%20retailer%20OR%20%22consumer%20staples%22%20when%3A2d"
            "&hl=en-US&gl=US&ceid=US:en",
            "https://www.cnbc.com/id/10000116/device/rss/rss.html"],
        "U.S. & World": [
            f"{gn}/headlines/section/topic/WORLD?hl=en-US&gl=US&ceid=US:en",
            f"{gn}/headlines/section/topic/NATION?hl=en-US&gl=US&ceid=US:en",
            "https://feeds.bbci.co.uk/news/world/rss.xml"],
        "Canada": [
            f"{gn}/headlines/section/topic/NATION?hl=en-CA&gl=CA&ceid=CA:en",
            "https://www.cbc.ca/webfeed/rss/rss-canada",
            "https://www.cbc.ca/webfeed/rss/rss-business"],
    }
    known = {"cbc.ca": "CBC News", "cnbc": "CNBC", "yahoo": "Yahoo Finance", "bbc": "BBC News"}

    def clean(text):
        text = re.sub(r"<[^>]+>", " ", html.unescape(text or ""))
        return re.sub(r"\s+", " ", text).strip()

    out = {}
    for section, urls in feeds.items():
        items, seen = [], set()
        for url in urls:
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Go Long student app)"})
                root = ET.fromstring(urllib.request.urlopen(req, timeout=8).read())
            except Exception:
                continue
            for it in root.iter("item"):
                title = clean(it.findtext("title"))
                src_el = it.find("source")
                source = src_el.text.strip() if src_el is not None and src_el.text else ""
                if source and title.endswith(" - " + source):          # Google adds " - Source"
                    title = title[: -len(source) - 3]
                if not source:
                    source = next((v for k, v in known.items() if k in url), "")
                key = re.sub(r"\W", "", title.lower())[:60]
                if not title or key in seen:
                    continue
                seen.add(key)
                summary = clean(it.findtext("description"))
                if summary.lower().startswith(title.lower()[:40]) or len(summary) < 40:
                    summary = ""                                       # Google's "summary" just repeats the title
                elif len(summary) > 230:
                    summary = summary[:230].rsplit(" ", 1)[0] + "…"
                try:
                    when = email.utils.parsedate_to_datetime(it.findtext("pubDate"))
                except Exception:
                    when = None
                items.append({"title": title, "link": it.findtext("link") or "#", "source": source,
                              "when": when, "summary": summary})
        items.sort(key=lambda x: x["when"].timestamp() if x["when"] else 0, reverse=True)
        out[section] = items[:9]
    return out


def ago(when):
    if not when:
        return ""
    mins = (dt.datetime.now(dt.timezone.utc) - when.astimezone(dt.timezone.utc)).total_seconds() / 60
    if mins < 60:
        return f"{max(1, int(mins))} min ago"
    if mins < 24 * 60:
        return f"{int(mins // 60)} h ago"
    return when.astimezone(TZ).strftime("%b %-d")


def news_item(it, lead=False, section=""):
    title, link = html.escape(it["title"]), html.escape(it["link"])
    meta = " · ".join(x for x in [html.escape(it["source"]), ago(it["when"])] if x)
    summ = f'<div class="s">{html.escape(it["summary"])}</div>' if it["summary"] else ""
    if lead:
        return (f'<div class="lead"><div class="tag">{section}</div><a href="{link}" target="_blank">{title}</a>'
                f'{summ}<div class="news-m">{meta}</div></div>')
    return f'<div class="news-i"><a href="{link}" target="_blank">{title}</a>{summ}<div class="news-m">{meta}</div></div>'


# ======================================================================================
# 2 · NAVIGATION AND SHARED FILTERS
# ======================================================================================
comp, fund, close, rets = load_data()

if os.path.exists(HERO):
    st.sidebar.image(HERO, width="stretch")
else:
    st.sidebar.markdown(f'<div class="side-logo">{FOOTBALL}<b>Go Long!</b></div>', unsafe_allow_html=True)
st.sidebar.markdown(f"<div style='color:{GREY};font-size:0.8rem;margin:4px 0 12px 0'>Value investing in consumer "
                    f"stocks · ACCT 3343 · Saint Mary's University</div>", unsafe_allow_html=True)
NAV = {"🏈 Pre-Game Brief": "Daily Brief", "📋 Draft Board · Screener": "Value Screener",
       "🎬 Game Film · Backtest": "Backtest", "📊 Stat Sheet · Distributions": "Distributions",
       "📘 Playbook · Methodology": "Methodology"}
page = NAV[st.sidebar.radio("Page", list(NAV), label_visibility="collapsed")]

DEFAULTS = dict(use_m=True, m_cut=-1.78, use_z=True, z_cut=1.81, use_sta=True, sta_cut=90, use_snoa=True,
                snoa_cut=90, max_flags=0, value_keep=30, q_min=40, w_value=50, w_quality=35, w_signal=15,
                top_n=20)


def screen_controls(prefix, show_top_n=True):
    """Sidebar sliders for the pipeline (used by the screener and the backtest)."""
    p = {}
    st.sidebar.markdown("### Step 1 · Forensic accounting")
    p["use_m"] = st.sidebar.checkbox("Beneish M-score", True, key=prefix + "um")
    p["m_cut"] = st.sidebar.slider("Remove if M-score above", -3.0, 0.0, DEFAULTS["m_cut"], 0.01, key=prefix + "m",
                                   help="−1.78 is Beneish's cut-off; −2.22 is stricter.")
    p["use_z"] = st.sidebar.checkbox("Altman Z", True, key=prefix + "uz")
    p["z_cut"] = st.sidebar.slider("Remove if Altman Z below", 0.0, 3.0, DEFAULTS["z_cut"], 0.01, key=prefix + "z",
                                   help="Below 1.81 is Altman's distress zone.")
    p["use_sta"] = st.sidebar.checkbox("Scaled total accruals (STA)", True, key=prefix + "us")
    p["sta_cut"] = st.sidebar.slider("Remove if STA above percentile", 50, 99, DEFAULTS["sta_cut"], key=prefix + "s")
    p["use_snoa"] = st.sidebar.checkbox("Scaled net operating assets (SNOA)", True, key=prefix + "un")
    p["snoa_cut"] = st.sidebar.slider("Remove if SNOA above percentile", 50, 99, DEFAULTS["snoa_cut"], key=prefix + "n")
    p["max_flags"] = st.sidebar.slider("Red flags allowed", 0, 3, DEFAULTS["max_flags"], key=prefix + "f")
    st.sidebar.markdown("### Step 2 · Valuation")
    p["value_keep"] = st.sidebar.slider("Keep the cheapest (%)", 5, 100, DEFAULTS["value_keep"], 5, key=prefix + "v")
    st.sidebar.markdown("### Step 3 · Quality")
    p["q_min"] = st.sidebar.slider("Minimum quality score (0–100)", 0, 90, DEFAULTS["q_min"], 5, key=prefix + "q")
    st.sidebar.markdown("### Step 4 · Ranking weights")
    p["w_value"] = st.sidebar.slider("Value weight", 0, 100, DEFAULTS["w_value"], 5, key=prefix + "wv")
    p["w_quality"] = st.sidebar.slider("Quality weight", 0, 100, DEFAULTS["w_quality"], 5, key=prefix + "wq")
    p["w_signal"] = st.sidebar.slider("Signals weight", 0, 100, DEFAULTS["w_signal"], 5, key=prefix + "ws")
    if p["w_value"] + p["w_quality"] + p["w_signal"] == 0:
        st.sidebar.warning("All weights are 0, so value weight is set to 1.")
        p["w_value"] = 1
    p["top_n"] = st.sidebar.slider("Stocks in the portfolio", 5, 50, DEFAULTS["top_n"], key=prefix + "t") \
        if show_top_n else DEFAULTS["top_n"]
    return p


def universe_controls(prefix):
    st.sidebar.markdown("### Universe")
    sectors = st.sidebar.multiselect("Sectors", ["Discretionary", "Staples"], ["Discretionary", "Staples"],
                                     key=prefix + "sec") or ["Discretionary", "Staples"]
    min_cap = st.sidebar.number_input("Minimum market cap ($ millions)", 0, 50_000, 300, 50, key=prefix + "cap")
    return sectors, min_cap


def current_universe(sectors, min_cap, industries=None):
    cs = latest_statements(fund, comp)
    cs = add_price_measures(cs, cs["market_cap"])
    cs = cs[cs["sector"].isin(sectors) & (cs["mcap"] >= min_cap * 1e6)]
    if industries:
        cs = cs[cs["industry"].isin(industries)]
    return cs


fmt = {"mcap_b": "{:,.1f}", "BM": "{:.2f}", "EY": "{:.1%}", "FCFY": "{:.1%}", "GPA": "{:.2f}", "ROA": "{:.1%}",
       "STA": "{:.3f}", "SNOA": "{:.2f}", "M_score": "{:.2f}", "PMAN": "{:.1%}", "Altman_Z": "{:.2f}",
       "share_change": "{:+.1%}", "insider_net_pct_6m": "{:+.1%}", "short_pct_float": "{:.1%}",
       "activist_13d_24m": "{:.0f}", "value_score": "{:.0f}", "quality_score": "{:.0f}", "signal_score": "{:.0f}",
       "final_score": "{:.1f}", "red_flags": "{:.0f}"}
names = {"name": "Company", "sector": "Sector", "industry": "Industry", "mcap_b": "Mkt cap ($B)", "BM": "B/M",
         "EY": "EBIT/EV", "FCFY": "FCF/EV", "M_score": "M-score", "Altman_Z": "Altman Z",
         "share_change": "Share change", "insider_net_pct_6m": "Insider net (6m)", "short_pct_float": "Short % float",
         "activist_13d_24m": "13D filings", "value_score": "Value", "quality_score": "Quality",
         "signal_score": "Signals", "final_score": "Final score", "red_flags": "Red flags"}


def readable(t, formats, labels=None):
    """Numbers as tidy text: chosen decimals, '—' for missing, plain-English column names."""
    t = t.copy()
    for c, f in formats.items():
        if c in t:
            t[c] = t[c].map(lambda v, f=f: "—" if pd.isna(v) else f.format(v))
    return t.rename(columns=labels or {})


def show_table(df, cols, height=420):
    t = df.copy()
    t["mcap_b"] = t["mcap"] / 1e9
    t = readable(t[cols], fmt, names)
    t.index.name = "Ticker"
    st.dataframe(t, width="stretch", height=height)


# ======================================================================================
# 3 · PAGES
# ======================================================================================
if page == "Daily Brief":
    now = dt.datetime.now(TZ)
    if os.path.exists(HERO):
        h1, h2 = st.columns([2, 3], gap="large", vertical_alignment="center")
        h1.image(HERO, width="stretch")
        h2.markdown(f"""
<div class="hero-t"><span>Pre-Game Brief</span></div>
<div class="hero-d">{now:%A, %B %-d, %Y} · By Ava Hunter · ACCT 3343 · Saint Mary's University</div>
<div class="hero-p">In football, <b>"go long!"</b> is the call to run deep for the big play. In investing,
<b>going long</b> means buying a stock you expect to rise. This app scouts {len(comp):,} consumer companies for
the overlooked players: stocks that are <b>cheap, honest in their accounting and high quality</b>, before the
rest of the market catches on.</div>
<div class="plays">
  <div class="play"><b>📋 Draft Board</b><div>Run the four-step value screen and see who makes the team.</div></div>
  <div class="play"><b>🎬 Game Film</b><div>Backtest: how the screen would have played in past seasons.</div></div>
  <div class="play"><b>📊 Stat Sheet</b><div>Return distributions: averages, risk, skew and fat tails.</div></div>
  <div class="play"><b>📘 Playbook</b><div>Every formula, assumption and limitation.</div></div>
</div>""", unsafe_allow_html=True)
        st.markdown(f'<div style="height:7px;background:{GREEN};border-radius:4px;margin:18px 0 6px 0"></div>',
                    unsafe_allow_html=True)
    else:
        banner("Go Long! · Pre-Game Brief",
               f"{now:%A, %B %-d, %Y} · Today's headlines, the scoreboard and the game plan for value investing "
               f"in consumer stocks · By Ava Hunter")

    # ---------------- Scoreboard ----------------
    st.markdown("### The scoreboard")
    last = rets.index.max()

    def month_ret(tk):
        return rets[tk].iloc[-1] if tk in rets else np.nan

    def year_ret(tk):
        r = rets[tk].iloc[-12:] if tk in rets else pd.Series(dtype=float)
        return (1 + r).prod() - 1 if len(r) == 12 and r.notna().all() else np.nan

    teams = [("SPY", "S&P 500"), ("XLY", "Discretionary"), ("XLP", "Staples")]
    kpis([(f"{lab} · {last:%b %Y}", pct(month_ret(tk)), updown(month_ret(tk))) for tk, lab in teams]
         + [(f"{lab} · last 12 months", pct(year_ret(tk)), updown(year_ret(tk))) for tk, lab in teams])
    yd, ys = year_ret("XLY"), year_ret("XLP")
    lead_txt = ("" if pd.isna(yd) or pd.isna(ys) else
                f" Over the last 12 months <b>{'discretionary' if yd > ys else 'staples'}</b> has been winning the "
                f"season by {abs(yd - ys) * 100:.1f} percentage points.")
    explain(f"How the market did in the last full month ({last:%B %Y}) and over the past year, measured with the "
            f"ETFs that track the whole S&P 500 and each consumer sector. Green means it gained, burgundy means it "
            f"lost.{lead_txt}")

    # ---------------- News ----------------
    st.markdown("### Today's headlines")
    brief = news(now.date().isoformat())
    if not any(brief.values()):
        st.info("Headlines are unavailable right now. The news feeds will load again shortly.")
    else:
        leads = [(s, items[0]) for s, items in brief.items() if items]
        for c, (s, it) in zip(st.columns(len(leads)), leads):
            c.markdown(news_item(it, lead=True, section=f"Top story · {s}"), unsafe_allow_html=True)
        secs = list(brief.items())
        for row in (secs[:2], secs[2:]):
            for c, (s, items) in zip(st.columns(2, gap="large"), row):
                body = "".join(news_item(i) for i in items[1:]) or '<div class="news-m">No more stories right now.</div>'
                c.markdown(f'<div class="news-h"><span>{s}</span><em>{len(items)} stories</em></div>{body}',
                           unsafe_allow_html=True)
    st.caption("Sources: Google News, CNBC, Yahoo Finance, BBC and CBC public feeds, refreshed through the day. "
               "Click a headline to read the full story.")

    # ---------------- Discretionary vs Staples ----------------
    st.markdown("### Know the teams: Consumer Discretionary vs Consumer Staples")
    c1, c2 = st.columns(2, gap="large")
    c1.markdown("""<div class="team off"><div class="pos">Offense · things we want</div><h4>Consumer Discretionary</h4>
<p>Companies selling things people <b>want</b> but can put off: cars, restaurants, clothing and shoes, hotels and
travel, homebuilders, furniture and online shopping. Think Amazon, Tesla, Home Depot, McDonald's and Nike.</p>
<p><b>How it plays:</b> <i>cyclical</i>. When jobs are strong and people feel confident, sales jump. In a
recession these are the first purchases people cut. Bigger gains in good years, bigger losses in bad ones.</p>
</div>""", unsafe_allow_html=True)
    c2.markdown("""<div class="team def"><div class="pos">Defense · things we need</div><h4>Consumer Staples</h4>
<p>Companies selling things people <b>need</b> in any economy: food and drinks, groceries, household products like
soap, toothpaste and diapers, and tobacco. Think Walmart, Costco, Procter &amp; Gamble, Coca-Cola and PepsiCo.</p>
<p><b>How it plays:</b> <i>defensive</i>. People keep buying groceries in a recession, so sales and stock
prices are steadier. Fewer big wins, but fewer big losses. Investors run to staples when they're nervous.</p>
</div>""", unsafe_allow_html=True)
    st.write("")

    etf = [tk for tk in ["XLY", "XLP", "SPY"] if tk in rets]
    if {"XLY", "XLP"} <= set(etf):
        series = rets[etf].dropna(how="all")
        labels = {"XLY": "Discretionary (XLY)", "XLP": "Staples (XLP)", "SPY": "S&P 500 (SPY)"}
    else:   # fall back to equal-weighted averages of the companies in each sector
        sec_of = comp.set_index("ticker")["sector"]
        series = rets.T.groupby(sec_of).mean().T[["Discretionary", "Staples"]].dropna(how="all")
        labels = {"Discretionary": "Discretionary (avg company)", "Staples": "Staples (avg company)"}
    wealth = 10_000 * (1 + series.fillna(0)).cumprod()
    colors = {"XLY": BURG, "XLP": GREEN, "SPY": TAN, "Discretionary": BURG, "Staples": GREEN}
    fig = go.Figure()
    for c in wealth.columns:
        fig.add_trace(go.Scatter(x=wealth.index, y=wealth[c], name=labels[c],
                                 line=dict(color=colors[c], width=3 if c != "SPY" else 2, dash="dot" if c == "SPY" else None),
                                 hovertemplate="%{x|%b %Y}: $%{y:,.0f}<extra>" + labels[c] + "</extra>"))
    fig.update_layout(title="Growth of $10,000: offense vs defense", yaxis_tickprefix="$", yaxis_tickformat=",.0f")
    st.plotly_chart(style(fig, 400), width="stretch")
    d_col, s_col = wealth.columns[0], wealth.columns[1]
    vd, vs = series[d_col].std(), series[s_col].std()
    explain(f"If you had put $10,000 into each team at the start of {wealth.index[0]:%B %Y}, this is what it would be "
            f"worth each month after. Discretionary ended at <b>${wealth[d_col].iloc[-1]:,.0f}</b> and staples at "
            f"<b>${wealth[s_col].iloc[-1]:,.0f}</b>. A typical month moved discretionary by about {vd * 100:.1f}% "
            f"versus {vs * 100:.1f}% for staples: the {'discretionary' if vd > vs else 'staples'} line is the "
            f"bumpier ride.")

    cs_all = current_universe(["Discretionary", "Staples"], 0)
    vol = rets.iloc[-36:].std().rename("vol")
    tape = cs_all.join(vol).groupby("sector").agg(n=("name", "size"), vol=("vol", "median"), gpa=("GPA", "median"),
                                                  bm=("BM", "median")).reindex(["Discretionary", "Staples"])
    panels = [("n", "Companies", "{:,.0f}"), ("vol", "Typical monthly swing", "{:.1%}"),
              ("gpa", "Gross profitability (GPA)", "{:.2f}"), ("bm", "Book-to-market", "{:.2f}")]
    fig = make_subplots(rows=1, cols=4, subplot_titles=[p_[1] for p_ in panels], horizontal_spacing=0.07)
    for i, (col, _, f) in enumerate(panels, 1):
        fig.add_trace(go.Bar(x=tape.index, y=tape[col], marker_color=[BURG, GREEN], showlegend=False,
                             text=[("—" if pd.isna(v) else f.format(v)) for v in tape[col]], textposition="outside",
                             cliponaxis=False, hovertemplate="%{x}: %{text}<extra></extra>"), row=1, col=i)
        fig.update_yaxes(showticklabels=False, row=1, col=i, rangemode="tozero",
                         range=[0, (tape[col].max() or 1) * 1.25])
    fig.update_layout(title="Tale of the tape (median company in each sector)")
    fig.update_annotations(font_size=12)
    st.plotly_chart(style(fig, 330, legend=False), width="stretch")
    explain("A side-by-side stat line for the typical company on each team. <b>Typical monthly swing</b> is how much "
            "the stock price usually moves in a month (risk). <b>Gross profitability</b> is gross profit for every "
            "dollar of assets (higher = a stronger business). <b>Book-to-market</b> is how much book value you get "
            "for each dollar of market value (higher = cheaper, more of a value stock).")

    # ---------------- Game plan ----------------
    st.markdown("### The game plan: value, not glamour")
    st.markdown("""
<div class="note">
<b>Glamour stocks</b> are the star players everyone already wants: popular, fast-growing companies priced for
perfection. <b>Value stocks</b> are the overlooked players: out of favour and priced cheaply against their assets,
earnings and cash flow. Research (and the Chapter 2 evidence) shows cheap stocks tend to beat expensive ones over
time, <i>as long as the cheapness isn't a warning sign</i>.<br><br>
So the Draft Board works in four steps: <b>1</b> cut companies whose accounting looks manipulated or that look
financially distressed, <b>2</b> keep the cheapest, <b>3</b> rank those on quality, and <b>4</b> add signals from the
people closest to the company: buybacks, insider buying, activist investors and short sellers. Going long means
buying the stocks we expect to rise.
</div>""", unsafe_allow_html=True)

    st.markdown("### The roster today")
    res = run_screen(cs_all[cs_all["mcap"] >= 300e6], DEFAULTS)
    kpis([("Companies", f"{len(comp):,}"),
          ("Discretionary", f"{(comp['sector'] == 'Discretionary').sum():,}"),
          ("Staples", f"{(comp['sector'] == 'Staples').sum():,}"),
          ("Make the default team", f"{len(res['picks'])}"),
          ("Prices through", f"{rets.index.max():%b %Y}")])
    st.write("")
    c1, c2 = st.columns([3, 2], gap="large")
    ind = comp.groupby(["sector", "industry"]).size().reset_index(name="n").sort_values("n", ascending=False).head(15)
    fig = px.bar(ind.sort_values("n"), x="n", y="industry", color="sector", orientation="h",
                 color_discrete_map={"Discretionary": BURG, "Staples": GREEN},
                 labels={"n": "Companies", "industry": ""}, title="Largest industries in the universe")
    c1.plotly_chart(style(fig, 430), width="stretch")
    top = ind.iloc[0]
    explain(f"The 15 industries with the most companies in the app. The longest bar, <b>{top['industry']}</b>, has "
            f"{top['n']} companies. Burgundy bars are discretionary industries, green bars are staples.", c1)
    st_ = res["steps"]
    fig = go.Figure(go.Funnel(y=list(st_.keys()), x=list(st_.values()), textinfo="value",
                              marker_color=[GREY, TAN, BROWN, GREEN, BURG]))
    fig.update_layout(title="Making the cut (default settings)")
    c2.plotly_chart(style(fig, 430, legend=False), width="stretch")
    explain(f"Like roster cuts at training camp: {st_['Universe']:,} companies try out, and each step cuts the ones "
            f"that don't qualify. {st_['4 · Portfolio']} make the final team with the default settings. Change the "
            f"settings on the Draft Board.", c2)


elif page == "Value Screener":
    sectors, min_cap = universe_controls("sc_")
    inds = sorted(comp.loc[comp["sector"].isin(sectors), "industry"].unique())
    pick_ind = st.sidebar.multiselect("Industries (blank = all)", inds, key="sc_ind")
    p = screen_controls("sc_")
    st.session_state["screen_params"] = p
    st.session_state["screen_universe"] = (sectors, min_cap)

    banner("The Draft Board", "Value screener · Forensic accounting → Valuation → Quality → Signals · latest annual statements")
    cs = current_universe(sectors, min_cap, pick_ind)
    if len(cs) < 10:
        st.warning("Fewer than 10 companies match these filters. Widen the universe in the sidebar.")
        st.stop()
    res = run_screen(cs, p)
    steps = res["steps"]
    kpis([(k, f"{v:,}") for k, v in steps.items()])

    c1, c2 = st.columns([2, 3])
    fig = go.Figure(go.Funnel(y=list(steps.keys()), x=list(steps.values()),
                              marker_color=[GREY, TAN, BROWN, GREEN, BURG], textinfo="value+percent initial"))
    fig.update_layout(title="Companies remaining after each step")
    c1.plotly_chart(style(fig, 360, legend=False), width="stretch")
    explain(f"Each bar is how many companies are still in the game after each step, and the % is the share of the "
            f"starting {steps['Universe']:,}. The biggest drop shows which step is doing most of the cutting. "
            f"Move the sliders and watch the bars change.", c1)
    a = res["all"]
    a["Result"] = np.where(a.index.isin(res["picks"].index), "Selected",
                           np.where(a.index.isin(res["s1"].index), "Passed forensic", "Removed (red flags)"))
    plot = a.dropna(subset=["BM", "GPA"])
    plot = plot[plot["BM"].between(*plot["BM"].quantile([0.01, 0.99])) & plot["GPA"].between(*plot["GPA"].quantile([0.01, 0.99]))]
    fig = px.scatter(plot, x="BM", y="GPA", color="Result", hover_name="name",
                     hover_data={"BM": ":.2f", "GPA": ":.2f", "Result": False},
                     color_discrete_map={"Selected": BURG, "Passed forensic": "#C9BFC3", "Removed (red flags)": TAN},
                     category_orders={"Result": ["Selected", "Passed forensic", "Removed (red flags)"]},
                     labels={"BM": "Book-to-market (cheaper →)", "GPA": "Gross profitability (better →)"},
                     title="Cheap and high quality: the top-right corner")
    fig.update_traces(marker=dict(size=8, opacity=0.85, line=dict(width=0)))
    c2.plotly_chart(style(fig, 360), width="stretch")
    explain("Each dot is a company. <b>Further right</b> = cheaper (more book value per dollar of market value). "
            "<b>Higher up</b> = more gross profit from its assets, a stronger business. The best value stocks sit in "
            "the <b>top-right corner</b>: cheap <i>and</i> good. Burgundy dots are the final picks; tan dots were cut "
            "for accounting red flags.", c2)

    tab1, tab2, tab3, tab4 = st.tabs(["Final ranking", "Step by step", "Company drill-down", "My conclusions"])
    with tab1:
        st.caption(f"Top {p['top_n']} by final score = {p['w_value']}% value + {p['w_quality']}% quality + "
                   f"{p['w_signal']}% signals (weights rescale when a score is missing).")
        show_table(res["picks"], ["name", "industry", "mcap_b", "final_score", "value_score", "quality_score",
                                  "signal_score", "BM", "EY", "FCFY", "GPA", "share_change", "insider_net_pct_6m",
                                  "short_pct_float", "activist_13d_24m"])
        st.download_button("Download ranking (CSV)", res["picks"].drop(columns=[], errors="ignore").to_csv(),
                           "value_lab_ranking.csv")
    with tab2:
        st.markdown('<span class="step">1</span> **Removed by the forensic screen** (most red flags first)',
                    unsafe_allow_html=True)
        removed = res["all"][res["all"]["red_flags"] > p["max_flags"]].sort_values("red_flags", ascending=False)
        show_table(removed, ["name", "industry", "mcap_b", "red_flags", "M_score", "PMAN", "Altman_Z", "STA", "SNOA"], 300)
        st.markdown('<span class="step">2</span> **Cheapest survivors** (value score = average percentile of B/M, '
                    'EBIT/EV and FCF/EV)', unsafe_allow_html=True)
        show_table(res["s2"].sort_values("value_score", ascending=False),
                   ["name", "industry", "mcap_b", "value_score", "BM", "EY", "FCFY"], 300)
        st.markdown('<span class="step">3</span> **Quality of the cheap survivors** (average percentile of high GPA, '
                    'high ROA, low STA, low SNOA)', unsafe_allow_html=True)
        show_table(res["s2"].sort_values("quality_score", ascending=False),
                   ["name", "industry", "mcap_b", "quality_score", "GPA", "ROA", "STA", "SNOA"], 300)
    with tab3:
        options = res["all"].sort_values("name")
        sel = st.selectbox("Company", options.index, format_func=lambda t: f"{t} · {options.loc[t, 'name']}")
        r = res["all"].loc[sel]
        status = ("Selected for the portfolio" if sel in res["picks"].index else
                  "Removed at step 1 (red flags)" if sel not in res["s1"].index else
                  "Removed at step 2 (not cheap enough)" if sel not in res["s2"].index else
                  "Removed at step 3 (quality too low)" if sel not in res["s3"].index else "Passed, but outside the top N")
        st.markdown(f"#### {r['name']} ({sel})")
        st.caption(f"{r['sector']} · {r['industry']} · market cap ${r['mcap'] / 1e9:,.1f}B · "
                   f"fiscal year end {r['fiscal_year_end']:%b %Y} · **{status}**")
        sc = res["s3"].loc[sel] if sel in res["s3"].index else res["s2"].loc[sel] if sel in res["s2"].index else None
        d1, d2 = st.columns(2)
        rows = [("Beneish M-score", r["M_score"], "{:.2f}", r["flag_Beneish"]), ("PMAN", r["PMAN"], "{:.1%}", False),
                ("Altman Z", r["Altman_Z"], "{:.2f}", r["flag_AltmanZ"]), ("STA", r["STA"], "{:.3f}", r["flag_STA"]),
                ("SNOA", r["SNOA"], "{:.2f}", r["flag_SNOA"]), ("B/M", r["BM"], "{:.2f}", False),
                ("EBIT/EV", r["EY"], "{:.1%}", False), ("FCF/EV", r["FCFY"], "{:.1%}", False),
                ("GPA", r["GPA"], "{:.2f}", False), ("ROA", r["ROA"], "{:.1%}", False),
                ("Share change (yr)", r["share_change"], "{:+.1%}", False),
                ("Insider net (6m)", r["insider_net_pct_6m"], "{:+.1%}", False),
                ("Short % of float", r["short_pct_float"], "{:.1%}", False),
                ("Activist 13D filings (24m)", r["activist_13d_24m"], "{:.0f}", False)]
        d1.dataframe(pd.DataFrame({"Measure": [x[0] for x in rows],
                                   "Value": ["—" if pd.isna(x[1]) else x[2].format(x[1]) for x in rows],
                                   "Red flag": ["🚩" if bool(x[3]) else "" for x in rows]}),
                     hide_index=True, width="stretch", height=530)
        if sc is not None:
            parts = {"Value": sc.get("value_score"), "Quality": sc.get("quality_score"), "Signals": sc.get("signal_score")}
            parts = {k: v for k, v in parts.items() if pd.notna(v)}
            fig = go.Figure(go.Bar(x=list(parts.values()), y=list(parts.keys()), orientation="h",
                                   marker_color=[BURG, GREEN, BROWN][:len(parts)],
                                   text=[f"{v:.0f}" for v in parts.values()], textposition="outside"))
            fig.update_layout(title="Scores (percentile, 0–100)", xaxis_range=[0, 105])
            d2.plotly_chart(style(fig, 260, legend=False), width="stretch")
            explain("Where this company ranks against the others on each score, from 0 (worst) to 100 (best). "
                    "A value pick wants long bars, especially on Value and Quality.", d2)
        else:
            d2.info("This company was removed before it was scored on value and quality.")
        hist = fund[fund["ticker"] == sel].set_index("fiscal_year_end")[["STA", "GPA", "ROA"]].dropna(how="all")
        if len(hist) > 1:
            fig = px.line(hist.reset_index().melt("fiscal_year_end"), x="fiscal_year_end", y="value",
                          color="variable", markers=True, labels={"fiscal_year_end": "", "value": "", "variable": ""},
                          title="Quality measures over time")
            d2.plotly_chart(style(fig, 260), width="stretch")
            explain("The company's quality numbers for each fiscal year. Rising GPA and ROA mean the business is "
                    "getting more profitable. A rising STA means reported earnings are running ahead of the cash "
                    "actually coming in, which is a warning sign.", d2)
    with tab4:
        st.info("Write your own investment case for your top names: what the screen found, what in the business "
                "explains it, why the market may be wrong, and what would change your mind.")
        st.markdown("""
#### Section 1 · Bath & Body Works (BBWI)

**What the screen found**

- Final score **83.5** (#1) · Value 94 · Quality 81 · Signals 69
- EBIT/EV **15.2%** · FCF/EV **11.3%** · GPA **0.63**
- Shares outstanding **down 6.9%** (buybacks) · Insiders net buyers **+10.2%** · Short interest 8.0%
- B/M is blank because years of buybacks pushed book equity below zero, so value is measured on earnings and cash flow

**Why it could be undervalued**

- Q3 2026 sales slipped only 1% (USD 1.58B) while the stock is priced for decline
- International sales up 39% and online sales growing
- Paid down USD 542M of debt this year and approved a new USD 500M buyback
- Still highly profitable on its assets; new CEO is running a turnaround plan

**Risks**

- Operating margin fell to 6.8% from 10.1%; full-year adjusted EPS guided to USD 2.60–2.80, below last year's 3.21
- U.S. and Canada store sales down 4.3%; Q4 holiday season is make-or-break

**My take:** I think it is still very profitable on its assets (GPA) and new ceo is positive case of a turnaround. It also is attractive because it paid down a lot of debt and planned buybacks.
They have also closed a lot of stores recently to reshape the physical footprint and focus on redesign. Working towards non mall locations reflecting the shift in the consumer preference for locations. 

---

#### Section 2 · Deckers Outdoor (DECK)

**What the screen found**

- Final score **76.1** · Value 76 · Quality 81 · Signals 64
- GPA **0.86** (highest on the board) · EBIT/EV **14.1%** · FCF/EV **11.7%** · B/M 0.23
- Shares outstanding **down 6.8%** · Short interest 8.1%

**Why it could be undervalued**

- Owns HOKA and UGG: premium brands that refuse to discount, protecting margins
- About 58.5% gross margin and 23% operating margin expected this year
- Still growing: Q2 FY2027 revenue a record USD 1.48B (+3.5%), EPS up 27%
- Stock fell about 10% after results and sits near its 52-week low

**Risks**

- HOKA growth slowing (+6.8%) and full-year sales outlook cut
- About 3 points of Q2 gross margin came from one-time tariff refunds
- Running-shoe competition is intensifying

**My take** trading well below it's 52 week high, due to a lower sales outlook and slower growth expectations for HOKA and UGG. See it transitioning into a mature brand. Strong free cash flow
high margins, share buybacks good for long term investors 

---

#### Section 3 · Signet Jewelers (SIG)

**What the screen found**

- Final score **74.6** · Value 85 · Quality 68 · Signals 68
- B/M **0.48** · EBIT/EV **11.7%** · FCF/EV **11.9%** · GPA 0.45
- Shares outstanding **down 6.5%** · Short interest **15.1%**

**Why it could be undervalued**

- Same-store sales up 2.2% and Q2 adjusted EPS up to USD 2.19 from 1.61
- Raised full-year adjusted EPS guidance to USD 10.45–12.15
- Aggressive buybacks (USD 700M authorization) and a higher dividend
- High short interest: if results keep beating, short sellers buying back could push the stock up

**Risks**

- Jewelry is a discretionary purchase that suffers in a slowdown
- Lab-grown diamonds pushing prices down; closing stores (53 this year)
- Total sales flat; Q3 results due soon

**My take:** Earnings being reported December 2nd, if numbers are better than expectations could see stock move higher
low valuation, cash generation and shareholder returns all attractive to value investor
""")

elif page == "Backtest":
    sectors, min_cap = universe_controls("bt_")
    st.sidebar.markdown("### Backtest settings")
    first = rets.index.min()
    years = sorted({d.year for d in rets.index if d >= first + pd.DateOffset(months=12)})
    start_year = st.sidebar.select_slider("Start year", years, value=years[0] if years else None)
    freq = st.sidebar.radio("Rebalance", ["Quarterly", "Monthly"], horizontal=True)
    lag = st.sidebar.slider("Reporting lag (months after fiscal year end)", 2, 6, 4,
                            help="A statement is only used once it would have been public.")
    rf = st.sidebar.slider("Risk-free rate for Sharpe (%)", 0.0, 6.0, 4.0, 0.25) / 100
    p = screen_controls("bt_")

    banner("Game Film", "Backtest · how the screen would have performed · point-in-time statements · "
                        f"{freq.lower()} rebalancing · equal weight")
    with st.spinner("Running the backtest…"):
        res, hold = backtest(p, f"{start_year}-01-01", freq, lag, min_cap, tuple(sectors))
    res = res.dropna(subset=["Value screen"])
    if len(res) < 3:
        st.warning("Not enough history for these settings. Try an earlier start year or a wider universe.")
        st.stop()

    stats = pd.DataFrame({c: perf_stats(res[c], rf) for c in res.columns}).T
    s = stats.loc["Value screen"]
    ew = stats.loc["Equal-weight universe"]
    kpis([("Annual return (CAGR)", pct(s["CAGR"])), ("vs equal-weight universe", f"{(s['CAGR'] - ew['CAGR']) * 100:+.1f} pts"),
          ("Volatility", pct(s["Volatility"])), ("Sharpe ratio", f"{s['Sharpe']:.2f}"),
          ("Max drawdown", pct(s["MaxDD"]))])

    wealth = 10_000 * (1 + res.fillna(0)).cumprod()
    fig = go.Figure()
    for c, colr, wdt in zip(wealth.columns, [BURG, GREY, BROWN, GREEN, TAN], [3.5, 2, 1.5, 1.5, 1.5]):
        fig.add_trace(go.Scatter(x=wealth.index, y=wealth[c], name=c, line=dict(color=colr, width=wdt),
                                 hovertemplate="%{x|%b %Y}: $%{y:,.0f}<extra>" + c + "</extra>"))
    fig.update_layout(title="Growth of $10,000", yaxis_tickprefix="$", yaxis_tickformat=",.0f")
    st.plotly_chart(style(fig, 420), width="stretch")
    end_s, end_u = wealth["Value screen"].iloc[-1], wealth["Equal-weight universe"].iloc[-1]
    explain(f"Pretend you invested $10,000 in each strategy at the start, {wealth.index[0]:%B %Y}. Each line shows "
            f"what it would be worth over time. The value screen (thick burgundy) ended at <b>${end_s:,.0f}</b>; "
            f"simply owning every company equally (grey) ended at <b>${end_u:,.0f}</b>. "
            f"{'The screen won this game.' if end_s > end_u else 'The screen lost this game.'} "
            f"Try different settings to see how sensitive that result is.")

    c1, c2 = st.columns(2, gap="large")
    dd = (1 + res[["Value screen", "Equal-weight universe"]].fillna(0)).cumprod()
    dd = dd / dd.cummax() - 1
    fig = go.Figure()
    for c, colr in zip(dd.columns, [BURG, GREY]):
        fig.add_trace(go.Scatter(x=dd.index, y=dd[c], name=c, fill="tozeroy", line=dict(color=colr, width=1.5),
                                 hovertemplate="%{x|%b %Y}: %{y:.1%}<extra></extra>"))
    fig.update_layout(title="Drawdown (fall from previous peak)", yaxis_tickformat=".0%")
    c1.plotly_chart(style(fig, 330), width="stretch")
    worst = dd["Value screen"].min()
    explain(f"How far each strategy fell from its best value so far, like points given up after a lead. 0% means "
            f"it's at a new high. The deepest dip for the value screen was <b>{worst:.1%}</b>. Deeper or longer "
            f"dips are more painful to sit through.", c1)
    yr = (1 + res).groupby(res.index.year).prod() - 1
    yr.index = yr.index.astype(str)
    fig = px.bar(yr.reset_index().melt("index"), x="index", y="value", color="variable", barmode="group",
                 labels={"index": "", "value": "", "variable": ""}, title="Return by calendar year",
                 color_discrete_sequence=[BURG, GREY, BROWN, GREEN, TAN])
    fig.update_yaxes(tickformat=".0%")
    c2.plotly_chart(style(fig, 330), width="stretch")
    explain("Each group of bars is one calendar year, like a season record. Bars above 0 are winning years, below "
            "0 losing years. Compare the burgundy bar (the screen) with the others each year. The first and last "
            "years may be partial.", c2)

    st.markdown("#### Performance summary")
    show = stats.copy()
    st.dataframe(readable(show, {"CAGR": "{:.1%}", "Volatility": "{:.1%}", "Sharpe": "{:.2f}", "MaxDD": "{:.1%}",
                                 "Total": "{:.1%}"}, {"MaxDD": "Max drawdown", "Total": "Total return"}),
                 width="stretch")
    with st.expander("Holdings at each rebalance"):
        st.dataframe(hold.assign(date=hold["date"].dt.strftime("%b %Y")) if len(hold) else hold,
                     hide_index=True, width="stretch")
    st.markdown(f"""
<div class="note"><b>Read this before trusting the numbers.</b> Yahoo provides about four years of annual
statements, so the backtest covers roughly {len(res) / 12:.1f} years: too short to prove anything, but enough to
show how the method works. It only includes companies listed <i>today</i> (survivorship bias), which flatters
every line. Insider, activist and short-interest data are only available as of today, so the backtest's
signal score uses share buybacks only. Past market caps are estimated as split-adjusted price × today's shares.
</div>""", unsafe_allow_html=True)


elif page == "Distributions":
    banner("The Stat Sheet", "Return distributions · how monthly returns are shaped, not just their average")
    rl = rets.drop(columns=[c for c in BENCHMARKS if c in rets.columns]).copy()
    yrs = st.sidebar.slider("Years of history", 1, max(1, len(rl) // 12), min(3, max(1, len(rl) // 12)))
    rl = rl.iloc[-12 * yrs:]
    trim = st.sidebar.checkbox("Trim extreme 1% tails", True,
                               help="A few penny stocks move ±80% in a month and stretch the chart.")
    long = rl.stack().dropna().rename("ret").reset_index()
    long.columns = ["month", "ticker", "ret"]
    long = long.merge(comp[["ticker", "name", "sector", "industry", "market_cap"]], on="ticker")
    if trim:
        lo, hi = long["ret"].quantile([0.01, 0.99])
        long = long[long["ret"].between(lo, hi)]

    mode = st.sidebar.radio("Compare by", ["Sector", "Industry", "Screen result", "Companies"])
    groups = {}
    if mode == "Sector":
        for s_ in ["Discretionary", "Staples"]:
            groups[s_] = long[long["sector"] == s_]
    elif mode == "Industry":
        top = long["industry"].value_counts().index.tolist()
        a_ = st.sidebar.selectbox("Industry A", top, 0)
        b_ = st.sidebar.selectbox("Industry B", top, 1 if len(top) > 1 else 0)
        groups[a_] = long[long["industry"] == a_]
        if b_ != a_:
            groups[b_] = long[long["industry"] == b_]
    elif mode == "Screen result":
        p = st.session_state.get("screen_params", DEFAULTS)
        sectors, min_cap = st.session_state.get("screen_universe", (["Discretionary", "Staples"], 300))
        res = run_screen(current_universe(sectors, min_cap), p)
        st.sidebar.caption("Uses your current Value Screener settings.")
        groups["Selected by the screen"] = long[long["ticker"].isin(res["picks"].index)]
        groups["Removed for red flags"] = long[long["ticker"].isin(res["all"].index.difference(res["s1"].index))]
        groups["All other companies"] = long[~long["ticker"].isin(res["picks"].index)]
    else:
        names_map = comp.set_index("ticker")["name"]
        default = list(comp.sort_values("market_cap", ascending=False)["ticker"].head(2))
        sel = st.sidebar.multiselect("Companies (up to 4)", sorted(long["ticker"].unique()), default,
                                     max_selections=4, format_func=lambda t: f"{t} · {names_map.get(t, '')}")
        for t in sel:
            groups[f"{t}"] = long[long["ticker"] == t]

    groups = {k: v for k, v in groups.items() if len(v) > 2}
    if not groups:
        st.warning("Pick at least one group with data.")
        st.stop()

    palette = [BURG, GREEN, BROWN, SLATE]
    fig = go.Figure()
    lo_x, hi_x = min(g["ret"].min() for g in groups.values()), max(g["ret"].max() for g in groups.values())
    xs = np.linspace(lo_x, hi_x, 300)
    for (label, g), colr in zip(groups.items(), palette):
        fig.add_trace(go.Histogram(x=g["ret"], name=label, histnorm="probability density", nbinsx=60,
                                   marker_color=colr, opacity=0.45 if len(groups) > 1 else 0.7))
        mu, sd = g["ret"].mean(), g["ret"].std()
        fig.add_trace(go.Scatter(x=xs, y=np.exp(-0.5 * ((xs - mu) / sd) ** 2) / (sd * np.sqrt(2 * np.pi)),
                                 name=f"{label} · normal curve", line=dict(color=colr, width=2.5, dash="dot"),
                                 hoverinfo="skip"))
    fig.update_layout(barmode="overlay", title="Monthly returns vs a normal distribution",
                      xaxis_title="Monthly return", yaxis_title="Density")
    fig.update_xaxes(tickformat=".0%")
    st.plotly_chart(style(fig, 430), width="stretch")
    explain("The bars show how often each monthly return happened: tall bars are common results, short bars far out "
            "to the sides are rare, extreme months. The dotted line is a perfect bell curve with the same average "
            "and risk. Where the bars poke out beyond the dotted line at the edges, big moves happen <b>more often "
            "than the bell curve predicts</b> (fat tails). A wider spread means a riskier group.")

    stats = pd.DataFrame({k: {"Observations": len(g), "Mean": g["ret"].mean(), "Median": g["ret"].median(),
                              "Std. deviation": g["ret"].std(), "Skewness": g["ret"].skew(),
                              "Excess kurtosis": g["ret"].kurt()} for k, g in groups.items()}).T
    st.dataframe(readable(stats, {"Observations": "{:,.0f}", "Mean": "{:.2%}", "Median": "{:.2%}",
                                  "Std. deviation": "{:.2%}", "Skewness": "{:.2f}", "Excess kurtosis": "{:.2f}"}),
                 width="stretch")
    st.markdown("""
<div class="note">
<b>Mean</b> the average month · <b>Median</b> the middle month; below the mean means a few big winners pull the
average up · <b>Standard deviation</b> how much returns swing (risk) · <b>Skewness</b> above 0 = long right tail
(occasional big gains), below 0 = long left tail (occasional crashes) · <b>Excess kurtosis</b> above 0 = more
extreme months than a normal curve predicts ("fat tails"), so the normal curve understates risk.
</div>""", unsafe_allow_html=True)

    st.markdown("#### Company by company")
    per = long.groupby("ticker")["ret"].agg(["count", "mean", "std", "skew"]).rename(
        columns={"count": "Months", "mean": "Mean", "std": "Std. deviation", "skew": "Skewness"})
    per = per[per["Months"] >= 12].join(comp.set_index("ticker")[["name", "sector", "industry"]])
    if mode == "Industry":
        per = per[per["industry"].isin(groups.keys())]
    if per["Skewness"].notna().sum() < 2:
        st.info("Not enough companies with 12+ months of returns for this view.")
        st.stop()
    lo_s, hi_s = float(np.floor(per["Skewness"].min())), float(np.ceil(per["Skewness"].max()))
    rng = st.slider("Show companies with skewness between", lo_s, hi_s, (lo_s, hi_s), 0.1)
    per = per[per["Skewness"].between(*rng)]
    c1, c2 = st.columns([3, 2])
    fig = px.scatter(per.reset_index(), x="Std. deviation", y="Mean", color="Skewness", hover_name="name",
                     hover_data={"ticker": True, "Skewness": ":.2f", "Mean": ":.2%", "Std. deviation": ":.2%"},
                     color_continuous_scale=[[0, BURG], [0.5, "#ECE7E1"], [1, GREEN]], color_continuous_midpoint=0,
                     title="Risk vs average return, coloured by skewness")
    fig.update_traces(marker=dict(size=7, line=dict(width=0)))
    fig.update_xaxes(tickformat=".0%")
    fig.update_yaxes(tickformat=".1%")
    fig.update_layout(coloraxis_colorbar=dict(title="Skew", thickness=12))
    c1.plotly_chart(style(fig, 400), width="stretch")
    explain("Each dot is one company. <b>Further right</b> = a bumpier ride (more risk). <b>Higher up</b> = a better "
            "average month. <b>Green</b> dots have positive skew (occasional big wins); <b>burgundy</b> dots have "
            "negative skew (occasional big losses). The ideal player sits high and to the left: good returns "
            "without much risk.", c1)
    c2.dataframe(readable(per.sort_values("Skewness", ascending=False)[["name", "Mean", "Std. deviation", "Skewness"]],
                          {"Mean": "{:.2%}", "Std. deviation": "{:.2%}", "Skewness": "{:.2f}"}, {"name": "Company"}),
                 width="stretch", height=400)
    st.caption(f"{len(per):,} companies with at least 12 months of returns in the window.")


else:  # Methodology
    banner("The Playbook", "Methodology · data, formulas, assumptions and limitations")
    st.markdown(f"""
**Universe.** Every US-listed company in Yahoo Finance's Consumer Cyclical (Discretionary) and Consumer Defensive
(Staples) sectors on NYSE, NYSE American, Nasdaq and Cboe, pulled with yfinance in Google Colab:
{len(comp):,} companies with financial statements. Duplicate share classes count once. Excluded by design:
{", ".join(EXCLUDE)} (my 60 Second Pitch company; an energy stock, so outside these sectors anyway).

**Why these measures suit consumer companies.** Retailers, restaurants, automakers and homebuilders carry large
inventories, receivables and leases, so accrual measures (STA, SNOA, Beneish) catch earnings that run ahead of
cash. Discretionary spending is cyclical and many firms are heavily indebted, so Altman Z screens out distress.
Brand strength and pricing power show up in gross profitability. Staples are steadier, which makes them a useful
contrast on the Distributions page.

**Step 1 · Forensic accounting** (a company is removed when it raises more red flags than allowed)
- Beneish M = −4.84 + 0.920 DSRI + 0.528 GMI + 0.404 AQI + 0.892 SGI + 0.115 DEPI − 0.172 SGAI + 4.679 TATA − 0.327 LVGI; PMAN = Φ(M)
- Altman Z = 1.2 WC/TA + 1.4 RE/TA + 3.3 EBIT/TA + 0.6 MVE/TL + 1.0 Sales/TA
- STA = (Net income − Operating cash flow) / Total assets
- SNOA = (Operating assets − Operating liabilities) / Lagged total assets, where operating assets = total assets − cash
  and operating liabilities = total assets − total debt − minority interest − preferred stock − common equity

**Step 2 · Valuation** (percentile ranks, average of at least two)
- Book-to-market = Common equity / Market cap · Earnings yield = EBIT / Enterprise value ·
  FCF yield = (Operating cash flow − Capex) / Enterprise value, with EV = Market cap + Total debt − Cash

**Step 3 · Quality** (percentile ranks among the cheap survivors, average of at least two)
- GPA = Gross profit / Total assets (higher) · ROA = Net income / Total assets (higher) · STA (lower) · SNOA (lower)

**Step 4 · Signals** (percentile ranks, average of what is available)
- 01 Share actions: % change in shares outstanding over the year (buybacks score high, issuance low)
- 02 Insider trades: net % change in insider holdings over the last 6 months (Yahoo)
- 03 Activist filings: Schedule 13D filings about the company in the last 24 months (SEC EDGAR)
- 04 Short interest: % of float sold short (high short interest scores low)

**Final score** = weighted average of the value, quality and signal scores (weights in the sidebar). When a
score is missing, its weight is spread over the others.

**Backtest.** At each monthly or quarterly rebalance, only statements at least N months past fiscal year end are
used (default 4), so nothing is known before it was public. Market cap on past dates = split-adjusted price ×
today's shares outstanding. The top N stocks are held equally weighted until the next rebalance; returns include
dividends. Benchmarks: equal-weighted universe, XLY, XLP and SPY.

**Missing data.** Nothing is filled with zero except minority interest and preferred stock. A missing measure
never raises a red flag; scores need at least two of their inputs. Negative book equity leaves B/M missing.
Valuation and Altman Z are only calculated for companies reporting in US dollars.

**Limitations.** About four years of annual statements from Yahoo; survivorship bias (today's companies only);
insider, activist and short-interest data are current snapshots, so the backtest can't use them.
""")
    cov = fund.groupby("ticker").tail(1)[["STA", "SNOA", "M_score", "z_base", "GPA", "ROA", "share_change"]].notna().sum()
    cov = pd.concat([cov.rename({"z_base": "Altman_Z (excl. market term)"}),
                     comp[["short_pct_float", "insider_net_pct_6m", "activist_13d_24m"]].notna().sum()])
    st.markdown("#### Data coverage (companies with a value, latest year)")
    st.dataframe(cov.rename("Companies").to_frame(), width="stretch")
