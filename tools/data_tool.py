# tools/data_tool.py
import yfinance as yf
import pandas as pd


def get_stock_data(ticker: str, period: str = "5y") -> str:
    try:
        stock = yf.Ticker(ticker)
        df = stock.history(period=period)

        if df.empty:
            return f"無法取得 {ticker} 的資料，請確認股票代號是否正確。"

        latest    = df['Close'].iloc[-1]
        high      = df['High'].max()
        low       = df['Low'].min()
        avg_vol   = df['Volume'].mean()
        recent_5  = df['Close'].tail(5).tolist()

        return (
            f"股票代號: {ticker}\n"
            f"最新收盤價: {latest:.2f}\n"
            f"{period} 最高: {high:.2f}\n"
            f"{period} 最低: {low:.2f}\n"
            f"平均成交量: {avg_vol:,.0f}\n"
            f"近5日收盤: {[round(p, 2) for p in recent_5]}\n"
            f"資料筆數: {len(df)} 個交易日"
        )
    except Exception as e:
        return f"資料取得失敗: {str(e)}"
