
import streamlit as st
import pandas as pd
import numpy as np

st.set_page_config(page_title="Football Prediction Filter", layout="wide")

st.title("⚽ Football Prediction Filter")
st.caption("Upload fixtures with odds & model probabilities, apply filters for high-precision picks, and download your selections.")

with st.expander("CSV format (click to view)"):
    st.markdown(
        """**Required columns**  
- `date` (YYYY-MM-DD), `league`, `home_team`, `away_team`  
- `limit_flag` (1=top/liquid league, 0=lower liquidity)  
- `home_inj_susp`, `away_inj_susp` (count of likely missing starters)  
- `odds_home`, `odds_over25`, `odds_btts_yes` (decimal odds)  
- `p_home`, `p_over25`, `p_btts_yes` (model probabilities in 0-1)
        """
    )
    st.download_button("📥 Download sample CSV", data=open("sample_data/sample_matches.csv","rb").read(),
                       file_name="sample_matches.csv")

# Sidebar controls
st.sidebar.header("Configuration")
p_min_home = st.sidebar.slider("Min probability: Home (1X2)", 0.50, 0.95, 0.70, 0.01)
p_min_over25 = st.sidebar.slider("Min probability: Over 2.5", 0.50, 0.95, 0.72, 0.01)
p_min_btts = st.sidebar.slider("Min probability: BTTS Yes", 0.50, 0.95, 0.72, 0.01)
edge_min = st.sidebar.slider("Min expected edge (p*odds - 1)", 0.00, 0.20, 0.03, 0.01)
kelly_fraction = st.sidebar.slider("Kelly fraction", 0.00, 1.00, 0.25, 0.05)
stake_cap = st.sidebar.slider("Stake cap (fraction of bankroll)", 0.00, 0.10, 0.02, 0.01)
liquidity_only = st.sidebar.checkbox("Only top/liquid leagues (limit_flag=1)", True)
restrict_inj = st.sidebar.checkbox("Exclude matches with ≥3 injured/suspended starters", True)

st.sidebar.markdown("---")
st.sidebar.markdown("**About precision**: Raising thresholds increases precision but reduces number of bets.")

uploaded = st.file_uploader("Upload CSV with fixtures, odds, and probabilities", type="csv")

def compute(df):
    # Compute edges
    df["edge_home"] = df["p_home"]*df["odds_home"] - 1
    df["edge_over25"] = df["p_over25"]*df["odds_over25"] - 1
    df["edge_btts_yes"] = df["p_btts_yes"]*df["odds_btts_yes"] - 1

    # Bet filters
    mask_base = pd.Series(True, index=df.index)
    if liquidity_only:
        mask_base &= (df["limit_flag"] == 1)
    if restrict_inj:
        mask_base &= (df["home_inj_susp"] < 3) & (df["away_inj_susp"] < 3)

    df["bet_home"] = mask_base & (df["p_home"] >= p_min_home) & (df["edge_home"] >= edge_min)
    df["bet_over25"] = mask_base & (df["p_over25"] >= p_min_over25) & (df["edge_over25"] >= edge_min)
    df["bet_btts_yes"] = mask_base & (df["p_btts_yes"] >= p_min_btts) & (df["edge_btts_yes"] >= edge_min)

    # Kelly and stake caps
    def kelly(p, o):
        b = o - 1.0
        return max(0.0, (p*o - 1.0) / b) if b > 0 else 0.0

    df["kelly_home"] = (df.apply(lambda r: kelly(r.p_home, r.odds_home), axis=1) * kelly_fraction).clip(lower=0)
    df["kelly_over25"] = (df.apply(lambda r: kelly(r.p_over25, r.odds_over25), axis=1) * kelly_fraction).clip(lower=0)
    df["kelly_btts"] = (df.apply(lambda r: kelly(r.p_btts_yes, r.odds_btts_yes), axis=1) * kelly_fraction).clip(lower=0)

    df["stake_home"] = df["kelly_home"].clip(upper=stake_cap)
    df["stake_over25"] = df["kelly_over25"].clip(upper=stake_cap)
    df["stake_btts"] = df["kelly_btts"].clip(upper=stake_cap)

    # Assemble picks
    picks = []
    for _, r in df.iterrows():
        if r.bet_home:
            picks.append([r.date, r.league, r.home_team, r.away_team, "1X2 Home", r.p_home, r.odds_home, r.edge_home, r.kelly_home, r.stake_home])
        if r.bet_over25:
            picks.append([r.date, r.league, r.home_team, r.away_team, "Over 2.5", r.p_over25, r.odds_over25, r.edge_over25, r.kelly_over25, r.stake_over25])
        if r.bet_btts_yes:
            picks.append([r.date, r.league, r.home_team, r.away_team, "BTTS Yes", r.p_btts_yes, r.odds_btts_yes, r.edge_btts_yes, r.kelly_btts, r.stake_btts])
    picks_df = pd.DataFrame(picks, columns=["date","league","home","away","market","p","odds","edge","kelly","stake"])
    return df, picks_df

if uploaded is None:
    st.info("Upload a CSV to start. Or download the sample above, fill it, and upload.")
else:
    df = pd.read_csv(uploaded)
    required_cols = [
        "date","league","home_team","away_team",
        "limit_flag","home_inj_susp","away_inj_susp",
        "odds_home","odds_over25","odds_btts_yes",
        "p_home","p_over25","p_btts_yes"
    ]
    missing = [c for c in required_cols if c not in df.columns]
    if missing:
        st.error(f"Missing columns: {missing}")
    else:
        # Convert date safely for display
        try:
            df["date"] = pd.to_datetime(df["date"]).dt.date.astype(str)
        except Exception:
            pass

        with st.spinner("Applying filters..."):
            df_calc, picks_df = compute(df.copy())

        c1, c2 = st.columns([2,1])
        with c1:
            st.subheader("Matches (with computed edges & flags)")
            st.dataframe(df_calc, use_container_width=True)
        with c2:
            st.subheader("Summary")
            total = len(df_calc)
            qual = len(picks_df)
            st.metric("Total matches", total)
            st.metric("Qualified picks", qual)
            if qual > 0:
                avg_edge = float(np.mean(picks_df["edge"]))
                st.metric("Avg expected edge", f"{avg_edge:.3f}")

        st.subheader("Qualified Picks")
        st.dataframe(picks_df, use_container_width=True)

        st.download_button("📄 Download Picks (CSV)",
                           data=picks_df.to_csv(index=False).encode("utf-8"),
                           file_name="filtered_picks.csv")

st.markdown("---")
st.caption("No guarantees. Track results, adjust thresholds, and bet responsibly.")
