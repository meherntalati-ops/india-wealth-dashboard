import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="India private wealth competition", layout="wide")
D = __import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), 'data') + '/'
facts = pd.read_csv(D + "facts.csv")
derived = pd.read_csv(D + "derived.csv")
firms = pd.read_csv(D + "firms.csv")
score = pd.read_csv(D + "scorecard.csv")
cov = pd.read_csv(D + "coverage.csv")
conf = pd.read_csv(D + "conflicts.csv")
market = pd.read_csv(D + "market.csv")
src = pd.read_csv(D + "sources.csv")

ORDER = ["360 ONE", "Nuvama", "Anand Rathi Wealth", "Motilal Oswal PWM", "Kotak Private", "InCred Wealth"]
COL = dict(zip(ORDER, ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd", "#8c564b"]))


def fmt(x):
    s = f"{int(round(x)):,}"
    head, tail = s[:-3].replace(",", ""), s[-3:]
    if not head:
        return s
    parts = []
    while len(head) > 2:
        parts.insert(0, head[-2:]); head = head[:-2]
    if head:
        parts.insert(0, head)
    return ",".join(parts) + "," + tail


def fact(firm, key):
    r = facts[(facts.firm == firm) & (facts.metric_key == key)]
    return r.iloc[0] if len(r) else None


st.title("India private wealth: six players, side by side")
st.caption("Latest quarter is Q2 FY27 (July to September 2026). Every figure traces to a source listed at the bottom. Nothing is estimated.")
st.warning(
    "**Read this first: the six firms do not measure the same thing.**\n\n"
    "1. There is no single market total for Indian private wealth, so market share cannot be computed honestly. This page shows growth, flows and coverage instead.\n"
    "2. Headline AUM differs: 360 ONE counts fee-earning wealth AUM; Nuvama counts all wealth client assets; Anand Rathi counts total AUM; Motilal rounds a total; "
    "Kotak reports relationship value that includes loans and deposits; InCred's figure is company-stated.\n"
    "3. Kotak Private is a bank division and InCred Wealth sits inside a lender that listed on 16 Dec 2026, so neither gives clean wealth profit figures."
)

# snapshot
rows = []
for _, f in firms.iterrows():
    h = fact(f.firm, "headline_aum")
    v = None if h is None or pd.isna(h.value) else float(h.value)
    cp = None if h is None or pd.isna(h.change_pct) else float(h.change_pct)
    growth = "Not disclosed"
    if cp is not None:
        growth = f"{cp:+.1f}%" + (" YoY" if h.change_basis == "YoY" else " over two quarters (Mar to Sep 2026)")
    approx = "About " if f.firm in ("Motilal Oswal PWM", "InCred Wealth") else ""
    rows.append({"Firm": f.firm, "Structure": f.structure, "Headline measure": f.headline_measure,
                 "Level": "Not disclosed" if v is None else f"{approx}Rs {fmt(v)} cr",
                 "Growth": growth, "Confidence": h.confidence if h is not None else "n/a"})
st.header("Peer snapshot")
st.dataframe(pd.DataFrame(rows), hide_index=True, width='stretch')

# growth
st.header("Who is growing fastest?")
st.caption("Year-on-year growth in each firm's own headline wealth measure. Dashed line: growth of India's high-net-worth wealth pool (Capgemini, 2025). Kotak and InCred are left out: Kotak gives two quarters of change only, InCred no prior year.")
g = facts[(facts.metric_key == "headline_aum") & (facts.change_basis == "YoY")].dropna(subset=["change_pct"]).sort_values("change_pct")
bench = float(market[market.metric == "India HNWI wealth growth"].value.iloc[0])
fig = go.Figure(go.Bar(x=g.change_pct, y=g.firm, orientation="h", marker_color=[COL[x] for x in g.firm],
                       text=[f"{v:+.1f}%" for v in g.change_pct], textposition="outside",
                       hovertext=[f"{m} (confidence: {c})" for m, c in zip(g.metric, g.confidence)]))
fig.add_vline(x=bench, line_dash="dash", annotation_text=f"HNWI wealth pool {bench:+.1f}%")
fig.update_layout(height=320, xaxis_title="% YoY", margin=dict(l=10, r=40, t=10, b=10))
st.plotly_chart(fig, width='stretch')

# flows
st.header("Who is attracting new money?")
st.caption("Net new money in the quarter as a share of closing assets. Bases differ (see notes). Motilal and Kotak give no rupee flow figure.")
names = {"d1": ("360 ONE", "360 ONE (wealth ARR)"), "d2": ("Nuvama", "Nuvama Private (ARR)"),
         "d3": ("Nuvama", "Nuvama Wealth (managed products)"), "d4": ("Anand Rathi Wealth", "Anand Rathi Wealth (total)")}
fl = derived[derived.derived_id.isin(names)].copy()
fl["label"] = fl.derived_id.map(lambda i: names[i][1]); fl["firm2"] = fl.derived_id.map(lambda i: names[i][0])
fl = fl.sort_values("value")
fig = go.Figure(go.Bar(x=fl.value, y=fl.label, orientation="h", marker_color=[COL[x] for x in fl.firm2],
                       text=[f"{v:.1f}%" for v in fl.value], textposition="outside", hovertext=fl.formula))
fig.update_layout(height=300, xaxis_title="% of closing assets in one quarter", margin=dict(l=10, r=40, t=10, b=10))
st.plotly_chart(fig, width='stretch')

# profit
st.header("Is growth turning into profit?")
st.caption("YoY growth. Revenue and profit are group-level for 360 ONE and Nuvama, wealth-only for Anand Rathi. Motilal gives profit growth only. Nuvama's headline is operating profit; Anand Rathi's is adjusted profit.")
spec = [("360 ONE", "revenue", "profit", "profit"), ("Nuvama", "group_revenue", "profit", "profit_reported"),
        ("Anand Rathi Wealth", "revenue", "profit", "profit_reported"), ("Motilal Oswal PWM", None, "profit", "profit")]
def cp(firm, key):
    r = fact(firm, key) if key else None
    return None if r is None or pd.isna(r.change_pct) else float(r.change_pct)
fig = go.Figure()
for label, idx in [("Revenue growth", 1), ("Profit growth (headline basis)", 2), ("Reported profit growth", 3)]:
    xs = [cp(s[0], s[idx]) for s in spec]
    fig.add_bar(name=label, x=[s[0] for s in spec], y=xs, text=[None if v is None else f"{v:+.1f}%" for v in xs], textposition="outside")
fig.update_layout(barmode="group", height=360, yaxis_title="% YoY", margin=dict(l=10, r=10, t=10, b=10))
st.plotly_chart(fig, width='stretch')

# capacity
st.header("Capacity: people and clients")
def show(firm, key, suffix=""):
    r = fact(firm, key)
    if r is None or pd.isna(r.value):
        return "Not disclosed"
    t = fmt(float(r.value)) + suffix
    return t if r.confidence == "High" else f"{t} ({r.confidence.lower()} confidence)"
cap = [{"Firm": f, "Relationship managers": show(f, "rms"), "Client families": show(f, "families"),
        "AUM per RM": "250 cr (derived from company-stated figures)" if f == "InCred Wealth" else show(f, "aum_per_rm", " cr")} for f in ORDER]
st.dataframe(pd.DataFrame(cap), hide_index=True, width='stretch')

# scorecard
st.header("What each is doing right, and what to watch")
st.caption("Each point is tied to a number or company statement. The tag says whether it is a fact, a company claim, a derived calculation or an inference. The verdicts are an analyst's reading of the facts.")
pick = st.radio("Firm", ORDER, horizontal=True)
c1, c2 = st.columns(2)
for col, (verdict, title) in zip((c1, c2), (("Doing right", "Doing right"), ("Watch-out", "What to watch"))):
    with col:
        st.subheader(title)
        for _, r in score[(score.firm == pick) & (score.verdict == verdict)].iterrows():
            st.markdown(f"**{r.theme}**  \n{r.finding}  \n`{r.evidence_type}` · Sources: {r.source_ids.replace(';', ', ')}")

# coverage
st.header("How much could be verified")
st.caption("Found in a primary document (company filing, deck or website), only in secondary coverage, found but sources disagree, or not found.")
pv = cov.pivot(index="firm", columns="metric", values="status").reindex(ORDER)
pv = pv[list(dict.fromkeys(cov.metric))]
shade = {"Primary": "background-color:#c8e6c9", "Secondary": "background-color:#eeeeee",
         "Sources conflict": "background-color:#ffe0b2", "Not found": "background-color:#ffcdd2"}
st.dataframe(pv.style.map(lambda v: shade.get(v, "")), width='stretch')

st.header("Where sources disagree")
st.dataframe(conf.drop(columns=["source_ids"]).rename(columns=lambda c: c.replace("_", " ").capitalize()), hide_index=True, width='stretch')

st.header("Market backdrop")
st.dataframe(market.drop(columns=["source_ids"]), hide_index=True, width='stretch')

with st.expander("Sources and method"):
    st.write("Primary means a company filing, investor deck, annual report or company website. Secondary means press, results summaries and aggregators. "
             "Third-party market-size estimates were left out because their definitions are unclear. Amounts are in rupees crore unless stated; one lakh crore is one trillion rupees.")
    st.dataframe(src, hide_index=True, width='stretch', column_config={"url": st.column_config.LinkColumn("url")})
st.caption("Figures as reported for the quarter ended 30 Sep 2026 unless a row says otherwise. Compiled 23 Dec 2026.")
