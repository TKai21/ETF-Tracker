# tools/strategy_tools.py
import yfinance as yf
import pandas as pd
import pandas_ta as ta
import numpy as np


def _compute_portfolio_metrics(df: pd.DataFrame, return_col: str = 'strategy_return'):
    ann_return  = float(df[return_col].mean() * 252)
    ann_vol     = float(df[return_col].std()  * np.sqrt(252))
    sharpe      = (ann_return - 0.04) / ann_vol if ann_vol > 0 else 0.0

    cum_ret     = (1 + df[return_col]).cumprod()
    rolling_max = cum_ret.cummax()
    drawdown    = (cum_ret - rolling_max) / rolling_max
    max_dd      = float(drawdown.min())
    return ann_return, ann_vol, sharpe, max_dd


def _count_trades(position_series: pd.Series, close_series: pd.Series):
    pos_diff = position_series.diff().fillna(position_series)
    trade_returns = []
    entry_price = None
    in_trade = False

    for i in range(len(position_series)):
        change = pos_diff.iloc[i]
        close = close_series.iloc[i]
        if change == 1 and not in_trade:
            entry_price = close
            in_trade = True
        elif change == -1 and in_trade and entry_price is not None:
            trade_returns.append((close - entry_price) / entry_price)
            in_trade = False

    if in_trade and entry_price is not None:
        trade_returns.append((close_series.iloc[-1] - entry_price) / entry_price)

    n_trades = len(trade_returns)
    wins = [r for r in trade_returns if r > 0]
    win_rate = len(wins) / n_trades if n_trades > 0 else 0.0
    return n_trades, win_rate


def run_trend_following(ticker: str, period: str = "5y") -> str:
    try:
        stock = yf.Ticker(ticker)
        df = stock.history(period=period).copy()

        if len(df) < 60:
            return f"資料不足，無法回測趨勢跟蹤策略（取得 {len(df)} 筆）"

        df['ma20'] = ta.sma(df['Close'], length=20)
        df['ma60'] = ta.sma(df['Close'], length=60)
        df.dropna(inplace=True)

        df['signal']          = (df['ma20'] > df['ma60']).astype(int)
        df['position']        = df['signal'].shift(1).fillna(0)
        df['close_return']    = df['Close'].pct_change()
        df['strategy_return'] = df['position'] * df['close_return']
        df.dropna(inplace=True)

        ann_return, _, sharpe, max_dd = _compute_portfolio_metrics(df)
        n_trades, win_rate = _count_trades(df['position'], df['Close'])

        current_ma20   = df['ma20'].iloc[-1]
        current_ma60   = df['ma60'].iloc[-1]
        current_signal = "黃金交叉（看多）" if current_ma20 > current_ma60 else "死亡交叉（看空）"

        return (
            f"趨勢跟蹤策略回測 ({ticker}, {period}):\n"
            f"目前訊號: {current_signal}\n"
            f"MA20: {current_ma20:.2f} | MA60: {current_ma60:.2f}\n"
            f"總交易次數: {n_trades}\n"
            f"勝率: {win_rate*100:.1f}%\n"
            f"年化報酬率: {ann_return*100:.1f}%\n"
            f"最大回撤: {max_dd*100:.1f}%\n"
            f"夏普比率: {sharpe:.2f}"
        )
    except Exception as e:
        return f"趨勢跟蹤策略失敗: {str(e)}"


def run_mean_reversion(ticker: str, period: str = "5y") -> str:
    try:
        stock = yf.Ticker(ticker)
        df = stock.history(period=period).copy()

        if len(df) < 20:
            return f"資料不足，無法回測均值回歸策略（取得 {len(df)} 筆）"

        df['ma20']    = df['Close'].rolling(20).mean()
        df['std20']   = df['Close'].rolling(20).std()
        df['z_score'] = (df['Close'] - df['ma20']) / df['std20']
        df.dropna(inplace=True)

        # Stateful signal: enter when z < -1.5, exit when z > 0.5
        signals = []
        in_pos  = False
        for z in df['z_score']:
            if not in_pos and z < -1.5:
                in_pos = True
            elif in_pos and z > 0.5:
                in_pos = False
            signals.append(1 if in_pos else 0)

        df['signal']          = signals
        df['position']        = df['signal'].shift(1).fillna(0)
        df['close_return']    = df['Close'].pct_change()
        df['strategy_return'] = df['position'] * df['close_return']
        df.dropna(inplace=True)

        ann_return, _, sharpe, max_dd = _compute_portfolio_metrics(df)
        n_trades, win_rate = _count_trades(df['position'], df['Close'])

        current_z = float(df['z_score'].iloc[-1])
        if current_z < -1.5:
            z_label = f"進場訊號（Z={current_z:.2f} < -1.5）"
        elif current_z > 0.5:
            z_label = f"出場訊號（Z={current_z:.2f} > 0.5）"
        else:
            z_label = f"持倉/觀望（Z={current_z:.2f}）"

        return (
            f"均值回歸策略回測 ({ticker}, {period}):\n"
            f"目前 Z-Score: {current_z:.2f} → {z_label}\n"
            f"總交易次數: {n_trades}\n"
            f"勝率: {win_rate*100:.1f}%\n"
            f"年化報酬率: {ann_return*100:.1f}%\n"
            f"最大回撤: {max_dd*100:.1f}%\n"
            f"夏普比率: {sharpe:.2f}"
        )
    except Exception as e:
        return f"均值回歸策略失敗: {str(e)}"
