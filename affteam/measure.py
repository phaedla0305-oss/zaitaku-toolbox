"""⑥ 効果測定（週次）: GA4・Search Console・A8 を同じ期間で集計し、ファネルと改善候補を出す。

出力（2026-12-28〜）:
- 公開（コミットする）: reports/weekly_日付.md（期間・取得状況・見直す記事だけ。数字は書かない）、
  （データが十分なときのみ）reports/latest_insights.json（数字を含む行は除く）
- 非公開（コミットしない。.gitignore）: .private/ に記事別の数字・費用の集計
A8 の成果は data/metrics/asp/*.csv（date,program_id,slug,clicks,conversions,revenue）を置いた場合のみ集計。
置いていなければ「未取得」と表示する（0円とはみなさない）。
"""
from __future__ import annotations

import csv
import json
import os
import re

from . import gh
from .config import METRICS_DIR, PRIVATE_DIR, REPORTS_DIR, is_dry_run, load_config, render, today, write_json, write_text
from .llm import claude, extract_json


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


CLAUDE_USD = 1.0  # 学びのまとめ1回の見込み額（ドル、多めに見る）。月の上限の確認に使う


def _ai_allowed() -> tuple[bool, str]:
    """Claude を呼んでよいか。月の上限（config.yaml の budget）の内側だと確かめられたときだけ True。"""
    from . import schedule

    r = schedule.budget_check(per_run=CLAUDE_USD)
    return bool(r["ok"]), r["reason"]


def public_report(d: str, f: dict, cands: list[dict], insights: list[str], status: dict) -> str:
    """公開リポジトリに置くレポート。期間・取得状況・見直す記事だけで、計測の数字・検索語・費用は書かない。"""
    from . import funnel

    p = f["period"]
    lines = [f"# 週次レポート {d}", "", f"対象：{p['start']}〜{p['end']}（日本時間、両端を含む）", "",
             "取得状況：" + " ／ ".join(f"{k}：{v}" for k, v in status.items()), "",
             "- 表示・訪問・クリック・成果・費用の数字は、公開の場所に書かない（2026-12-28〜）",
             "- 「未取得」は 0 ではなく、まだ値がないこと", ""]
    lines += funnel.timely_section()
    lines += ["", "## 改善候補（実績にもとづく・最大3件）", ""]
    lines += [f"- {c['title']}" for c in cands] or ["判断の基準に届く記事がないため、結論を保留して観測を続けます。"]
    if insights:
        lines += ["", "## 学び（Claude）", *[f"- {i}" for i in insights]]
    return "\n".join(lines) + "\n"


def run() -> dict:
    """週次の効果測定。数字の集計・改善候補は API を使わずに出す。
    Claude は、改善候補が出て（＝判断に足るデータがあって）、月の上限の内側のときだけ 1 回呼び、企画向けの学びをまとめる。"""
    from . import apicost, funnel, metrics, schedule

    if os.getenv("GITHUB_ACTIONS") == "true":  # 同じ日の二重実行（定時と手動）を止める
        why = schedule.measured_today()
        if why:
            print(f"::notice title=6. 効果測定を止めた（重複）::{why}")
            return {}
    d = today()
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    PRIVATE_DIR.mkdir(parents=True, exist_ok=True)
    snap = metrics.snapshot(7)
    f = funnel.build(snap)
    cands = funnel.candidates(f)
    write_json(PRIVATE_DIR / f"funnel_{d}.json", {**f, "candidates": cands})

    insights, ai = [], "改善候補がないため呼ばない"
    if cands and not is_dry_run():
        ok, ai = _ai_allowed()
        if ok:
            result = extract_json(claude(
                render("system_claude"), render("analyze", metrics=f, goal=cands), effort="medium",
                stub=json.dumps({"summary_md": "", "insights": []}, ensure_ascii=False)))
            # 学びは公開ファイルに残るので、数字を含む行は使わない
            insights = [i for i in result.get("insights", [])[:5] if not re.search(r"\d", str(i))]
    cost = apicost.collect(f["period"]["start"], f["period"]["end"]) if not is_dry_run() else {"status": "未取得（ドライラン）"}
    write_json(PRIVATE_DIR / f"apicost_{d}.json", cost)
    write_text(PRIVATE_DIR / f"weekly_{d}.md", f"# 週次レポート {d}（非公開）\n\n" + funnel.markdown(f, cands) + "\n"
               + apicost.markdown(cost, f["period"]))
    status = {k: metrics.public_status(snap[k]) for k in ("ga4", "search_console", "a8")}
    if status["search_console"] == "取得" and (snap["search_console"].get("data_through") or "") < f["period"]["end"]:
        status["search_console"] = "一部未取得（期間の終わりの日が、まだ確定していない）"
    write_text(REPORTS_DIR / f"weekly_{d}.md", public_report(d, f, cands, insights, status))
    if insights:
        write_json(REPORTS_DIR / "latest_insights.json", {"date": d, "insights": insights})

    # 改善候補を Issue にする（同じ記事・同じ種類の Issue が開いていれば作らない）。公開の場所なので数字と検索語は書かない
    open_titles = gh.open_issue_titles()
    made = 0
    for c in cands:
        if c["title"] in open_titles:
            continue
        gh.create_issue(c["title"], f"対象の記事：`{c['slug']}`\n\n{c['todo']}\n\n（{d} の週次の計測より。数字は公開の場所に書きません）", ["kaizen"])
        made += 1
    print(f"[効果測定] {f['period']['start']}〜{f['period']['end']} ／ 取得状況 {status} ／ 改善候補 {len(cands)}件（新規起票 {made}件） ／ Claude：{ai}")
    return f
