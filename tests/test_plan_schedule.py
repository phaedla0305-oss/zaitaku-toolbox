"""1. 企画の判定（affteam/schedule.py）の検査：予算の上限の切り替え・定時の前倒し・同じ日の重複。
python tests/test_plan_schedule.py でも pytest でも動く。GitHub・API には接続しない（gh の応答はすべて偽物）。"""
import contextlib
import datetime as dt
import io
import os
import sys
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from affteam import schedule  # noqa: E402
from affteam.config import load_config  # noqa: E402

JST = dt.timezone(dt.timedelta(hours=9))
CFG = {"schedule": {"pause_until": "2026-12-01", "accelerate_from": "2026-12-01", "boost_from": "2026-12-10",
                    "boost_until": "2026-12-25", "boost_weekdays": [0, 1, 2, 3, 4]},
       "budget": {"usd_per_month": 33, "usd_per_month_boost": 120, "usd_per_month_boost_until": "2026-12-25",
                  "usd_per_plan_run": 5}}


def jst(y, m, d, hh=9, mm=17):
    return dt.datetime(y, m, d, hh, mm, tzinfo=JST)


def test_real_config_has_switch():
    b = load_config()["budget"]
    assert (b["usd_per_month"], b["usd_per_month_boost"], b["usd_per_month_boost_until"]) == (33, 120, "2026-12-25")


def test_cap_boundary():
    b = CFG["budget"]
    assert schedule.cap_for("2026-12-22", b) == 120
    assert schedule.cap_for("2026-12-25", b) == 120     # 12/25 の終わり（23:59 日本時間）まで 120
    assert schedule.cap_for("2026-12-26", b) == 33      # 12/26 0時から 33
    assert schedule.cap_for("2027-01-05", b) == 33
    assert schedule.cap_for("2026-12-22", {"usd_per_month": 33}) == 33  # 切り替えの設定がなければ通常の上限


def _budget(now, used):
    with mock.patch.object(schedule, "load_config", return_value=CFG), \
            mock.patch("affteam.apicost.collect", return_value={"status": "取得", "usd_estimate_total": used}) as col:
        r = schedule.budget_check(now)
    return r, col.call_args.args


def test_budget_switch_keeps_month_total():
    r, args = _budget(jst(2026, 12, 25, 23, 59), 40.00)
    assert r["ok"] and r["cap"] == 120 and args == ("2026-12-01", "2026-12-25")
    r, args = _budget(jst(2026, 12, 26, 0, 0), 40.00)   # 累計はリセットしない（12/1 から数える）
    assert not r["ok"] and r["cap"] == 33 and args == ("2026-12-01", "2026-12-26")
    r, _ = _budget(jst(2026, 12, 22), 115.01)           # 120 の内側でも、今回の見込み5ドルで超えるなら止める
    assert not r["ok"]
    r, _ = _budget(jst(2027, 1, 5), 27.99)              # 翌月は1月1日から数え直し、33 の内側なら動く
    assert r["ok"] and r["cap"] == 33


def test_decide_early_same_as_tuesday_schedule():
    with mock.patch.object(schedule, "load_config", return_value=CFG):
        assert schedule.decide("schedule", jst(2026, 12, 22, 7, 30)) == schedule.decide("schedule", jst(2026, 12, 22))
        d = schedule.decide("schedule", jst(2026, 12, 22, 7, 30))
        assert d["run"] and not d["research"]            # 火曜は企画のみ（調査は月曜だけ）
        assert schedule.decide("schedule", jst(2026, 12, 28))["research"]  # 月曜は調査あり（通常どおり）
        assert not schedule.decide("schedule", jst(2026, 12, 24))["research"]
        m = schedule.decide("workflow_dispatch", jst(2026, 12, 22))
        assert m["run"] and m["research"]               # ふつうの手動実行は変えない


def _dup(runs, issues=(), me="200", now=None):
    def fake(args):
        return list(runs) if args[0] == "run" else list(issues)
    with mock.patch.object(schedule, "_gh_json", side_effect=fake), mock.patch.dict(os.environ, {"GITHUB_RUN_ID": me}):
        return schedule.already_ran_today(now or jst(2026, 12, 22, 14, 0))


def R(i, created, event="schedule", title="1. 企画", status="completed", conclusion="success"):
    return {"databaseId": i, "createdAt": created, "event": event, "displayTitle": title,
            "status": status, "conclusion": conclusion}


EARLY = "1. 企画（定時の前倒し）"


def test_dedup_blocks_schedule_after_early_run():
    early = R(150, "2026-12-21T22:30:00Z", "workflow_dispatch", EARLY)  # 日本時間 12/22 7:30
    assert _dup([early])[0] == "duplicate"
    assert _dup([{**early, "status": "in_progress", "conclusion": None}])[0] == "duplicate"
    assert _dup([{**early, "status": "queued", "conclusion": ""}])[0] == "duplicate"
    # 逆向き：先に定時が動いていれば、あとの前倒しも止まる
    assert _dup([R(150, "2026-12-22T00:17:00Z")])[0] == "duplicate"


def test_dedup_jst_day_boundary():
    # UTC 12/21 14:59 ＝ 日本時間 12/21 23:59（前日）→ 数えない。UTC 12/21 15:00 ＝ 日本時間 12/22 0:00 → 数える
    assert _dup([R(150, "2026-12-21T14:59:59Z")]) is None
    assert _dup([R(150, "2026-12-21T15:00:00Z")]) is not None
    # 前日（12/21 月曜の定時）の失敗は今日に影響しない
    assert _dup([R(150, "2026-12-21T05:43:29Z", conclusion="failure")]) is None


def test_dedup_ignores_plain_manual_skipped_later_and_self():
    assert _dup([R(150, "2026-12-21T22:30:00Z", "workflow_dispatch", "1. 企画")]) is None  # ふつうの手動実行は数えない
    assert _dup([R(150, "2026-12-21T22:30:00Z", "workflow_dispatch", EARLY, conclusion="skipped")]) is None
    assert _dup([R(250, "2026-12-21T22:30:00Z", "workflow_dispatch", EARLY, status="in_progress", conclusion=None)]) is None  # 自分より後
    assert _dup([R(200, "2026-12-21T22:30:00Z", "workflow_dispatch", EARLY, status="in_progress", conclusion=None)]) is None  # 自分自身


TODAY_ISSUE = [{"createdAt": "2026-12-21T22:40:00Z", "title": "[企画] 今日"}]   # 日本時間 12/22 7:40
YESTERDAY_ISSUE = [{"createdAt": "2026-12-21T12:00:00Z", "title": "[企画] 前日"}]  # 日本時間 12/21 21:00


def test_dedup_failed_or_cancelled_run_depends_on_issues():
    for c in ("failure", "cancelled"):
        ended = R(150, "2026-12-21T22:30:00Z", "workflow_dispatch", EARLY, conclusion=c)
        assert _dup([ended], issues=[]) is None, c               # 起票の前に終わった → もう一度動かせる
        assert _dup([ended], issues=YESTERDAY_ISSUE) is None, c  # 前日の起票は数えない
        assert _dup([ended], issues=TODAY_ISSUE)[0] == "duplicate", c  # 今日の起票あり → 止める


def test_rerun_after_failure():
    # 前倒しが起票の前に失敗 → 9:17 の定時（自分より後の ID）は動ける。その定時が成功したら、3回目の前倒しは止まる
    failed = R(150, "2026-12-21T22:30:00Z", "workflow_dispatch", EARLY, conclusion="failure")
    assert _dup([failed], me="200") is None
    sched_ok = R(200, "2026-12-22T00:40:00Z")
    assert _dup([sched_ok, failed], me="300")[0] == "duplicate"
    # 前倒しが途中まで起票して失敗 → 定時は止まる（二重起票を防ぐ）
    assert _dup([failed], issues=TODAY_ISSUE, me="200")[0] == "duplicate"


def test_dedup_fails_safe():
    with mock.patch.object(schedule, "_gh_json", side_effect=RuntimeError("gh")):
        kind, reason = schedule.already_ran_today(jst(2026, 12, 22))
        assert kind == "unknown" and "確かめられない" in reason


def _run(env, dup=None, budget_ok=True):
    out = {}
    bc = {"ok": budget_ok, "reason": "予算の確認（テスト）"}
    created = []
    with mock.patch.dict(os.environ, env, clear=True), mock.patch.object(schedule, "load_config", return_value=CFG), \
            mock.patch.object(schedule, "already_ran_today", return_value=dup) as dupf, \
            mock.patch.object(schedule, "budget_check", return_value=bc) as bcf, \
            mock.patch("affteam.gh.open_issue_titles", return_value={"x"}), \
            mock.patch("affteam.gh.create_issue", side_effect=lambda *a, **k: created.append(a)), \
            mock.patch.object(schedule.dt, "datetime", wraps=dt.datetime) as fdt:
        fdt.now.return_value = jst(2026, 12, 22, 7, 30).astimezone(dt.timezone.utc)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            d = schedule.run()
        out["log"], out["dup_calls"], out["budget_calls"] = buf.getvalue(), dupf.call_count, bcf.call_count
        out["stop"], out["issues"] = d["stop"], created
    return out


def test_run_early_checks_dedup_and_budget():
    o = _run({"GITHUB_EVENT_NAME": "workflow_dispatch", "AFF_PLAN_EVENT": "schedule"})
    assert o["dup_calls"] == 1 and o["budget_calls"] == 1 and "実行=True 調査=False" in o["log"] and o["stop"] == ""
    o = _run({"GITHUB_EVENT_NAME": "workflow_dispatch", "AFF_PLAN_EVENT": "schedule"}, budget_ok=False)
    assert "実行=False" in o["log"] and o["stop"] == "budget"   # 前倒しでも予算を超えれば止まる
    o = _run({"GITHUB_EVENT_NAME": "schedule"}, dup=("duplicate", "重複"))
    assert o["budget_calls"] == 0 and "実行=False" in o["log"] and "重複のため止める" in o["log"] and o["stop"] == "duplicate"
    assert "::notice title=1. 企画を止めた（duplicate）" in o["log"]
    o = _run({"GITHUB_EVENT_NAME": "schedule"}, dup=("unknown", "確かめられない"))
    assert o["stop"] == "unknown" and "重複か確かめられないため止める" in o["log"] and "::warning title=1. 企画を止めた（unknown）" in o["log"]


def test_plain_manual_keeps_conditions_but_checks_budget():
    o = _run({"GITHUB_EVENT_NAME": "workflow_dispatch"})  # 曜日・調査の条件はこれまでどおり（いつでも実行・調査あり）、重複の確認はしない
    assert o["dup_calls"] == 0 and o["budget_calls"] == 1 and "実行=True 調査=True" in o["log"] and o["stop"] == ""
    o = _run({"GITHUB_EVENT_NAME": "workflow_dispatch"}, budget_ok=False)  # 上限を超えていれば手動でも止まる
    assert "実行=False 調査=False" in o["log"] and o["stop"] == "budget"
    body = o["issues"][0][1]
    assert "手動の「1. 企画」も同じ予算の確認を通る" in body and "手動で「1. 企画」を実行してください" not in body


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
