import yfinance as yf
import pandas as pd

dividends = yf.Ticker("AAPL").dividends
print(dividends.index.tz)
one_year_ago = pd.Timestamp.now(tz=dividends.index.tz) - pd.DateOffset(years=1)
recent = dividends[dividends.index >= one_year_ago]
for date, amount in recent.items():
    print({"date": date.strftime("%Y-%m-%d"), "amount": float(amount)})

