import yfinance as yf
import json # <-- Import json

def check_financial_health(ticker: str) -> str: # <-- Change return type hint to str
    """
    Fetches financial health for a stock ticker. Returns a JSON string.
    """
    if not ticker or not isinstance(ticker, str) or ticker.lower() in ["none", "n/a", ""]:
        return json.dumps({"error": "No valid stock ticker was provided."})

    try:
        stock = yf.Ticker(ticker)
        hist = stock.history(period="5d")
        
        if hist.empty:
            return json.dumps({"error": f"Invalid ticker '{ticker}'."})

        start_price = hist['Close'].iloc[0]
        end_price = hist['Close'].iloc[-1]
        percent_change = ((end_price - start_price) / start_price) * 100

        risk_level = "LOW"
        if percent_change < -10.0:
            risk_level = "HIGH"
        elif percent_change < -5.0:
            risk_level = "MEDIUM"

        result = {
            "ticker": ticker,
            "current_price": round(end_price, 2),
            "5_day_change_percent": round(percent_change, 2),
            "risk_level": risk_level
        }
        return json.dumps(result)
        
    except Exception as e:
        return json.dumps({"error": f"Finance API error for '{ticker}': {str(e)}"})