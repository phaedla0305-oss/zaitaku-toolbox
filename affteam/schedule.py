"""定時の自動企画を実行するかを判定する（config.yaml の schedule）。

- pause_until より前：定時実行は止める（手動実行は動く）
- accelerate_from より前：月曜のみ実行
- accelerate_from 以降：月曜と木曜に実行。調査（Web検索）は月曜のみ
- boost_from〜boost_until：boost_weekdays の曜日に実行（2026-12 の集中期間、運営者決定 2026-12-02）
- 「定時の前倒し」（手動実行で as_schedule=true、2026-12-22）：定時と同じ判定・同じ予算の確認をする。
  同じ日（日本時間）に定時か前倒しの実行がすでにあれば、どちらも動かさない（二重の起票を防ぐ）
- 月の予算の確認は、定時・前倒し・ふつうの手動実行のすべてで行う（2026-12-22。手動でも予算を迂回しない）。
  ふつうの手動実行の曜日・調査の条件（いつでも実行・調査あり）は変えない
- 止めた理由は GITHUB_OUTPUT の stop（duplicate／unknown／budget）と、実行の要約・注記に残す
"""
from __future__ import annotations

import datetime as dt
import json
import os

from .config import load_config


def decide(event: str, now: dt.datetime | None = None) -> dict:
    now = now or (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=9))  # 日本時間
    today, wd = now.date().isoformat(), now.weekday()  # 月=0, 木=3
    s = load_config().get("schedule", {})
    if event != "schedule":
        return {"run": True, "research": True, "reason": "手動実行"}
    if today < s.get("pause_until", "0000"):
        return {"run": False, "research": False, "reason": f"{s['pause_until']} まで定時の自動企画は休止中（API費用を抑える期間）"}
    if today < s.get("accelerate_from", "9999"):
        return {"run": wd == 0, "research": wd == 0, "reason": "通常（月曜のみ）"}
    if s.get("boost_from", "9999") <= today <= s.get("boost_until", "0000"):
        days = s.get("boost_weekdays", [0, 1, 2, 3, 4])
        return {"run": wd in days, "research": wd == 0, "reason": f"集中期間（{s['boost_until']} まで、平日）"}
    return {"run": wd in (0, 3), "research": wd == 0, "reason": "加速（月曜・木曜）"}


def budget_check(now: dt.datetime | None = None, per_run: float | None = None) -> dict:
    """当月の推定 API 費用（実行ログから集計）＋次の実行の見込み額が、月の予算を超えないか。
    reason は公開のログ・Issue に出るので、金額を書かない（2026-12-28）。per_run を渡すと、企画以外の見込み額で確かめる。"""
    from . import apicost
    now = now or (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=9))
    b = load_config().get("budget", {})
    cap = cap_for(now.date().isoformat(), b)
    per_run = float(b.get("usd_per_plan_run", 0) or 0) if per_run is None else per_run
    if not cap:
        return {"ok": True, "reason": "予算上限なし"}
    month_start = now.date().replace(day=1).isoformat()
    c = apicost.collect(month_start, now.date().isoformat())
    if c.get("status") != "取得":
        # 集計できないときは安全側に倒して止める
        return {"ok": False, "reason": f"当月の API 費用を集計できないため停止（{c.get('status')}）"}
    used = c["usd_estimate_total"]
    ok = used + per_run <= cap
    return {"ok": ok, "used": used, "cap": cap,
            "reason": "当月の推定額に今回の見込みを足しても、月の上限の内側" if ok
            else "当月の推定額に今回の見込みを足すと、月の上限を超える"}


def cap_for(today: str, b: dict) -> float:
    """その日（日本時間）の月の上限。usd_per_month_boost_until の日の終わりまでは boost、翌日0時から通常（2026-12-22）。"""
    until = b.get("usd_per_month_boost_until")
    if until and b.get("usd_per_month_boost") and today <= str(until):
        return float(b["usd_per_month_boost"])
    return float(b.get("usd_per_month", 0) or 0)


def _gh_json(args: list[str]):
    from .apicost import _gh
    return json.loads(_gh(args) or "[]")


def _jst_date(iso: str) -> str:
    t = dt.datetime.fromisoformat(iso.replace("Z", "+00:00"))
    return (t.astimezone(dt.timezone(dt.timedelta(hours=9)))).date().isoformat()


def already_ran_today(now: dt.datetime | None = None) -> tuple[str, str] | None:
    """同じ日（日本時間）に、定時か「定時の前倒し」の実行がすでにあれば (種類, 理由) を返す（なければ None）。
    種類は duplicate（重複）か unknown（確かめられない）。
    - 実行中・待機中・成功した実行があれば止める
    - 失敗・中止（cancelled）した実行は、その日に企画の Issue（kikaku）がもう起票されていれば止める
      （途中まで起票した場合の二重起票を防ぐ）。起票の前に終わっていれば止めない（定時や前倒しをもう一度動かせる）
    - スキップと、自分より後に作られた実行は数えない。GitHub に問い合わせられないときは安全側に倒して止める"""
    now = now or (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=9))
    today, me = now.date().isoformat(), os.getenv("GITHUB_RUN_ID", "")
    try:
        runs = _gh_json(["run", "list", "--workflow", "1-plan.yml", "--limit", "30",
                         "--json", "databaseId,createdAt,event,displayTitle,status,conclusion"])
        # 自分より前に作られた実行だけを数える（同時に動いたときに、両方が止まらず先の1つだけが動くように）
        same = [r for r in runs if str(r.get("databaseId")) != me and _jst_date(r["createdAt"]) == today
                and (not me.isdigit() or int(r.get("databaseId", 0)) < int(me))
                and (r.get("event") == "schedule" or EARLY in (r.get("displayTitle") or ""))
                and r.get("conclusion") != "skipped"]
        if not same:
            return None
        if any(r.get("status") != "completed" or r.get("conclusion") == "success" for r in same):
            return "duplicate", f"{today} の定時（または前倒し）の企画がすでに実行中か完了"
        issues = _gh_json(["issue", "list", "--label", "kikaku", "--state", "all", "--limit", "30",
                           "--json", "createdAt,title"])
        if any(_jst_date(i["createdAt"]) == today for i in issues):
            return "duplicate", f"{today} の企画は途中で失敗・中止したが、企画の Issue はもう起票されている（二重起票を防ぐ）"
        return None
    except Exception as e:  # noqa: BLE001
        return "unknown", f"同じ日の実行を確かめられないため止める（{type(e).__name__}）"


EARLY = "定時の前倒し"


def measured_today(now: dt.datetime | None = None) -> str:
    """同じ日（日本時間）に「6. 効果測定」がすでに動いたか、動いていれば理由を返す（定時・手動とも。なければ空）。
    失敗・中止・スキップした実行と、自分より後の実行は数えない。確かめられないときは安全側に倒して止める。"""
    now = now or (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=9))
    today, me = now.date().isoformat(), os.getenv("GITHUB_RUN_ID", "")
    try:
        for r in _gh_json(["run", "list", "--workflow", "6-measure.yml", "--limit", "30",
                           "--json", "databaseId,createdAt,status,conclusion"]):
            if str(r["databaseId"]) == me or (me.isdigit() and int(r["databaseId"]) > int(me)):
                continue
            if _jst_date(r["createdAt"]) == today and (r.get("status") != "completed" or r.get("conclusion") == "success"):
                return f"{today} の効果測定がすでに実行中か完了"
        return ""
    except Exception as e:  # noqa: BLE001
        return f"同じ日の実行を確かめられない（{type(e).__name__}）"


def run() -> dict:
    # 「定時の前倒し」は、定時と同じ判定・予算の確認をする（2026-12-22。ワークフローが AFF_PLAN_EVENT=schedule を渡す）
    event = os.getenv("AFF_PLAN_EVENT") or os.getenv("GITHUB_EVENT_NAME", "workflow_dispatch")
    d = decide(event)
    stop = ""
    if d["run"] and event == "schedule":
        dup = already_ran_today()
        if dup:
            stop = dup[0]
            label = "重複のため止める：" if stop == "duplicate" else "重複か確かめられないため止める："
            d.update(run=False, research=False, reason=label + dup[1])
    if d["run"]:  # 予算の確認は手動実行も含めてすべて（2026-12-22）
        bc = budget_check()
        print(f"[予算] {bc['reason']}")
        if not bc["ok"]:
            stop = "budget"
            d.update(run=False, research=False, reason="月の予算上限のため停止：" + bc["reason"])
            from . import gh
            title = f"[予算] {dt.date.today():%Y-%m} の自動企画を停止しました"
            if title not in gh.open_issue_titles():
                body = (bc["reason"] + "\n\n続ける場合は、運営者が config.yaml の budget（上限）を見直してください。"
                        "手動の「1. 企画」も同じ予算の確認を通るため、上限を超えている間は手動でも企画は作られません。")
                gh.create_issue(title, body, ["budget"])
    jst_today = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=9)).date().isoformat()
    # 企画ファイル名に使う日付（date.today()、ワークフローの TZ に従う）と日本時間の日付。ずれていれば記録で分かるようにする
    print(f"[予定] 日付：実行環境 {dt.date.today().isoformat()} ／ 日本時間 {jst_today}")
    print(f"[予定] 実行={d['run']} 調査={d['research']} ／ {d['reason']}")
    if stop:  # 止めた理由を、実行の一覧・要約から見分けられるようにする
        level = "warning" if stop in ("unknown", "budget") else "notice"
        print(f"::{level} title=1. 企画を止めた（{stop}）::{d['reason']}")
        summary = os.getenv("GITHUB_STEP_SUMMARY")
        if summary:
            with open(summary, "a", encoding="utf-8") as f:
                f.write(f"### 1. 企画：止めた（{stop}）\n\n{d['reason']}\n")
    d["stop"] = stop
    out = os.getenv("GITHUB_OUTPUT")
    if out:
        run_flag = "true" if d["run"] else "false"
        research_flag = "true" if d["research"] else "false"
        with open(out, "a", encoding="utf-8") as f:
            f.write("run=" + run_flag + "\n")
            f.write("research=" + research_flag + "\n")
            f.write("stop=" + stop + "\n")
    return d
