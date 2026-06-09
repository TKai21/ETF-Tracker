# main.py
from agents.supervisor import StockSupervisor


def main():
    supervisor = StockSupervisor()
    print("=== 股票量化多 Agent 分析系統 ===\n")

    while True:
        ticker = input("輸入股票代號（e.g. TSM, NVDA, 2330.TW）或 quit：").strip()
        if ticker.lower() in ('quit', 'q', ''):
            print("Goodbye.")
            break

        print(f"\n啟動三個獨立 Agent 並行分析 {ticker}...\n")
        result = supervisor.analyze(ticker)

        sep = "=" * 60
        print(f"\n{sep}")
        print(f"Quant Agent（{result['quant']['iterations']} 次迭代）")
        print(sep)
        print(result['quant']['conclusion'])

        print(f"\n{sep}")
        print(f"Strategy Agent（{result['strategy']['iterations']} 次迭代）")
        print(sep)
        print(result['strategy']['conclusion'])

        print(f"\n{sep}")
        print("News Agent")
        print(sep)
        print(result['news']['conclusion'])

        print(f"\n{sep}")
        print("Supervisor 最終結論")
        print(sep)
        print(result['final'])
        print(f"{sep}\n")


if __name__ == "__main__":
    main()
