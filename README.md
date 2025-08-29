# ⚽ Football Prediction Filter (Streamlit)

Upload fixtures with odds & model probabilities, apply strict filters (probability + value edge + sanity checks), and download qualified picks with fractional-Kelly staking.

## ▶️ Run locally
```bash
pip install -r requirements.txt
streamlit run app.py
```
App opens at http://localhost:8501

## ☁️ Deploy on Streamlit Community Cloud
1. Push these files to a **public GitHub repo**.
2. Go to https://streamlit.io/cloud → **New app** → connect your repo, pick `app.py`.
3. Deploy. You’ll get a URL like `https://yourapp.streamlit.app`.

## 📄 CSV schema
Required columns in your upload:
- `date` (YYYY-MM-DD), `league`, `home_team`, `away_team`
- `limit_flag` (1=top/liquid league, 0=lower liquidity)
- `home_inj_susp`, `away_inj_susp` (integer)
- `odds_home`, `odds_over25`, `odds_btts_yes` (decimal odds)
- `p_home`, `p_over25`, `p_btts_yes` (probabilities in 0–1)

## 🔧 Notes
- Raise probability and edge thresholds to increase precision (fewer picks, higher accuracy).
- Kelly stakes are capped for risk control.
- This app does **not** scrape odds or compute probabilities; plug in your own numbers or model outputs.
