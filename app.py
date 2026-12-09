
import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf
import plotly.express as px
import plotly.graph_objects as go

# -----------------------------------
# PAGE CONFIGURATION
# -----------------------------------

st.set_page_config(
    page_title="Advanced Market Risk Analytics",
    page_icon="📊",
    layout="wide"
)

st.markdown("""
<style>
.stApp {
    background-color: #0B1220;
}
[data-testid="stMetric"] {
    background-color: #172337;
    border: 1px solid #263750;
    padding: 18px;
    border-radius: 12px;
}
h1, h2, h3 {
    color: #E5EDF8;
}
</style>
""", unsafe_allow_html=True)

st.title("ADVANCED MARKET RISK ANALYTICS")
st.caption("MULTI-ASSET PORTFOLIO | RISK MONITORING | QUANTITATIVE ANALYSIS")

# -----------------------------------
# ASSET CONFIGURATION
# -----------------------------------

tickers = {
    "S&P 500": "^GSPC",
    "NIFTY 50": "^NSEI",
    "Gold Futures": "GC=F",
    "Crude Oil Futures": "CL=F",
    "US Treasury ETF": "IEF",
    "USD/INR": "USDINR=X"
}

portfolio_assets = [
    "S&P 500",
    "NIFTY 50",
    "Gold Futures",
    "Crude Oil Futures",
    "US Treasury ETF"
]

weights = pd.Series({
    "S&P 500": 0.25,
    "NIFTY 50": 0.20,
    "Gold Futures": 0.20,
    "Crude Oil Futures": 0.10,
    "US Treasury ETF": 0.25
})


# -----------------------------------
# USER-CONTROLLED PORTFOLIO SETTINGS
# -----------------------------------

st.sidebar.header("Portfolio Configuration")

INITIAL_INVESTMENT = st.sidebar.number_input(
    "Initial Investment (₹)",
    min_value=10000,
    max_value=100000000,
    value=1000000,
    step=50000
)

st.sidebar.subheader("Asset Allocation")

default_weights = {
    "S&P 500": 25,
    "NIFTY 50": 20,
    "Gold Futures": 20,
    "Crude Oil Futures": 10,
    "US Treasury ETF": 25
}

weights_input = {}

for asset, default in default_weights.items():
    weights_input[asset] = st.sidebar.slider(
        asset,
        min_value=0,
        max_value=100,
        value=default,
        step=5,
        key=f"weight_{asset}"
    )

total_weight = sum(weights_input.values())

st.sidebar.write(f"Total allocation: {total_weight}%")

if total_weight != 100:
    st.sidebar.warning(
        "Your portfolio weights must add up to 100%."
    )
    st.stop()

weights = pd.Series(weights_input, dtype=float) / 100

RISK_FREE_RATE = 0.06
TRADING_DAYS = 252


# -----------------------------------
# DOWNLOAD AND PREPARE DATA
# -----------------------------------

@st.cache_data(ttl=3600)
def download_market_data():

    downloaded = {}

    for name, ticker in tickers.items():

        df = yf.download(
            ticker,
            period="5y",
            auto_adjust=True,
            progress=False
        )

        if df.empty:
            raise ValueError(f"No data received for {name}")

        close = df["Close"]

        if isinstance(close, pd.DataFrame):
            close = close.iloc[:, 0]

        downloaded[name] = close

    fx = downloaded["USD/INR"].ffill()

    # Convert USD-denominated instruments into INR
    inr_prices = {}

    for asset in [
        "S&P 500",
        "Gold Futures",
        "Crude Oil Futures",
        "US Treasury ETF"
    ]:
        inr_prices[asset] = downloaded[asset] * fx

    # NIFTY is already quoted in INR
    inr_prices["NIFTY 50"] = downloaded["NIFTY 50"]

    prices = pd.DataFrame(inr_prices)
    prices["USD/INR"] = fx

    prices = prices.sort_index().dropna()

    return prices


try:
    prices = download_market_data()

    returns = (
        prices[portfolio_assets]
        .pct_change(fill_method=None)
        .dropna()
    )

    portfolio_returns = returns.dot(weights)
    portfolio_returns.name = "Portfolio"

    if portfolio_returns.empty:
        raise ValueError("Insufficient common market observations.")

except Exception as error:
    st.error(f"Market data error: {error}")
    st.stop()

# -----------------------------------
# PORTFOLIO CALCULATIONS
# -----------------------------------

wealth = (1 + portfolio_returns).cumprod()

portfolio_value = INITIAL_INVESTMENT * wealth.iloc[-1]

annual_return = (
    wealth.iloc[-1] ** (TRADING_DAYS / len(portfolio_returns)) - 1
)

annual_volatility = (
    portfolio_returns.std() * np.sqrt(TRADING_DAYS)
)

sharpe_ratio = (
    (portfolio_returns.mean() * TRADING_DAYS - RISK_FREE_RATE)
    / annual_volatility
)

historical_var = -portfolio_returns.quantile(0.05)

tail_returns = portfolio_returns[
    portfolio_returns <= -historical_var
]

expected_shortfall = -tail_returns.mean()

running_peak = wealth.cummax()

drawdown = wealth / running_peak - 1

maximum_drawdown = drawdown.min()

# -----------------------------------
# SIDEBAR NAVIGATION
# -----------------------------------

st.sidebar.title("RISK TERMINAL")

page = st.sidebar.radio(
    "Select Dashboard",
    [
        "Executive Overview",
        "Portfolio Performance",
        "Risk Analytics",
        "Volatility Analysis",
        "Correlation & Risk Contribution",
        "Stress Testing & Backtesting"
    ]
)

st.sidebar.divider()

st.sidebar.metric(
    "Initial Investment",
    "₹10,00,000"
)

st.sidebar.caption(
    "Data source: Yahoo Finance | Five-year historical period"
)

# -----------------------------------
# 1. EXECUTIVE OVERVIEW
# -----------------------------------

if page == "Executive Overview":

    st.subheader("Portfolio Risk Dashboard")

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Portfolio Value",
        f"₹{portfolio_value:,.0f}"
    )

    c2.metric(
        "Annualised Return",
        f"{annual_return:.2%}"
    )

    c3.metric(
        "Annualised Volatility",
        f"{annual_volatility:.2%}"
    )

    c4.metric(
        "Sharpe Ratio",
        f"{sharpe_ratio:.2f}"
    )

    c5, c6, c7 = st.columns(3)

    c5.metric(
        "Historical VaR (95%)",
        f"{historical_var:.2%}"
    )

    c6.metric(
        "Expected Shortfall",
        f"{expected_shortfall:.2%}"
    )

    c7.metric(
        "Maximum Drawdown",
        f"{maximum_drawdown:.2%}"
    )

    st.divider()

    st.subheader("Portfolio Growth")

    performance = INITIAL_INVESTMENT * wealth

    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=performance.index,
        y=performance.values,
        mode="lines",
        name="Portfolio Value",
        line=dict(width=2.5)
    ))

    fig.update_layout(
        template="plotly_dark",
        height=420,
        yaxis_title="Portfolio Value (INR)",
        xaxis_title="Date",
        hovermode="x unified"
    )

    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Latest Market Prices")

    st.dataframe(
        prices.tail(5),
        use_container_width=True
    )

# -----------------------------------
# 2. PORTFOLIO PERFORMANCE
# -----------------------------------

elif page == "Portfolio Performance":

    st.subheader("Asset Performance Comparison")

    selected_assets = st.multiselect(
        "Select assets",
        portfolio_assets,
        default=portfolio_assets
    )

    normalized = (
        prices[selected_assets]
        / prices[selected_assets].iloc[0]
        * 100
    )

    fig = px.line(
        normalized,
        title="Rebased Asset Performance (Base = 100)"
    )

    fig.update_layout(
        template="plotly_dark",
        height=500,
        hovermode="x unified"
    )

    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Portfolio Daily Returns")

    fig = px.histogram(
        portfolio_returns,
        nbins=60,
        title="Distribution of Daily Portfolio Returns",
        labels={"value": "Daily Return"}
    )

    fig.update_layout(template="plotly_dark")

    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Portfolio Allocation")

    allocation = weights.rename("Weight").reset_index()
    allocation.columns = ["Asset", "Weight"]

    fig = px.pie(
        allocation,
        names="Asset",
        values="Weight",
        hole=0.55,
        title="Portfolio Weight Allocation"
    )

    fig.update_layout(template="plotly_dark")

    st.plotly_chart(fig, use_container_width=True)

# -----------------------------------
# 3. RISK ANALYTICS
# -----------------------------------

elif page == "Risk Analytics":

    st.subheader("Value at Risk & Expected Shortfall")

    c1, c2, c3 = st.columns(3)

    c1.metric("95% Historical VaR", f"{historical_var:.2%}")
    c2.metric("95% Expected Shortfall", f"{expected_shortfall:.2%}")
    c3.metric("Maximum Drawdown", f"{maximum_drawdown:.2%}")

    st.caption(
        "VaR and Expected Shortfall are one-day historical estimates."
    )

    fig = go.Figure()

    fig.add_trace(go.Histogram(
        x=portfolio_returns,
        nbinsx=60,
        name="Daily Returns"
    ))

    fig.add_vline(
        x=-historical_var,
        line_dash="dash",
        line_color="red",
        annotation_text="95% VaR"
    )

    fig.update_layout(
        template="plotly_dark",
        title="Portfolio Return Distribution and VaR",
        xaxis_title="Daily Return",
        yaxis_title="Frequency"
    )

    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Drawdown Analysis")

    fig = px.area(
        drawdown * 100,
        title="Portfolio Drawdown (%)"
    )

    fig.update_layout(template="plotly_dark")

    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Risk in INR")

    st.write(
        f"Estimated one-day VaR: ₹{historical_var * portfolio_value:,.0f}"
    )

    st.write(
        f"Estimated one-day Expected Shortfall: "
        f"₹{expected_shortfall * portfolio_value:,.0f}"
    )

# -----------------------------------
# 4. VOLATILITY ANALYSIS
# -----------------------------------

elif page == "Volatility Analysis":

    st.subheader("Portfolio Volatility Modelling")

    rolling_vol = (
        portfolio_returns
        .rolling(30)
        .std() * np.sqrt(TRADING_DAYS) * 100
    )

    ewma_vol = (
        portfolio_returns
        .pow(2)
        .ewm(alpha=0.06, adjust=False)
        .mean()
        .pow(0.5)
        * np.sqrt(TRADING_DAYS)
        * 100
    )

    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=rolling_vol.index,
        y=rolling_vol,
        name="30-Day Rolling Volatility"
    ))

    fig.add_trace(go.Scatter(
        x=ewma_vol.index,
        y=ewma_vol,
        name="EWMA Volatility"
    ))

    fig.update_layout(
        template="plotly_dark",
        title="Rolling vs EWMA Annualised Volatility",
        yaxis_title="Volatility (%)",
        height=480,
        hovermode="x unified"
    )

    st.plotly_chart(fig, use_container_width=True)

    st.info(
        "EWMA uses a decay factor of 0.94. "
        "GARCH modelling can be integrated from the validated notebook results."
    )

# -----------------------------------
# 5. CORRELATION & RISK CONTRIBUTION
# -----------------------------------

elif page == "Correlation & Risk Contribution":

    st.subheader("Asset Correlation Matrix")

    correlation = returns.corr()

    fig = px.imshow(
        correlation,
        text_auto=".2f",
        color_continuous_scale="RdBu_r",
        zmin=-1,
        zmax=1,
        title="Portfolio Asset Correlation"
    )

    fig.update_layout(template="plotly_dark")

    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Portfolio Risk Contribution")

    covariance = returns.cov() * TRADING_DAYS

    w = weights.values

    portfolio_vol = np.sqrt(
        w @ covariance.values @ w
    )

    marginal_risk = covariance.values @ w / portfolio_vol

    component_risk = w * marginal_risk

    contribution = (
        component_risk / portfolio_vol * 100
    )

    risk_table = pd.DataFrame({
        "Asset": portfolio_assets,
        "Portfolio Weight (%)": w * 100,
        "Risk Contribution (%)": contribution
    })

    fig = px.bar(
        risk_table,
        x="Asset",
        y="Risk Contribution (%)",
        title="Contribution to Portfolio Volatility"
    )

    fig.update_layout(template="plotly_dark")

    st.plotly_chart(fig, use_container_width=True)

    st.dataframe(risk_table, use_container_width=True)

# -----------------------------------
# 6. STRESS TESTING & BACKTESTING
# -----------------------------------

elif page == "Stress Testing & Backtesting":

    st.subheader("Hypothetical Market Stress Scenarios")

    scenarios = {
        "Equity Market Crash": [-0.15, -0.18, 0.03, -0.12, 0.04],
        "Inflation Shock": [-0.08, -0.10, 0.05, 0.15, -0.06],
        "Global Recession": [-0.12, -0.14, 0.06, -0.25, 0.05],
        "Interest Rate Shock": [-0.07, -0.06, -0.05, -0.04, -0.08]
    }

    stress_results = []

    for scenario, shock in scenarios.items():

        scenario_return = np.dot(
            weights.values,
            np.array(shock)
        )

        stress_results.append({
            "Scenario": scenario,
            "Portfolio Return (%)": scenario_return * 100,
            "Financial Impact (INR)": scenario_return * INITIAL_INVESTMENT,
            "Stressed Portfolio Value (INR)": (
                INITIAL_INVESTMENT * (1 + scenario_return)
            )
        })

    stress_df = pd.DataFrame(stress_results)

    st.dataframe(
        stress_df.style.format({
            "Portfolio Return (%)": "{:.2f}%",
            "Financial Impact (INR)": "₹{:,.0f}",
            "Stressed Portfolio Value (INR)": "₹{:,.0f}"
        }),
        use_container_width=True
    )

    fig = px.bar(
        stress_df,
        x="Scenario",
        y="Portfolio Return (%)",
        color="Portfolio Return (%)",
        title="Portfolio Stress Scenario Impact"
    )

    fig.update_layout(template="plotly_dark")

    st.plotly_chart(fig, use_container_width=True)

    st.divider()

    st.subheader("Historical VaR Backtesting")

    rolling_var = (
        portfolio_returns
        .rolling(250)
        .quantile(0.05)
        .shift(1)
    )

    backtest = pd.DataFrame({
        "Actual Return": portfolio_returns,
        "VaR Threshold": rolling_var
    }).dropna()

    backtest["Breach"] = (
        backtest["Actual Return"] < backtest["VaR Threshold"]
    )

    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=backtest.index,
        y=backtest["Actual Return"] * 100,
        name="Actual Return"
    ))

    fig.add_trace(go.Scatter(
        x=backtest.index,
        y=backtest["VaR Threshold"] * 100,
        name="95% VaR Threshold",
        line=dict(dash="dash")
    ))

    breaches = backtest[backtest["Breach"]]

    fig.add_trace(go.Scatter(
        x=breaches.index,
        y=breaches["Actual Return"] * 100,
        mode="markers",
        name="VaR Breaches",
        marker=dict(color="red", size=8)
    ))

    fig.update_layout(
        template="plotly_dark",
        title="Actual Returns vs Rolling Historical VaR",
        yaxis_title="Daily Return (%)",
        height=480
    )

    st.plotly_chart(fig, use_container_width=True)

    breach_count = int(backtest["Breach"].sum())
    total_days = len(backtest)

    c1, c2, c3 = st.columns(3)

    c1.metric("Backtesting Observations", total_days)

    c2.metric("VaR Breaches", breach_count)

    c3.metric(
        "Observed Breach Rate",
        f"{breach_count / total_days:.2%}" if total_days else "N/A"
    )

    st.caption(
        "A 95% VaR model has an expected unconditional breach rate "
        "of approximately 5%. This is a diagnostic, not proof of model accuracy."
    )

# -----------------------------------
# FOOTER
# -----------------------------------

st.divider()

st.caption(
    "Educational Market Risk Analytics Project | "
    "Data source: Yahoo Finance | "
    "Illustrative portfolio weights | Not investment advice"
)


