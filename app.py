
import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf

st.set_page_config(
    page_title="Advanced Market Risk Analytics",
    page_icon="📊",
    layout="wide"
)

st.title("Advanced Multi-Asset Portfolio Market Risk Analytics")
st.caption("Portfolio Performance | Market Risk | Volatility | Stress Testing")

# Market series
tickers = {
    "S&P 500": "^GSPC",
    "NIFTY 50": "^NSEI",
    "Gold Futures": "GC=F",
    "Crude Oil Futures": "CL=F",
    "US Treasury ETF": "IEF",
    "USD/INR": "USDINR=X"
}

# Portfolio weights
weights = {
    "S&P 500": 0.25,
    "NIFTY 50": 0.20,
    "Gold Futures": 0.20,
    "Crude Oil Futures": 0.10,
    "US Treasury ETF": 0.25
}

st.sidebar.header("Dashboard Navigation")

page = st.sidebar.selectbox(
    "Select Section",
    [
        "Overview",
        "Market Data",
        "Portfolio Construction",
        "Risk Analytics"
    ]
)

@st.cache_data(ttl=3600)
def download_data():
    data = yf.download(
        list(tickers.values()),
        start="2021-01-01",
        auto_adjust=True,
        progress=False
    )

    if isinstance(data.columns, pd.MultiIndex):
        prices = data["Close"]
    else:
        prices = data[["Close"]]

    prices.columns = list(tickers.keys()) if len(prices.columns) == len(tickers) else prices.columns

    return prices.dropna(how="all")

try:
    prices = download_data()

    if page == "Overview":
        st.subheader("Market Overview")

        col1, col2, col3 = st.columns(3)

        col1.metric("Market Series", "6")
        col2.metric("Portfolio Instruments", "5")
        col3.metric("Initial Investment", "₹10,00,000")

        st.write("### Latest Available Market Prices")
        st.dataframe(prices.tail(1), use_container_width=True)

    elif page == "Market Data":
        st.subheader("Market Price Analysis")

        selected_asset = st.selectbox(
            "Choose Market Series",
            list(tickers.keys())
        )

        st.line_chart(prices[selected_asset])

    elif page == "Portfolio Construction":
        st.subheader("Portfolio Allocation")

        allocation = pd.DataFrame({
            "Asset": list(weights.keys()),
            "Weight": list(weights.values())
        })

        st.bar_chart(allocation.set_index("Asset"))

        st.write("### Portfolio Weights")
        st.dataframe(allocation, use_container_width=True)

    elif page == "Risk Analytics":
        st.subheader("Basic Risk Analytics")

        portfolio_assets = list(weights.keys())

        returns = prices[portfolio_assets].pct_change().dropna()

        weight_array = np.array(list(weights.values()))

        portfolio_returns = returns.dot(weight_array)

        daily_volatility = portfolio_returns.std()
        annual_volatility = daily_volatility * np.sqrt(252)

        historical_var = portfolio_returns.quantile(0.05)

        expected_shortfall = portfolio_returns[
            portfolio_returns <= historical_var
        ].mean()

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Annual Volatility",
            f"{annual_volatility * 100:.2f}%"
        )

        col2.metric(
            "Historical VaR (95%)",
            f"{-historical_var * 100:.2f}%"
        )

        col3.metric(
            "Expected Shortfall (95%)",
            f"{-expected_shortfall * 100:.2f}%"
        )

        st.write("### Portfolio Returns")
        st.line_chart(portfolio_returns)

except Exception as e:
    st.error(f"Unable to load market data: {e}")

