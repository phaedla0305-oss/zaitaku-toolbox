"""月10万円（確定・税抜）到達確率のモンテカルロ試算。前提はすべて仮定（実測は現状値のみ）。"""
import math, random, json, sys

N = 20000
START = (2026, 12)          # 12/10開始 → 12月を第0月
HORIZONS = {"2027-04（計画目標）": 4, "2027-12（12か月後）": 12, "2028-12（24か月後）": 24}

def lognorm(med, lo, hi):
    # lo〜hi を約90%区間とする対数正規
    s = (math.log(hi) - math.log(lo)) / (2 * 1.645)
    return math.exp(random.gauss(math.log(med), s))

def run(ad_budget_yen, ads_allowed_p, articles_per_month, seed=1):
    random.seed(seed)
    hit = {k: 0 for k in HORIZONS}
    rev_at = {k: [] for k in HORIZONS}
    first = []
    for _ in range(N):
        pv_max = lognorm(40, 8, 300)          # 記事1本が成熟したときの月間PV（github.io・体験談なし）
        tau = random.uniform(3, 9)            # 成熟までの時定数（月）
        idx = random.uniform(0.5, 0.9)        # 検索登録される割合
        penalty = random.random() < 0.30      # 大量生成コンテンツとして評価が落ちる
        click = lognorm(0.03, 0.01, 0.08)     # 記事→広告クリック率
        cvr = lognorm(0.01, 0.003, 0.03)      # クリック→成約
        reward = random.uniform(3000, 5500)   # 案件ミックスの平均報酬（1,000/5,100/6,000円）
        approve = random.uniform(0.70, 0.86)  # 確定率
        ads_ok = random.random() < ads_allowed_p   # 記事を着地先にするSNS広告が規約上許可される
        cpc = lognorm(80, 30, 250)            # X等の広告のクリック単価（円）
        ad_click = click * random.uniform(0.3, 0.8)  # 広告流入は検索より誘導率が低い
        lag = 2                               # 発生→確定の月数
        gen = []
        first_m = None
        for m in range(0, 24 + lag + 1):
            # 記事の年齢ごとのPV
            pv = 0.0
            n0 = 6
            ages = [m + 2] * n0 + [m - j for j in range(m + 1) for _ in range(articles_per_month)]
            for a in ages:
                if a > 0:
                    pv += pv_max * (1 - math.exp(-a / tau))
            pv *= idx * (0.1 if penalty and m >= 3 else 1.0)
            r = pv * click * cvr * reward
            if ads_ok and ad_budget_yen:
                r += (ad_budget_yen / cpc) * ad_click * cvr * reward
            gen.append(r * approve)
        for m in range(24 + 1):
            conf = gen[m - lag] if m - lag >= 0 else 0.0
            if conf >= 100000 and first_m is None:
                first_m = m
        for k, h in HORIZONS.items():
            if first_m is not None and first_m <= h:
                hit[k] += 1
            rev_at[k].append(gen[h - lag] if h - lag >= 0 else 0.0)
        first.append(first_m)
    out = {}
    for k in HORIZONS:
        v = sorted(rev_at[k])
        out[k] = {"p_hit": round(hit[k] / N * 100, 1),
                  "confirmed_median": round(v[N // 2]), "p90": round(v[int(N * .9)])}
    return out

if __name__ == "__main__":
    res = {
        "A 現状（広告0・週4本）": run(0, 0, 17),
        "B 広告25,000円/月・許可確率30%・週4本": run(25000, 0.30, 17),
        "C 広告25,000円/月・許可済みと仮定・週4本": run(25000, 1.0, 17),
        "D 広告50,000円/月・許可済み・週8本（API自動チャージで上限なし）": run(50000, 1.0, 34),
    }
    json.dump(res, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
