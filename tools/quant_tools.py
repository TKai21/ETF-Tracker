# tools/quant_tools.py
import yfinance as yf
import pandas as pd
import pandas_ta as ta
import numpy as np


def calculate_indicators(ticker: str) -> str:
    try:
        stock = yf.Ticker(ticker)
        df = stock.history(period="1y")

        if len(df) < 30:
            return f"資料不足，無法計算技術指標（取得 {len(df)} 筆）"

        close = df['Close']
        current_price = close.iloc[-1]

        # RSI(14)
        rsi_s = ta.rsi(close, length=14)
        rsi = rsi_s.iloc[-1] if rsi_s is not None and not rsi_s.isna().all() else float('nan')
        if not np.isnan(rsi):
            rsi_label = "超買 overbought" if rsi > 70 else "超賣 oversold" if rsi < 30 else "中性"
        else:
            rsi_label = "N/A"

        # MACD(12,26,9)
        macd_df = ta.macd(close)
        macd_val  = macd_df['MACD_12_26_9'].iloc[-1]
        macd_sig  = macd_df['MACDs_12_26_9'].iloc[-1]
        macd_hist = macd_df['MACDh_12_26_9'].iloc[-1]
        macd_label = "多頭交叉" if macd_val > macd_sig else "空頭交叉"

        # MA20 / MA60
        ma20_s = ta.sma(close, length=20)
        ma60_s = ta.sma(close, length=60)
        ma20 = ma20_s.iloc[-1] if ma20_s is not None else float('nan')
        ma60 = ma60_s.iloc[-1] if ma60_s is not None else float('nan')
        ma_label = (
            f"價格{'高於' if current_price > ma20 else '低於'} MA20, "
            f"{'高於' if current_price > ma60 else '低於'} MA60"
        )

        # Bollinger Bands(20, 2)
        bb = ta.bbands(close, length=20, std=2)
        bb_upper_col = [c for c in bb.columns if c.startswith('BBU_')][0]
        bb_lower_col = [c for c in bb.columns if c.startswith('BBL_')][0]
        bb_upper = bb[bb_upper_col].iloc[-1]
        bb_lower = bb[bb_lower_col].iloc[-1]
        if current_price > bb_upper:
            bb_label = "突破上軌（壓力）"
        elif current_price < bb_lower:
            bb_label = "跌破下軌（支撐）"
        else:
            bb_label = "在通道內"

        # Z-Score (20-day rolling)
        roll_mean = close.rolling(20).mean().iloc[-1]
        roll_std  = close.rolling(20).std().iloc[-1]
        z_score   = (current_price - roll_mean) / roll_std if roll_std > 0 else 0.0

        # ATR(14)
        atr_s = ta.atr(df['High'], df['Low'], close, length=14)
        atr   = atr_s.iloc[-1] if atr_s is not None else float('nan')

        return (
            f"技術指標分析 ({ticker}):\n"
            f"當前價格: {current_price:.2f}\n\n"
            f"RSI(14): {rsi:.1f} → {rsi_label}\n"
            f"MACD: {macd_val:.4f} | Signal: {macd_sig:.4f} | Hist: {macd_hist:.4f} → {macd_label}\n"
            f"MA20: {ma20:.2f} | MA60: {ma60:.2f} → {ma_label}\n"
            f"Bollinger Bands: 上軌 {bb_upper:.2f} / 下軌 {bb_lower:.2f} → {bb_label}\n"
            f"Z-Score(20日): {z_score:.2f}\n"
            f"ATR(14): {atr:.2f}"
        )
    except Exception as e:
        return f"指標計算失敗: {str(e)}"
