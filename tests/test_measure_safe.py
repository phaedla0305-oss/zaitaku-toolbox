"""6. 効果測定の検査：日本時間の期間・月の上限・公開する内容・同じ日の重複・未取得を0にしないこと。
GitHub・GA4・Claude には接続しない（応答はすべて偽物）。"""
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from affteam import apicost, config, funnel, gh, measure, metrics, schedule  # noqa: E402

SECRET = [98765, 87654, 76543]  # 公開の場所に出てはいけない数字の目印
SLUG = "softbank-air-price-up-switch-total-cost"


def freeze(monkeypatch, *utc):
    class D(dt.datetime):
        @classmethod
        def now(cls, tz=None):
            return dt.datetime(*utc, tzinfo=dt.timezone.utc).astimezone(tz)
    for m in (metrics.dt, config._dt):
        monkeypatch.setattr(m, "datetime", D)


@pytest.mark.parametrize("utc,today,period", [
    ((2026, 12, 27, 22, 0), "2026-12-28", ("2026-12-21", "2026-12-27")),   # 月曜 7:00 JST（UTCでは日曜）
    ((2026, 12, 28, 0, 58), "2026-12-28", ("2026-12-21", "2026-12-27")),   # 遅れて 9:58 JST に動いても同じ期間
    ((2026, 12, 27, 14, 59), "2026-12-27", ("2026-12-20", "2026-12-26")),  # 日曜 23:59 JST
    ((2026, 12, 27, 15, 0), "2026-12-28", ("2026-12-21", "2026-12-27")),   # 月曜 0:00 JST
])
def test_period_is_jst(monkeypatch, utc, today, period):
    freeze(monkeypatch, *utc)
    assert config.today() == today and metrics._period(7) == period


def snap(through="2026-12-27", a8=None):
    return {"period": {"start": "2026-12-21", "end": "2026-12-27"},
            "ga4": {"status": "取得", "pages": {SLUG: {"pageviews": SECRET[0], "users": SECRET[1]}}, "ad_events": []},
            "search_console": {"status": "取得", "data_through": through, "pages": {SLUG: {
                "impressions": SECRET[2], "clicks": 1, "queries": [{"query": "ひみつの検索語", "impressions": SECRET[2], "clicks": 1, "position": 3.0}]}}},
            "a8": a8 or {"status": "未取得（A8の成果CSVがない）"}}


@pytest.fixture
def go(monkeypatch, tmp_path, capsys):
    def _go(budget_ok, s=None, insights=()):
        calls, issues = [], []
        monkeypatch.delenv("AFF_DRY_RUN", raising=False)
        monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
        monkeypatch.setattr(measure, "REPORTS_DIR", tmp_path / "reports")
        monkeypatch.setattr(measure, "PRIVATE_DIR", tmp_path / "private")
        monkeypatch.setattr(metrics, "snapshot", lambda days: s or snap())
        monkeypatch.setattr(schedule, "budget_check", lambda per_run=None: {"ok": budget_ok, "reason": "理由"})
        monkeypatch.setattr(apicost, "collect", lambda *a: {"status": "未取得（テスト）"})
        monkeypatch.setattr(measure, "claude", lambda *a, **k: calls.append(1) or json.dumps({"insights": list(insights)}))
        monkeypatch.setattr(gh, "open_issue_titles", lambda: set())
        monkeypatch.setattr(gh, "create_issue", lambda t, b, l: issues.append(t + b))
        measure.run()
        pub = "".join(p.read_text(encoding="utf-8") for p in (tmp_path / "reports").glob("*"))
        return calls, pub + "".join(issues) + capsys.readouterr().out, issues, tmp_path
    return _go


def test_over_budget_never_calls_claude_but_still_reports(go):
    calls, public, issues, tmp = go(False)
    assert calls == [] and issues and "2026-12-21〜2026-12-27" in public
    assert str(SECRET[0]) in "".join(p.read_text(encoding="utf-8") for p in (tmp / "private").glob("*"))  # 詳細は非公開側に残る


def test_public_side_has_no_figures(go):
    calls, public, _, _ = go(True, insights=["読者の疑問に先に答える", "表示が12回増えた"])
    assert calls == [1]
    flat = public.replace(",", "")
    assert not [n for n in SECRET if str(n) in flat] and "ひみつの検索語" not in public
    assert "読者の疑問に先に答える" in public and "12回増えた" not in public
    assert "a8：未取得" in public


def test_not_fetched_is_not_zero(go):
    f = funnel.build(snap(through="2026-12-25"))
    other = [r for r in f["rows"] if r["slug"] != SLUG]
    assert other and all(r["impressions"] is None for r in other)          # まだ確定していない日がある
    assert next(r for r in f["rows"] if r["slug"] == SLUG)["impressions"] == SECRET[2]
    assert all(r["impressions"] == 0 for r in funnel.build(snap())["rows"] if r["slug"] != SLUG)  # 期間の終わりまで確定
    assert f["revenue"] is None and f["conversions"] is None
    assert "一部未取得" in go(False, snap(through="2026-12-25"))[1]


def test_error_text_is_not_published():
    assert metrics.public_status({"status": "未取得（PermissionDenied: properties/1 someone）"}) == "未取得"


def test_same_day_runs(monkeypatch):
    monkeypatch.setenv("GITHUB_RUN_ID", "200")
    now = dt.datetime(2026, 12, 28, 9, 0, tzinfo=dt.timezone(dt.timedelta(hours=9)))

    def why(**r):
        base = {"databaseId": 150, "createdAt": "2026-12-27T21:30:00Z", "status": "completed", "conclusion": "success"}
        monkeypatch.setattr(schedule, "_gh_json", lambda a: [{**base, **r}])
        return schedule.measured_today(now)
    assert why() and why(status="in_progress", conclusion=None)
    assert not why(createdAt="2026-12-27T14:59:59Z")                      # 日本時間では前日
    assert not why(conclusion="failure") and not why(databaseId=200) and not why(databaseId=250)
    monkeypatch.setattr(schedule, "_gh_json", lambda a: 1 / 0)
    assert "確かめられない" in schedule.measured_today(now)


def test_duplicate_stops_before_fetching(monkeypatch):
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    monkeypatch.setattr(schedule, "measured_today", lambda: "すでに完了")
    monkeypatch.setattr(metrics, "snapshot", lambda days: 1 / 0)
    assert measure.run() == {}


LOG = "[API] Claude 使用トークン: 入力 1000000 / 出力 0 / キャッシュ読込 0 / Web検索 0回\n"


def test_cost_counts_all_claude_steps_in_jst(monkeypatch):
    seen = []

    def fake(a):
        if a[1] == "list":
            seen.append((a[3], a[5]))
            return json.dumps([{"databaseId": 1, "conclusion": "success"}, {"databaseId": 2, "conclusion": "skipped"},
                               {"databaseId": 9, "conclusion": None}])
        assert a[2] == "1"
        return LOG
    monkeypatch.setattr(apicost, "_gh", fake)
    monkeypatch.setattr(apicost.shutil, "which", lambda x: "gh")
    monkeypatch.setenv("GITHUB_RUN_ID", "9")
    c = apicost.collect("2026-12-01", "2026-12-28")
    assert c["status"] == "取得" and c["usd_estimate_total"] == round(len(apicost.STEPS) * apicost.PRICE["in"] * 1e6, 2)
    assert {s[1] for s in seen} == {"2026-12-01T00:00:00+09:00..2026-12-28T23:59:59+09:00"}
    uses = {p.name for p in (ROOT / ".github/workflows").glob("*.yml")
            if "secrets.ANTHROPIC_API_KEY" in p.read_text(encoding="utf-8")}
    assert uses <= set(apicost.STEPS)                                      # Claude を使う工程が集計から漏れたら気づく


def test_unreadable_log_blocks_instead_of_undercounting(monkeypatch):
    def fake(a):
        if a[1] == "list":
            return json.dumps([{"databaseId": 1, "conclusion": "success"}])
        raise subprocess.CalledProcessError(1, "gh")
    monkeypatch.setattr(apicost, "_gh", fake)
    monkeypatch.setattr(apicost.shutil, "which", lambda x: "gh")
    assert apicost.collect("2026-12-01", "2026-12-28")["status"].startswith("未取得")
    r = schedule.budget_check(per_run=1.0)
    assert not r["ok"]


def test_budget_reason_has_no_amount(monkeypatch):
    for used in (SECRET[0], 0.0):
        monkeypatch.setattr(apicost, "collect", lambda *a: {"status": "取得", "usd_estimate_total": used})
        r = schedule.budget_check(per_run=1.0)
        assert r["ok"] is (used == 0.0) and not any(c.isdigit() for c in r["reason"]) and "$" not in r["reason"]


def test_workflow_commits_only_public_files():
    t = (ROOT / ".github/workflows/6-measure.yml").read_text(encoding="utf-8")
    y = yaml.safe_load(t)
    assert y["jobs"]["measure"]["env"]["TZ"] == "Asia/Tokyo"
    assert "git add reports data" not in t and "git add reports/ " not in t and "upload-artifact" not in t
    assert "git commit" not in (ROOT / ".github/workflows/8-metrics.yml").read_text(encoding="utf-8")
    assert ".private/" in (ROOT / ".gitignore").read_text(encoding="utf-8")
