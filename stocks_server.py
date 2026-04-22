"""Stock market MCP server built with FastMCP and yfinance.

Exposes three tools, one static resource, one resource template, and one
prompt. The transport is selected via the MCP_TRANSPORT environment variable:
    - "stdio" (default) for local MCP clients like Google Antigravity
    - "http"            for a streamable HTTP endpoint on 127.0.0.1:8000
"""

import os

import yfinance as yf
from fastmcp import FastMCP

mcp = FastMCP("stocks")

WATCHLIST = ["AAPL", "MSFT", "GOOGL", "NVDA", "TSLA"]


@mcp.tool
def get_company_info(ticker: str) -> dict:
    """Return basic company information for the given ticker symbol."""
    info = yf.Ticker(ticker).info
    return {
        "ticker": ticker.upper(),
        "name": info.get("longName") or info.get("shortName"),
        "sector": info.get("sector"),
        "industry": info.get("industry"),
        "country": info.get("country"),
        "website": info.get("website"),
        "market_cap": info.get("marketCap"),
        "summary": info.get("longBusinessSummary"),
    }


@mcp.tool
def get_stock_price(ticker: str) -> dict:
    """Return the latest available stock price and currency for the ticker."""
    t = yf.Ticker(ticker)
    fast = t.fast_info
    return {
        "ticker": ticker.upper(),
        "price": float(fast["last_price"]),
        "currency": fast.get("currency"),
        "previous_close": float(fast.get("previous_close")),
    }


@mcp.tool
def get_stock_history(ticker: str, days: int = 7) -> list[dict]:
    """Return daily OHLCV history for the last N days (default 7).
    
    Use this tool when you need to analyze historical trends, past performance, or multiple days of data.
    If you only need the single most recent or current stock price, use get_stock_price instead.
    """
    period = f"{max(1, int(days))}d"
    df = yf.Ticker(ticker).history(period=period)
    df = df.reset_index()
    return [
        {
            "date": row["Date"].strftime("%Y-%m-%d"),
            "open": float(row["Open"]),
            "high": float(row["High"]),
            "low": float(row["Low"]),
            "close": float(row["Close"]),
            "volume": int(row["Volume"]),
        }
    ]


@mcp.tool
def get_dividends(ticker: str) -> list[dict]:
    """Return the last 12 months of dividend payments."""
    import pandas as pd
    dividends = yf.Ticker(ticker).dividends
    if dividends.empty:
        return []
    
    one_year_ago = pd.Timestamp.now(tz=dividends.index.tz) - pd.DateOffset(years=1)
    recent_dividends = dividends[dividends.index >= one_year_ago]
    
    return [
        {"date": date.strftime("%Y-%m-%d"), "amount": float(amount)}
        for date, amount in recent_dividends.items()
    ]


@mcp.resource("stocks://watchlist")
def watchlist() -> list[str]:
    """Return the default watchlist of ticker symbols."""
    return WATCHLIST


@mcp.resource("stocks://{ticker}/summary")
def ticker_summary(ticker: str) -> dict:
    """Return a short summary (name, sector, latest price) for a ticker."""
    info = get_company_info(ticker)
    price = get_stock_price(ticker)
    return {
        "ticker": ticker.upper(),
        "name": info["name"],
        "sector": info["sector"],
        "price": price["price"],
        "currency": price["currency"],
    }

@mcp.resource("stocks://{ticker}/dividends")
def dividends(ticker: str) -> dict:
    """Return dividend history for the last N days (default 7)."""
    t = yf.Ticker(ticker)
    dividends = t.dividends
    one_year_ago = pd.Timestamp.now(tz=dividends.index.tz) - pd.DateOffset(years=1)
    recent = dividends[dividends.index >= one_year_ago]
    return {
        "ticker": ticker.upper(),
        "dividends": [
            {"date": date.strftime("%Y-%m-%d"), "amount": float(amount)}
            for date, amount in recent.items()
        ]
    }

@mcp.prompt
def analyze_stock(ticker: str) -> str:
    """Reusable prompt template that asks the agent to analyze a stock."""
    return (
        f"Analyze the stock {ticker.upper()}.\n\n"
        "Use the MCP tools to gather:\n"
        "1. Company information (get_company_info)\n"
        "2. Current price (get_stock_price)\n"
        "3. 30-day price history (get_stock_history with days=30)\n\n"
        "Then write a concise report covering: business overview, recent "
        "price trend, and one risk and one opportunity for an investor."
    )


if __name__ == "__main__":
    transport = os.getenv("MCP_TRANSPORT", "stdio").lower()
    if transport == "http":
        mcp.run(transport="http", host="127.0.0.1", port=8000)
    else:
        mcp.run()
