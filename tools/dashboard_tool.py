# tools/dashboard_tool.py
from datetime import date

import yfinance as yf


def get_market_status() -> dict:
    """
    回傳 {"status": str, "last_trade_date": str}
    status: "即時" | "上一交易日" | "休市"
    """
    try:
        hist = yf.Ticker("0050.TW").history(period="5d")
        if hist is None or hist.empty:
            return {"status": "休市", "last_trade_date": ""}
        last_dt = hist.index[-1].date()
        last_trade_date = last_dt.strftime("%Y-%m-%d")
        status = "即時" if last_dt == date.today() else "上一交易日"
        return {"status": status, "last_trade_date": last_trade_date}
    except Exception:
        return {"status": "休市", "last_trade_date": ""}


def get_dashboard_data(tickers: list[str], etf_name_map: dict[str, str]) -> dict:
    """
    回傳完整儀表板資料。tickers 為空時回傳空結構。
    Never raises。
    """
    today = date.today().isoformat()

    if not tickers:
        market = get_market_status()
        return {
            "date": today,
            "market_status": market["status"],
            "last_trade_date": market["last_trade_date"],
            "summary": {"count": 0, "up": 0, "down": 0, "total_volume_b": 0.0},
            "items": [],
            "history": {"dates": [], "series": []},
        }

    market = get_market_status()
    items: list[dict] = []
    history_closes: dict[str, list] = {}  # ticker → [(date_label, close), ...]

    for ticker in tickers:
        name = etf_name_map.get(ticker, ticker)
        try:
            hist = yf.Ticker(ticker).history(period="10d")
            if hist is None or hist.empty or len(hist) < 2:
                raise ValueError("insufficient data")

            close_series = hist["Close"]
            last_close = float(close_series.iloc[-1])
            prev_close = float(close_series.iloc[-2])
            volume     = int(hist["Volume"].iloc[-1])
            last_idx   = hist.index[-1]
            data_date  = f"{last_idx.month:02d}/{last_idx.day:02d}"
            change     = round(last_close - prev_close, 2)
            change_pct = round((last_close - prev_close) / prev_close * 100, 2)

            items.append({
                "ticker":     ticker,
                "name":       name,
                "status":     market["status"],
                "price":      round(last_close, 2),
                "change":     change,
                "change_pct": change_pct,
                "volume":     volume,
                "data_date":  data_date,
            })

            # 取最後 5 筆做歷史圖
            tail5 = hist.tail(5)
            history_closes[ticker] = [
                (f"{idx.month:02d}/{idx.day:02d}", float(row["Close"]))
                for idx, row in tail5.iterrows()
            ]
        except Exception:
            items.append({
                "ticker":     ticker,
                "name":       name,
                "status":     market["status"],
                "price":      None,
                "change":     None,
                "change_pct": None,
                "volume":     None,
                "data_date":  None,
            })

    # Summary
    up   = sum(1 for i in items if i["change_pct"] is not None and i["change_pct"] > 0)
    down = sum(1 for i in items if i["change_pct"] is not None and i["change_pct"] < 0)
    total_vol_b = sum(i["volume"] / 1e8 for i in items if i["volume"] is not None)

    # History — 取第一個有資料的 ticker 的日期標籤
    date_labels: list[str] = []
    if history_closes:
        first_pairs = next(iter(history_closes.values()))
        date_labels = [d for d, _ in first_pairs]

    series = []
    for ticker, pairs in history_closes.items():
        if not pairs:
            continue
        base = pairs[0][1]
        if base == 0:
            continue
        values = [round((close - base) / base * 100, 2) for _, close in pairs]
        series.append({"ticker": ticker.replace(".TW", ""), "values": values})

    return {
        "date":            today,
        "market_status":   market["status"],
        "last_trade_date": market["last_trade_date"],
        "summary": {
            "count":          len(tickers),
            "up":             up,
            "down":           down,
            "total_volume_b": round(total_vol_b, 2),
        },
        "items":   items,
        "history": {"dates": date_labels, "series": series},
    }
