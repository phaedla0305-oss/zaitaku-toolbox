"""X広告の「8万円使うと8万円クレジット」オファーの事前試算（2026-12-06）。
前提は docs/simulation-100k_2026-12-02.md（tools/sim100k.py）と同じ仮定で、広告の部分だけを取り出す。実測はまだない。"""
import math, random, json, sys

N = 50000

def lognorm(med, lo, hi):
    s = (math.log(hi) - math.log(lo)) / (2 * 1.645)
    return math.exp(random.gauss(math.log(med), s))

def run(cash, credit, seed=7):
    random.seed(seed)
    rev = []
    for _ in range(N):
        cpc = lognorm(80, 30, 250)                      # 記事へのクリック単価（円）
        click = lognorm(0.03, 0.01, 0.08)               # 記事→広告クリック率
        ad_click = click * random.uniform(0.3, 0.8)     # 広告で来た人は検索より誘導率が低い
        cvr = lognorm(0.01, 0.003, 0.03)                # 広告クリック→成約
        reward = random.uniform(3000, 5500)             # 3案件の平均報酬
        approve = random.uniform(0.70, 0.86)            # 確定率
        visits = (cash + credit) / cpc
        rev.append(visits * ad_click * cvr * reward * approve)
    rev.sort()
    q = lambda p: round(rev[int(N * p)])
    return {"spend_cash": cash, "credit": credit, "median": q(.5), "p90": q(.9), "p99": q(.99),
            "p_breakeven_cash": round(sum(r >= cash for r in rev) / N * 100, 2)}

if __name__ == "__main__":
    res = {
        "記事着地の広告・現金8万円＋クレジット8万円（A8の許可が出た場合）": run(80000, 80000),
        "記事着地の広告・現金1.5万円のみ（今の予算を記事着地に回した場合）": run(15000, 0),
        "記事着地の広告・試験 現金5,000円": run(5000, 0),
    }
    out = json.dumps(res, ensure_ascii=False, indent=1)
    print(out)
    if len(sys.argv) > 1:
        open(sys.argv[1], "w", encoding="utf-8").write(out)
