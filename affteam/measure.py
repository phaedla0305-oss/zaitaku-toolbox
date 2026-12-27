"""⑥ 効果測定（週次）: GA4・Search Console・A8 を同じ期間で集計し、ファネルと改善候補を出す。

出力（2026-12-28〜）:
- 公開（コミットする）: reports/weekly_日付.md（期間・取得状況・見直す記事と決まった文だけ。数字・検索語は書かない）
- 非公開（コミットしない。.gitignore）: .private/ に記事別の数字・費用の集計
Claude は呼ばない（自由記述は検索語や数字が混ざりうるので公開できず、GitHub 上では非公開の出力も残らないため）。
A8 の成果は data/metrics/asp/*.csv（date,program_id,slug,clicks,conversions,revenue）を置いた場合のみ集計。
置いていなければ「未取得」と表示する（0円とはみなさない）。
"""
from __future__ import annotations

import csv
import datetime as dt
import os

from . import gh
from .config import METRICS_DIR, PRIVATE_DIR, REPORTS_DIR, is_dry_run, today, write_json, write_text


def _read(folder: str) -> list[dict]:
    rows = []
    base = METRICS_DIR / "sample" if is_dry_run() else METRICS_DIR  # ドライランはサンプルCSVを使う
    for f in sorted((base / folder).glob("*.csv")):
        with open(f, encoding="utf-8-sig", newline="") as fp:
            rows += list(csv.DictReader(fp))
    return rows


def _num(v) -> float:
    try:
        return float(str(v).replace(",", "") or 0)
    except ValueError:
        return 0.0


def public_report(d: str, f: dict, cands: list[dict], status: dict) -> str:
    """公開リポジトリに置くレポート。期間・取得状況・見直す記事だけで、計測の数字・検索語・費用は書かない。"""
    from . import funnel

    p = f["period"]
    lines = [f"# 週次レポート {d}", "", f"対象：{p['start']}〜{p['end']}（日本時間、両端を含む）", "",
             "取得状況：" + " ／ ".join(f"{k}：{v}" for k, v in status.items()), "",
             "- 表示・訪問・クリック・成果・費用の数字は、公開の場所に書かない（2026-12-28〜）",
             "- 「未取得」は 0 ではなく、まだ値がないこと",
             "- 実行日と対象日は日本時間で決める。GA4 の日付はプロパティの設定（日本時間）、Search Console の日付は米国太平洋時間", ""]
    lines += funnel.timely_section()
    lines += ["", "## 改善候補（実績にもとづく・最大3件）", ""]
    lines += [f"- {c['title']}（{c['slug']}）— {c['todo']}" for c in cands] or ["判断の基準に届く記事がないため、結論を保留して観測を続けます。"]
    return "\n".join(lines) + "\n"


def latest_candidates(max_age_days: int = 10) -> dict:
    """企画・調査に渡す学び：いちばん新しい公開の週次レポートにある、定型の改善候補だけ（数字・検索語は含まない）。
    古いレポートしかなければ、最新のように扱わず空で返す。2026-12-21 までの旧形式（数字入り）は行の形が違うので拾わない。"""
    limit = (dt.date.fromisoformat(today()) - dt.timedelta(days=max_age_days)).isoformat()
    for p in sorted(REPORTS_DIR.glob("weekly_????-??-??.md"), reverse=True):
        d = p.stem[len("weekly_"):]
        if d > today():
            continue
        if d < limit:
            break
        found = [x[2:] for x in p.read_text(encoding="utf-8").splitlines() if x.startswith("- [改善] ")]
        return {"date": d, "candidates": found}
    return {"date": None, "candidates": []}


def latest_text() -> str:
    c = latest_candidates()
    if not c["candidates"]:
        return "（新しい改善候補なし）"
    return f"{c['date']} の週次レポートの改善候補：\n" + "\n".join(f"- {x}" for x in c["candidates"])


def run() -> dict:
    """週次の効果測定。数字の集計・改善候補の判断は、決まった基準だけで行う（有料の API は使わない）。"""
    from . import apicost, funnel, metrics, schedule

    if os.getenv("GITHUB_ACTIONS") == "true":  # 同じ日の二重実行（定時と手動）を止める
        kind, why = schedule.measured_today()
        if kind == "unknown":  # 完了扱いにすると、その日の再実行が重複として止まるので、失敗で終える
            raise SystemExit(f"効果測定を中止：{why}")
        if kind:
            print(f"::notice title=6. 効果測定を止めた（重複）::{why}")
            return {}
    d = today()
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    PRIVATE_DIR.mkdir(parents=True, exist_ok=True)
    snap = metrics.snapshot(7)
    f = funnel.build(snap)
    cands = funnel.candidates(f)
    write_json(PRIVATE_DIR / f"funnel_{d}.json", {**f, "candidates": cands})

    cost = apicost.collect(f["period"]["start"], f["period"]["end"]) if not is_dry_run() else {"status": "未取得（ドライラン）"}
    write_json(PRIVATE_DIR / f"apicost_{d}.json", cost)
    write_text(PRIVATE_DIR / f"weekly_{d}.md", f"# 週次レポート {d}（非公開）\n\n" + funnel.markdown(f, cands) + "\n"
               + apicost.markdown(cost, f["period"]))
    status = {k: metrics.public_status(snap[k]) for k in ("ga4", "search_console", "a8")}
    if status["search_console"] == "取得" and (snap["search_console"].get("data_through") or "") < f["period"]["end"]:
        status["search_console"] = "一部未取得（末日までのデータを確認できず）"
    write_text(REPORTS_DIR / f"weekly_{d}.md", public_report(d, f, cands, status))

    # 改善候補を Issue にする（同じ記事・同じ種類の Issue が開いていれば作らない）。公開の場所なので数字と検索語は書かない
    open_titles = gh.open_issue_titles()
    made = 0
    for c in cands:
        if c["title"] in open_titles:
            continue
        gh.create_issue(c["title"], f"対象の記事：`{c['slug']}`\n\n{c['todo']}\n\n（{d} の週次の計測より。数字は公開の場所に書きません）", ["kaizen"])
        made += 1
    print(f"[効果測定] {f['period']['start']}〜{f['period']['end']} ／ 取得状況 {status} ／ 改善候補 {len(cands)}件（新規起票 {made}件）")
    return f
