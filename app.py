
import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf
import matplotlib.pyplot as plt

st.set_page_config(
    page_title="Market Risk Analytics",
    page_icon="📊",
    layout="wide"
)

st.title("Advanced Market Risk Analytics")
st.caption("Multi-Asset Portfolio Risk Dashboard")

st.sidebar.header("Navigation")

page = st.sidebar.selectbox(
    "Choose Analysis",
    ["Overview", "Portfolio Risk", "Market Data"]
)

if page == "Overview":
    st.header("Portfolio Overview")

    col1, col2, col3 = st.columns(3)

    col1.metric("Portfolio", "S&P 500 + Gold")
    col2.metric("Initial Investment", "₹10,00,000")
    col3.metric("Assets", "2")

    st.info("Welcome to the Market Risk Analytics Dashboard.")

elif page == "Portfolio Risk":
    st.header("Risk Analytics")

    st.write("Risk measures to be integrated from the analysis notebook.")

elif page == "Market Data":
    st.header("Market Data")

    ticker = st.selectbox(
        "Select Asset",
        ["^GSPC", "GC=F"]
    )

    if st.button("Load Market Data"):
        with st.spinner("Downloading data..."):
            data = yf.download(
                ticker,
                period="1y",
                auto_adjust=True,
                progress=False
            )

        if not data.empty:
            st.line_chart(data["Close"])
        else:
            st.warning("No market data available.")
