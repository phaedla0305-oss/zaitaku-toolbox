"""企画・調査・改稿に、古い計測を「最新」として渡さないことの検査（外部には接続しない）。"""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from affteam import measure, plan, research, rewrite  # noqa: E402

TODO = "検索語に合わせてタイトル・説明文を見直す。"
F = {"period": {"start": "2026-12-21", "end": "2026-12-27"}}
CAND = {"slug": "abc", "title": "[改善] 表示されるがクリックされない: 記事A", "todo": TODO, "body": "表示 98765回"}


@pytest.fixture
def reports(monkeypatch, tmp_path):
    monkeypatch.setattr(measure, "REPORTS_DIR", tmp_path)
    monkeypatch.setattr(measure, "today", lambda: "2026-12-31")

    def put(day, cands=(CAND,)):
        (tmp_path / f"weekly_{day}.md").write_text(measure.public_report(day, F, list(cands), {"ga4": "取得"}), encoding="utf-8")
    return tmp_path, put


def test_newest_public_candidates_only(reports):
    _, put = reports
    put("2026-12-21")
    put("2026-12-28", [{**CAND, "slug": "new"}])
    put("2027-01-04", [{**CAND, "slug": "future"}])        # 日付が先のファイルは使わない
    t = measure.latest_text()
    assert "2026-12-28" in t and "（new）" in t and TODO in t and "abc" not in t and "future" not in t and "98765" not in t


def test_newest_without_candidates_does_not_fall_back(reports):
    _, put = reports
    put("2026-12-22")
    put("2026-12-28", [])
    assert measure.latest_candidates() == {"date": "2026-12-28", "candidates": []}


def test_stale_or_old_format_is_empty(reports, monkeypatch):
    tmp, put = reports
    assert measure.latest_text() == "（新しい改善候補なし）"
    put("2026-12-20")                                      # 10日より前
    assert measure.latest_candidates()["candidates"] == []
    (tmp / "weekly_2026-12-30.md").write_text("1. **[改善] 記事A** — 期間：表示 98765回\n", encoding="utf-8")  # 旧形式（数字入り）
    assert "98765" not in measure.latest_text()


def test_plan_and_research_do_not_read_retired_files():
    for m in (plan, research, rewrite):
        src = Path(m.__file__).read_text(encoding="utf-8")
        assert "latest_insights" not in src and 'REPORTS_DIR / "metrics_snapshot' not in src
    assert "latest_text()" in Path(plan.__file__).read_text(encoding="utf-8")
    assert "latest_text()" in Path(research.__file__).read_text(encoding="utf-8")


def snap(end):
    q = {"query": "語", "impressions": 3, "clicks": 1, "position": 2.0, "property": "p"}
    return json.dumps({"period": {"end": end}, "search_console": {"pages": {"abc": {"queries": [q]}}}})


@pytest.mark.parametrize("text,n", [
    (None, 0), (snap("2026-12-27"), 1), (snap("2026-12-03"), 1), (snap("2026-12-02"), 0), (snap("2027-01-01"), 0),
    ("{}", 0), ("[]", 0), ("壊れた", 0), ('{"period":{"end":"2026-12-27"},"search_console":{"status":"未取得"}}', 0)])
def test_rewrite_uses_only_fresh_private_queries(monkeypatch, tmp_path, text, n):
    monkeypatch.setattr(rewrite, "PRIVATE_DIR", tmp_path)
    monkeypatch.setattr(rewrite, "today", lambda: "2026-12-31")
    if text is not None:
        (tmp_path / "metrics_snapshot.json").write_text(text, encoding="utf-8")
    got = rewrite._queries("abc")
    assert len(got) == n and rewrite._queries("other") == []
    assert all(set(q) == {"query", "impressions", "clicks", "position"} for q in got)
