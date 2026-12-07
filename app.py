"""Beyond Goals and Assists: Team 5 front end (Streamlit + Plotly).
Numbers are the printed outputs of the team notebooks. If the notebooks export results to ./results/*.csv
(see the export cell), the app uses those instead, so it follows the notebooks."""
import os
import requests
from datetime import datetime, timezone
from html import escape
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Beyond Goals and Assists", page_icon="⚽", layout="wide")
BLACK, GREEN, MID, LIME, OFF, GREY, ORANGE = "#101820", "#192A35", "#304754", "#B8F34B", "#F5F7FA", "#A9BAC4", "#FFB45B"

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@600;700&family=Inter:wght@400;500;600&display=swap');
html, body, [class*="css"] {{ font-family: 'Inter', sans-serif; }}
.stApp {{ background: {BLACK}; color: {OFF}; }}
#MainMenu, footer, header {{ visibility: hidden; }}
.block-container {{ padding-top: 1.2rem; max-width: 1250px; }}
h1, h2, h3 {{ font-family: 'Barlow Condensed', 'Arial Narrow', sans-serif !important; text-transform: uppercase; letter-spacing: .01em; color: {OFF}; }}
.hero {{ position: relative; overflow:hidden; padding: 42px 32px; border: 1px solid #426b54; border-radius: 18px; background: linear-gradient(90deg, #10251e 0%, #10251ee8 48%, #10251e30 100%), repeating-linear-gradient(90deg,#23563b 0px,#23563b 75px,#2b6546 75px,#2b6546 150px); }}
.hero:after {{ content:''; position:absolute; right:-60px; top:12%; width:38%; height:76%; border:2px solid #ffffff44; border-radius:4px; pointer-events:none; }}
.hero h1, .hero p, .hero .kicker {{ position:relative; z-index:1; }}
.kpi {{ background:#192a35; border-radius:8px; min-height:80px; padding:14px !important; }}
[data-testid="stSidebar"] {{ background:#14212a; }}
[data-testid="stMetric"] {{ background:#192a35; padding:14px; border-radius:10px; }}
.hero h1 {{ font-size: clamp(46px, 7vw, 96px); line-height: .9; margin: 0; font-weight: 700; }}
.hero p {{ color: {GREY}; max-width: 56ch; font-size: 18px; margin: 16px 0 0; }}
.kicker {{ font: 600 12px 'Inter'; letter-spacing: .2em; text-transform: uppercase; color: {LIME}; }}
.kpi {{ border-left: 3px solid {LIME}; padding: 4px 0 4px 14px; }}
.kpi b {{ display: block; font: 700 44px/1 'Barlow Condensed'; color: {LIME}; }}
.kpi span {{ color: {GREY}; font-size: 13px; }}
.big {{ font: 700 84px/.9 'Barlow Condensed'; color: {LIME}; }}
.cap {{ color: {GREY}; font-size: 14px; margin-top: 6px; }}
.panel {{ background: {GREEN}; padding: 18px 20px; border-left: 4px solid {LIME}; margin: 6px 0 14px; }}
.note {{ color: {GREY}; font-size: 12.5px; }}
.stTabs [data-baseweb="tab-list"] {{ gap: 6px; border-bottom: 1px solid {MID}; }}
.stTabs [data-baseweb="tab"] {{ font: 700 22px 'Barlow Condensed'; text-transform: uppercase; color: {GREY}; padding: 8px 18px; }}
.stTabs [aria-selected="true"] {{ color: {LIME}; }}
[data-testid="stRadio"] label p, [data-testid="stSelectbox"] label p, [data-testid="stMultiSelect"] label p {{ color: {GREY}; }}
</style>""", unsafe_allow_html=True)

LAYOUT = dict(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(family="Inter", color=OFF, size=13),
              margin=dict(l=10, r=10, t=30, b=10), legend=dict(orientation="h", y=1.08, x=0, bgcolor="rgba(0,0,0,0)"),
              xaxis=dict(gridcolor=MID, zeroline=False), yaxis=dict(gridcolor=MID, zeroline=False))

def fig_(f, h=420):
    f.update_layout(height=h, **LAYOUT); return f

def show(f):
    try: st.plotly_chart(f, width="stretch")
    except TypeError: st.plotly_chart(f, use_container_width=True)

def table(d):
    try: st.dataframe(d, width="stretch", hide_index=True)
    except TypeError: st.dataframe(d, use_container_width=True, hide_index=True)

def load(name, fallback):
    p = os.path.join("results", name)
    return pd.read_csv(p) if os.path.exists(p) else fallback

# ------------------------------------------------------------------ data
POS = pd.DataFrame({"Position": ["Defenders", "Midfielders", "Forwards"], "Passes": [32.43, 26.42, 19.78],
                    "Carries": [22.73, 22.24, 20.04], "Pressures": [7.50, 11.43, 11.51]})
PROG = pd.DataFrame([("Messi", 6005, 4414), ("Piqué", 7143, 2532), ("Busquets", 6548, 1067), ("Xavi", 5661, 1597), ("Iniesta", 4608, 1987),
                     ("Mascherano", 4642, 1201), ("Alves", 3109, 1521), ("Alba", 3584, 888), ("Valdés", 3891, 100), ("ter Stegen", 3275, 165)],
                    columns=["Player", "Passes", "Carries"])
ZONES = pd.DataFrame([(0, 4, 30643), (0, 3, 27636), (1, 4, 24670), (4, 2, 23757), (5, 2, 23647), (5, 5, 22624), (4, 5, 22342), (3, 2, 22111),
                      (2, 2, 21887), (1, 3, 21247), (5, 1, 20899), (2, 5, 20528), (3, 5, 20477), (7, 7, 20216), (5, 6, 20193)], columns=["xz", "yz", "n"])
VOL = pd.DataFrame([("Piqué", 8735, 7133, 81.66), ("Messi", 8733, 6004, 68.75), ("Busquets", 8003, 6546, 81.79), ("Xavi", 6859, 5657, 82.48),
                    ("Iniesta", 5829, 4605, 79.0), ("Valdés", 5615, 3889, 69.26), ("Mascherano", 5520, 4638, 84.02), ("Alba", 4752, 3583, 75.4),
                    ("Alves", 4478, 3106, 69.36), ("ter Stegen", 4129, 3272, 79.24)], columns=["Player", "Attempts", "Completed", "Rate"])
ENTRY = pd.DataFrame([("Messi", 3106, 3310), ("Xavi", 2810, 823), ("Iniesta", 2312, 1113), ("Busquets", 2743, 440), ("Alves", 1251, 848),
                      ("Piqué", 1387, 249), ("Alba", 1167, 400), ("Rakitić", 1138, 370), ("Mascherano", 1123, 156), ("Fàbregas", 900, 274)],
                     columns=["Player", "Passes", "Carries"])
SCORE = load("scoreboard.csv", pd.DataFrame({"Model": ["Gradient boosting", "Random forest", "Logistic regression"],
                                             "AUC": [.9071, .9062, .8730], "PR-AUC": [.6323, .6212, .4588], "Brier (raw)": [.1196, .1286, .1563]}))
IMP = load("importance.csv", pd.DataFrame({"feature": ["max_x", "pass_completion", "n_players", "n_actions", "n_crosses", "directness", "n_carries",
                                                       "duration_sec", "n_progressive", "pct_under_pressure"],
                                           "Gradient boosting": [.2201, .0930, .0293, .0124, .0123, .0120, .0116, .0094, .0077, .0060],
                                           "Logistic regression": [.1899, .0574, .0021, .0025, .0082, 0, .1012, .0580, .0103, .0067],
                                           "Random forest": [.1188, .0706, .0048, .0007, .0116, .0011, .0016, .0010, .0039, .0015]}))
_rf = os.path.join("results", "importance_rf.csv")
if os.path.exists(_rf) and "Random forest" not in IMP.columns:
    IMP = IMP.merge(pd.read_csv(_rf), on="feature", how="left")
_rs = os.path.join("results", "rf_scores.csv")
if os.path.exists(_rs) and "Random forest" not in set(SCORE["Model"]):
    SCORE = pd.concat([SCORE, pd.read_csv(_rs)], ignore_index=True)
CROSS = load("cross.csv", pd.DataFrame({"Train": ["Women's", "Women's", "Men's", "Men's"], "Test": ["Women's (own)", "Men's", "Men's (own)", "Women's"],
                                        "GBT AUC": [.9087, .8970, .9056, .9017], "LR AUC": [.8798, .8567, .8682, .8740]}))
HID = load("hidden.csv", pd.DataFrame([("Ivana Andrés", "Spain W", "Defender", 272, 7.21, 3.75), ("Aymeric Laporte", "Spain", "Defender", 316, 6.83, 3.37),
                                       ("Joshua Kimmich", "Germany", "Midfielder", 294, 7.59, 3.25), ("Rodri", "Spain", "Defender", 413, 6.71, 3.24),
                                       ("Oihane Hernández", "Spain W", "Defender", 340, 6.52, 3.06), ("Irene Paredes", "Spain W", "Defender", 707, 6.34, 2.88),
                                       ("Jamal Musiala", "Germany", "Midfielder", 274, 7.17, 2.83), ("Christian Eriksen", "Denmark", "Midfielder", 290, 7.07, 2.73)],
                                      columns=["Player", "Team", "Role", "Minutes", "Credit per 90", "Vs role median"]))

# ------------------------------------------------------------------ hero
st.markdown("""<div class="hero"><div class="kicker">⚽ FOOTBALL INTELLIGENCE / TEAM 5 · QST843</div>
<h1>Beyond goals<br>and assists</h1>
<p>What passing, carrying and pressing say about player contribution, and what predicts a possession ending in a shot.</p></div>""", unsafe_allow_html=True)
st.write("")
k = st.columns(5)
for c, (n, l) in zip(k, [("13,683,580", "events"), ("3,926", "matches"), ("9,306", "players"), ("19", "competitions"), ("23,078", "ML possessions")]):
    c.markdown(f'<div class="kpi"><b>{n}</b><span>{l}</span></div>', unsafe_allow_html=True)
st.write("")

page = st.radio("Explore the platform", ["Match centre", "Tactical analysis", "Model lab", "Player scouting"], index=1, horizontal=True, label_visibility="collapsed")


# ------------------------------------------------------------------ MATCH CENTRE
@st.cache_data(ttl=300, show_spinner=False)
def football_data(endpoint, params, _key):
    response = requests.get("https://v3.football.api-sports.io/" + endpoint,
                            headers={"x-apisports-key": _key}, params=params, timeout=12)
    response.raise_for_status()
    payload = response.json()
    if payload.get("errors"):
        raise ValueError("The provider returned an error. Check API access and daily quota.")
    return payload.get("response", []), datetime.now(timezone.utc).strftime("%H:%M UTC")


def match_centre():
    st.markdown('<div class="kicker">MATCHDAY / LIVE FEED</div>', unsafe_allow_html=True)
    st.header("The match centre")
    st.caption("Live provider data is separate from historical StatsBomb research. No live model predictions are generated.")
    try:
        key = st.secrets.get("FOOTBALL_API_KEY", "")
    except FileNotFoundError:
        key = ""
    key = key or os.getenv("FOOTBALL_API_KEY", "")
    if not key:
        st.info("Live feed is not connected yet. Add FOOTBALL_API_KEY in Streamlit secrets to activate it. Historical analysis is available in the other sections.")
        return
    auto = st.checkbox("Auto-refresh every 5 minutes", value=False)
    st.caption("Free plan: 100 requests/day across the app. Auto-refresh is optional; match statistics use additional requests.")

    @st.fragment(run_every="5m" if auto else None)
    def feed():
        if st.button("Refresh match list"):
            # Cached requests protect the shared daily quota.
            st.toast("Checking feed (5-minute cache).")
        try:
            games, updated = football_data("fixtures", {"live": "all"}, key)
        except (requests.RequestException, ValueError):
            st.warning("Live feed unavailable. Check the API key, plan coverage or daily quota.")
            return
        st.caption("Last fetched: " + updated + " · API-Football · Provider coverage and delays may vary")
        if not games:
            st.info("No live matches returned right now. Check again later or browse historical analysis.")
            return
        leagues = sorted({g["league"]["name"] + " · " + g["league"]["country"] for g in games})
        league = st.selectbox("Competition", ["All competitions"] + leagues)
        filtered = [g for g in games if league == "All competitions" or g["league"]["name"] + " · " + g["league"]["country"] == league]
        by_id = {g["fixture"]["id"]: g for g in filtered}
        chosen = st.selectbox("Select a match", list(by_id), format_func=lambda i: by_id[i]["teams"]["home"]["name"] + " vs " + by_id[i]["teams"]["away"]["name"])
        g = by_id[chosen]
        h, a = g["teams"]["home"], g["teams"]["away"]
        status = g["fixture"]["status"]
        cols = st.columns([1, 2, 1])
        for col, team in [(cols[0], h), (cols[2], a)]:
            with col:
                if team.get("logo"):
                    st.image(team["logo"], width=72)
                st.subheader(team["name"])
        with cols[1]:
            home, away = g["goals"]["home"], g["goals"]["away"]
            st.markdown(f'<div style="text-align:center;background:#192a35;border-radius:12px;padding:18px"><div class="kicker">{escape(str(status.get("long", "")))} · {escape(str(status.get("elapsed") or "–"))} min</div><div class="big">{home if home is not None else "–"} : {away if away is not None else "–"}</div></div>', unsafe_allow_html=True)
        if st.checkbox("Show match statistics", key="show_live_stats"):
            try:
                stats, stat_time = football_data("fixtures/statistics", {"fixture": chosen}, key)
            except (requests.RequestException, ValueError):
                st.warning("Statistics unavailable from the provider.")
                return
            st.caption("Statistics fetched: " + stat_time)
            lookup = {item["team"]["id"]: {v["type"]: v["value"] for v in item["statistics"]} for item in stats}
            if not lookup:
                st.info("Statistics are not available for this match yet.")
                return
            fields = ["Ball Possession", "Total Shots", "Shots on Goal", "Total passes", "Passes accurate", "Corner Kicks", "expected_goals"]
            def val(team, field):
                v = lookup.get(team["id"], {}).get(field)
                return "—" if v is None else str(v)
            rows = [{"Statistic": f, "Home": val(h,f), "Away": val(a,f)} for f in fields]
            table(pd.DataFrame(rows))
    feed()
    st.caption("Live data supplied by API-Football (API-Sports).")

if page == "Match centre":
    match_centre()

# ------------------------------------------------------------------ EDA
if page == "Tactical analysis":
    st.markdown('<div class="kicker">EDA 1 · Position profiles</div>', unsafe_allow_html=True)
    st.header("Roles shape what players do")
    c1, c2 = st.columns([1.7, 1])
    with c1:
        acts = st.multiselect("Actions", ["Passes", "Carries", "Pressures"], default=["Passes", "Carries", "Pressures"])
        f = go.Figure([go.Bar(name=a, x=POS["Position"], y=POS[a], marker_color=col, text=POS[a].map("{:.1f}%".format), textposition="outside")
                       for a, col in zip(["Passes", "Carries", "Pressures"], [LIME, OFF, ORANGE]) if a in acts])
        f.update_layout(barmode="group", yaxis_title="% of group's events"); show(fig_(f))
    with c2:
        st.markdown('<div class="big">32.4%</div><div class="cap">of defenders\' events are passes</div>', unsafe_allow_html=True)
        st.markdown('<div class="big" style="color:#F4F5F0;margin-top:18px">11.5%</div><div class="cap">of forwards\' events are pressures, against 7.5% for defenders</div>', unsafe_allow_html=True)

    st.markdown('<div class="kicker" style="margin-top:30px">EDA 2 · Ball progression</div>', unsafe_allow_html=True)
    st.header("Who moves the ball forward?")
    sort = st.radio("Sort by", ["Total", "Share by carry"], horizontal=True)
    d = PROG.assign(Total=PROG.Passes + PROG.Carries, Share=PROG.Carries / (PROG.Passes + PROG.Carries))
    d = d.sort_values("Total" if sort == "Total" else "Share", ascending=True)
    f = go.Figure([go.Bar(name="Progressive passes", y=d.Player, x=d.Passes, orientation="h", marker_color=LIME),
                   go.Bar(name="Progressive carries", y=d.Player, x=d.Carries, orientation="h", marker_color=ORANGE,
                          text=d.Total.map("{:,}".format), textposition="outside", cliponaxis=False)])
    f.update_layout(barmode="stack"); show(fig_(f, 460))
    st.markdown('<div class="note">Completed passes and carries that move the ball 10+ units forward. Totals, not per 90: players with more matches in the data pile up more actions. 887,362 progressive passes and 312,890 carries overall.</div>', unsafe_allow_html=True)

    st.markdown('<div class="kicker" style="margin-top:30px">EDA 3 · Where it starts</div>', unsafe_allow_html=True)
    st.header("Progression begins deep")
    z = ZONES.copy()
    f = go.Figure()
    for xs, ys, kw in [([0, 120, 120, 0, 0], [0, 0, 80, 80, 0], {}), ([60, 60], [0, 80], {}), ([0, 18, 18, 0], [18, 18, 62, 62], {}), ([120, 102, 102, 120], [18, 18, 62, 62], {}),
                       ([0, 6, 6, 0], [30, 30, 50, 50], {}), ([120, 114, 114, 120], [30, 30, 50, 50], {})]:
        f.add_trace(go.Scatter(x=xs, y=ys, mode="lines", line=dict(color=GREY, width=1.2), hoverinfo="skip", showlegend=False))
    import math
    f.add_trace(go.Scatter(x=[60 + 10 * math.cos(t / 30 * 2 * math.pi) for t in range(31)], y=[40 + 10 * math.sin(t / 30 * 2 * math.pi) for t in range(31)],
                           mode="lines", line=dict(color=GREY, width=1.2), hoverinfo="skip", showlegend=False))
    mx = z.n.max()
    for _, r in z.iterrows():
        f.add_shape(type="rect", x0=r.xz * 10, x1=r.xz * 10 + 10, y0=r.yz * 10, y1=r.yz * 10 + 10, fillcolor=LIME, opacity=0.25 + 0.75 * (r.n - 20000) / (mx - 20000), line=dict(color=BLACK, width=1))
    f.add_trace(go.Scatter(x=z.xz * 10 + 5, y=z.yz * 10 + 5, mode="text", text=(z.n / 1000).map("{:.1f}k".format), textfont=dict(color=BLACK, size=12),
                           customdata=z.n, hovertemplate="x %{x:.0f}, y %{y:.0f}<br>%{customdata:,} actions<extra></extra>", showlegend=False))
    f.update_layout(xaxis=dict(visible=False, range=[-2, 122]), yaxis=dict(visible=False, range=[-2, 82], scaleanchor="x"))
    f.update_layout(height=520, **{k: v for k, v in LAYOUT.items() if k not in ("xaxis", "yaxis")}, xaxis_visible=False, yaxis_visible=False)
    f.update_xaxes(range=[-2, 122], visible=False); f.update_yaxes(range=[-2, 82], visible=False, scaleanchor="x")
    a, b = st.columns([2, 1])
    with a:
        show(f)
    b.markdown('<div class="big">30,643</div><div class="cap">actions start in the busiest cell: x 0-10, y 40-50, next to the own goal</div>', unsafe_allow_html=True)
    b.markdown('<div class="note" style="margin-top:14px">The 15 busiest of 96 ten-by-ten cells. Attack runs left to right. Cells near the opponent\'s goal are paler partly by design: a 10-unit gain needs room.</div>', unsafe_allow_html=True)

    st.markdown('<div class="kicker" style="margin-top:30px">EDA 4 · Volume and accuracy</div>', unsafe_allow_html=True)
    st.header("Attempts tell half the story")
    f = go.Figure(go.Scatter(x=VOL.Attempts, y=VOL.Rate, mode="markers+text", text=VOL.Player, textposition="middle right",
                             marker=dict(size=15, color=VOL.Rate, colorscale=[[0, ORANGE], [.5, GREY], [1, LIME]]),
                             customdata=VOL.Completed, hovertemplate="%{text}<br>%{x:,} attempts, %{customdata:,} completed<br>%{y:.1f}%<extra></extra>"))
    f.update_layout(xaxis_title="Progressive pass attempts", yaxis_title="Completion rate (%)", xaxis_range=[3500, 10500]); show(fig_(f, 430))

    st.markdown('<div class="kicker" style="margin-top:30px">EDA 5 · Final third</div>', unsafe_allow_html=True)
    st.header("Two ways into the final third")
    e = ENTRY.assign(T=ENTRY.Passes + ENTRY.Carries).sort_values("T")
    f = go.Figure([go.Bar(name="By pass", y=e.Player, x=e.Passes, orientation="h", marker_color=LIME),
                   go.Bar(name="By carry", y=e.Player, x=e.Carries, orientation="h", marker_color=ORANGE, text=e["T"].map("{:,}".format), textposition="outside", cliponaxis=False)])
    f.update_layout(barmode="stack"); show(fig_(f, 460))
    st.markdown('<div class="note">Entry = start x below 80, end x 80 or more. 243,769 entries by pass, 116,020 by carry. Messi is the only player in the top ten who enters more by carrying.</div>', unsafe_allow_html=True)

# ------------------------------------------------------------------ MODEL LAB
if page == "Model lab":
    st.markdown('<div class="kicker">Machine learning</div>', unsafe_allow_html=True)
    st.header("Which possessions end in a shot?")
    c1, c2 = st.columns([1, 2])
    c1.markdown('<div class="big" style="font-size:130px">11.2%</div><div class="cap">of 23,078 possessions end in a shot, in both tournaments. 128 World Cup matches; 18,356 train and 4,722 test possessions, split by match. Shot weight 7.95.</div>', unsafe_allow_html=True)
    with c2:
        metric = st.radio("Metric", ["AUC", "PR-AUC", "Brier (raw)"], horizontal=True)
        d = SCORE.sort_values(metric, ascending=(metric == "Brier (raw)"))
        note = {"AUC": "Higher is better. 0.5 is guessing.", "PR-AUC": "Higher is better. Baseline is the shot rate, 0.1125.", "Brier (raw)": "Lower is better. Raw = weighted probabilities."}[metric]
        f = go.Figure(go.Bar(y=d.Model, x=d[metric], orientation="h", marker_color=[LIME, GREY, ORANGE][:len(d)] if metric != "Brier (raw)" else [LIME, GREY, ORANGE][:len(d)],
                             text=d[metric].map("{:.4f}".format), textposition="outside", cliponaxis=False))
        f.update_layout(yaxis=dict(autorange="reversed", gridcolor=MID)); show(fig_(f, 260))
        st.markdown(f'<div class="note">{note} Test matches, scored once.</div>', unsafe_allow_html=True)
    st.markdown('<div class="panel">GBT leads logistic regression by 0.034 AUC. GBT and random forest are 0.0009 apart: effectively a tie. The team rule is to keep the simpler model inside 0.01 AUC, and Allison\'s notebook says RF wins ties; the player credit currently uses GBT.</div>', unsafe_allow_html=True)

    st.markdown('<div class="kicker" style="margin-top:20px">What predicts a shot</div>', unsafe_allow_html=True)
    st.header("Reaching the box matters most")
    models = [c for c in IMP.columns if c != "feature"]
    pick = st.multiselect("Models", models, default=[m for m in ["Gradient boosting", "Random forest"] if m in models])
    top = st.slider("Features shown", 1, min(15, len(IMP)), min(8, len(IMP))) if len(IMP) > 1 else len(IMP)
    base = IMP.sort_values(pick[0] if pick else models[0], ascending=False).head(top).iloc[::-1]
    f = go.Figure([go.Bar(name=m, y=base.feature, x=base[m], orientation="h", marker_color=c) for m, c in zip(pick, [LIME, GREY, ORANGE])])
    f.update_layout(barmode="group", xaxis_title="AUC lost when the feature is shuffled"); show(fig_(f, 480))

    st.markdown('<div class="kicker" style="margin-top:20px">Stress tests</div>', unsafe_allow_html=True)
    st.header("Is it leaking? Does it travel?")
    a, b = st.columns(2)
    with a:
        lk = pd.DataFrame({"Model": ["Gradient boosting", "Random forest", "Logistic regression"], "With max_x": [.9071, .9062, .8730], "Without max_x": [.8979, .8865, .8533]})
        f = go.Figure([go.Bar(name="With max_x", x=lk.Model, y=lk["With max_x"], marker_color=LIME, text=lk["With max_x"].map("{:.3f}".format), textposition="outside"),
                       go.Bar(name="Without max_x", x=lk.Model, y=lk["Without max_x"], marker_color=GREY, text=lk["Without max_x"].map("{:.3f}".format), textposition="outside")])
        f.update_layout(barmode="group", yaxis_range=[.8, .93], yaxis_title="Test AUC"); show(fig_(f, 360))
        st.markdown('<div class="note">Dropping max_x costs the trees 0.01 to 0.02 AUC. GBT without it (0.898) still beats LR with it (0.873).</div>', unsafe_allow_html=True)
    with b:
        c = CROSS.copy(); c["Route"] = c["Train"] + " → " + c["Test"]
        f = go.Figure([go.Bar(name="GBT", x=c.Route, y=c["GBT AUC"], marker_color=LIME, text=c["GBT AUC"].map("{:.3f}".format), textposition="outside"),
                       go.Bar(name="LR", x=c.Route, y=c["LR AUC"], marker_color=ORANGE, text=c["LR AUC"].map("{:.3f}".format), textposition="outside")])
        f.update_layout(barmode="group", yaxis_range=[.8, .94], yaxis_title="Test AUC"); show(fig_(f, 360))
        st.markdown('<div class="note">Train on one tournament, test on the other. GBT stays between 0.897 and 0.909.</div>', unsafe_allow_html=True)
    x = st.columns(3)
    x[0].markdown('<div class="panel"><b>Calibration error</b><br>Raw: GBT 0.171, LR 0.225<br>Corrected: GBT 0.0148, LR 0.0095</div>', unsafe_allow_html=True)
    x[1].markdown('<div class="panel"><b>Confident misses (GBT)</b><br>0 of 531 test shot possessions rated in the bottom 25%</div>', unsafe_allow_html=True)
    x[2].markdown('<div class="panel"><b>xG regressor</b><br>R² 0.144, rank correlation with P(shot) 0.691, 60% top-10% overlap</div>', unsafe_allow_html=True)

# ------------------------------------------------------------------ PLAYERS
if page == "Player scouting":
    st.markdown('<div class="kicker">From model to players</div>', unsafe_allow_html=True)
    st.header("Dangerous possessions without the goals")
    st.markdown('<div class="note">Each player gets the GBT\'s shot probability for every possession they touch, per 90 minutes, compared with their position\'s median. All players shown have zero goals and zero assists. Training-match possessions were scored by a model that saw them, so read this as a ranking, not exact chances.</div>', unsafe_allow_html=True)
    roles = st.multiselect("Role", sorted(HID["Role"].unique()), default=sorted(HID["Role"].unique()))
    h = HID[HID["Role"].isin(roles)].sort_values("Vs role median", ascending=False)
    f = go.Figure(go.Bar(y=h.Player, x=h["Vs role median"], orientation="h", marker_color=LIME, text=h["Vs role median"].map("+{:.2f}".format), textposition="outside",
                         customdata=h[["Team", "Minutes", "Credit per 90"]], hovertemplate="%{y}<br>%{customdata[0]}, %{customdata[1]} min<br>credit %{customdata[2]:.2f} per 90<extra></extra>"))
    f.update_layout(yaxis=dict(autorange="reversed", gridcolor=MID), xaxis_title="Credit per 90 above position median"); show(fig_(f, 420))
    table(h)

st.markdown('<div class="note" style="margin-top:30px">Data: StatsBomb Open Data. EDA charts use the full cleaned dataset (3,926 matches); ML results use the 128-match World Cup 2022 and Women\'s World Cup 2023 run. Team 5: Xiaoyan Wang, Yiheng Chen, Michael Lee, Allison Kramer, Athila Koli, Yashaswini Reddy Vari.</div>', unsafe_allow_html=True)
