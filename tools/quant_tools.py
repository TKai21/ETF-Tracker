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


def run_backtest(ticker: str, period: str = "5y") -> str:
    try:
        stock = yf.Ticker(ticker)
        df = stock.history(period=period)

        if len(df) < 60:
            return f"資料不足，無法進行回測（取得 {len(df)} 筆，需至少 60 筆）"

        df = df.copy()
        df['rsi'] = ta.rsi(df['Close'], length=14)
        macd_df = ta.macd(df['Close'])
        df['macd']        = macd_df['MACD_12_26_9']
        df['macd_signal'] = macd_df['MACDs_12_26_9']
        df['ma20']        = ta.sma(df['Close'], length=20)
        df.dropna(inplace=True)

        if len(df) < 10:
            return "指標計算後資料不足，無法回測"

        # Signal: RSI<50 AND MACD>Signal AND Close>MA20
        df['signal'] = 0
        df.loc[
            (df['rsi'] < 50) &
            (df['macd'] > df['macd_signal']) &
            (df['Close'] > df['ma20']),
            'signal'
        ] = 1

        # Lag signal by 1 to avoid lookahead
        df['position'] = df['signal'].shift(1).fillna(0)
        df['close_return'] = df['Close'].pct_change()
        df['strategy_return'] = df['position'] * df['close_return']
        df.dropna(inplace=True)

        # Trade-by-trade analysis
        pos_diff = df['position'].diff().fillna(df['position'])
        trade_returns = []
        entry_price = None
        in_trade = False

        for i in range(len(df)):
            change = pos_diff.iloc[i]
            row = df.iloc[i]
            if change == 1 and not in_trade:
                entry_price = row['Close']
                in_trade = True
            elif change == -1 and in_trade and entry_price is not None:
                trade_returns.append((row['Close'] - entry_price) / entry_price)
                in_trade = False

        if in_trade and entry_price is not None:
            trade_returns.append((df['Close'].iloc[-1] - entry_price) / entry_price)

        n_trades = len(trade_returns)
        if n_trades == 0:
            return f"回測期間 ({period}) 未觸發任何交易訊號"

        wins   = [r for r in trade_returns if r > 0]
        losses = [r for r in trade_returns if r <= 0]
        win_rate  = len(wins) / n_trades
        avg_win   = float(np.mean(wins))  * 100 if wins   else 0.0
        avg_loss  = float(abs(np.mean(losses))) * 100 if losses else 0.0

        ann_return  = float(df['strategy_return'].mean() * 252)
        ann_vol     = float(df['strategy_return'].std()  * np.sqrt(252))
        sharpe      = (ann_return - 0.04) / ann_vol if ann_vol > 0 else 0.0

        cum_ret     = (1 + df['strategy_return']).cumprod()
        rolling_max = cum_ret.cummax()
        drawdown    = (cum_ret - rolling_max) / rolling_max
        max_dd      = float(drawdown.min())

        years    = len(df) / 252
        bh_total = (df['Close'].iloc[-1] - df['Close'].iloc[0]) / df['Close'].iloc[0]
        bh_ann   = float((1 + bh_total) ** (1 / years) - 1) if years > 0 else 0.0

        start = df.index[0].strftime('%Y-%m-%d')
        end   = df.index[-1].strftime('%Y-%m-%d')

        return (
            f"回測結果 ({ticker}, {period}):\n"
            f"回測期間: {start} ~ {end}\n"
            f"總交易次數: {n_trades}\n"
            f"勝率: {win_rate*100:.1f}%\n"
            f"平均獲利: {avg_win:.2f}%（每筆盈利）\n"
            f"平均虧損: {avg_loss:.2f}%（每筆虧損）\n"
            f"年化報酬率: {ann_return*100:.1f}%\n"
            f"最大回撤: {max_dd*100:.1f}%\n"
            f"夏普比率: {sharpe:.2f}\n"
            f"Buy & Hold 年化報酬: {bh_ann*100:.1f}%"
        )
    except Exception as e:
        return f"回測失敗: {str(e)}"


def calculate_kelly(
    win_rate: float,
    avg_win: float,
    avg_loss: float,
    total_capital: float = 10000,
) -> str:
    try:
        if avg_win <= 0:
            return "無法計算 Kelly 係數：avg_win 必須大於 0"

        # f = (p * W - (1-p) * L) / W
        kelly_f    = (win_rate * avg_win - (1 - win_rate) * avg_loss) / avg_win
        half_kelly = max(0.0, kelly_f / 2)

        position_amount = total_capital * half_kelly

        return (
            f"Kelly 倉位建議:\n"
            f"勝率: {win_rate*100:.1f}% | 平均獲利: {avg_win:.2f}% | 平均虧損: {avg_loss:.2f}%\n"
            f"Kelly 係數: {kelly_f*100:.1f}%\n"
            f"半 Kelly（建議）: {half_kelly*100:.1f}%\n"
            f"建議買入金額: ${position_amount:,.0f}（總資金 ${total_capital:,.0f}）\n"
            f"建議停損: 低於買入價 {avg_loss:.1f}%"
        )
    except Exception as e:
        return f"Kelly 計算失敗: {str(e)}"


def calculate_sharpe(ticker: str, period: str = "5y") -> str:
    try:
        stock = yf.Ticker(ticker)
        df = stock.history(period=period)
        df['daily_return'] = df['Close'].pct_change()
        df.dropna(inplace=True)

        ann_return = float(df['daily_return'].mean() * 252)
        ann_vol    = float(df['daily_return'].std()  * np.sqrt(252))
        sharpe     = (ann_return - 0.04) / ann_vol if ann_vol > 0 else 0.0

        return (
            f"夏普比率統計 ({ticker}, {period}):\n"
            f"年化報酬率: {ann_return*100:.1f}%\n"
            f"年化波動率: {ann_vol*100:.1f}%\n"
            f"夏普比率: {sharpe:.2f}\n"
            f"日報酬標準差: {df['daily_return'].std()*100:.3f}%"
        )
    except Exception as e:
        return f"夏普比率計算失敗: {str(e)}"
