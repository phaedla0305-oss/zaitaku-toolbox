"""AIレビューを送れなかった・途中で落ちた記事が、前回のチェック結果で自動公開と判定されないことを確かめる。API は呼ばない。"""
import json
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from affteam import compliance, llm  # noqa: E402

ARTICLE = "---\ntitle: 試験\ndescription: 試験\n---\n\n本文\n"


@pytest.fixture
def site(tmp_path, monkeypatch):
    arts, reports = tmp_path / "articles", tmp_path / "reports"
    arts.mkdir()
    (reports / "compliance").mkdir(parents=True)
    monkeypatch.setenv("AFF_DRY_RUN", "1")
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)
    monkeypatch.setattr(compliance, "ARTICLES_DIR", arts)
    monkeypatch.setattr(compliance, "REPORTS_DIR", reports)
    monkeypatch.setattr(compliance, "SNS_DIR", tmp_path / "sns")
    cfg = compliance.load_config()
    cfg = {**cfg, "automation": {**cfg["automation"], "auto_merge": True}}
    monkeypatch.setattr(compliance, "load_config", lambda: cfg)
    monkeypatch.setattr(compliance.sns_sync, "review", lambda slug: [])
    monkeypatch.setattr(compliance.sns_sync, "listing", lambda slug: [])

    def add(slug, extra=""):
        (arts / f"{slug}.md").write_text(ARTICLE + extra, encoding="utf-8")
        path = reports / "compliance" / f"{slug}.json"
        path.write_text("[]", encoding="utf-8")  # 前回は指摘なし（自動公開OKの状態）
        return path
    return add


def test_blocked_article_is_not_auto_published_and_rest_continue(site):
    blocked, clean = site("a-blocked", "窓口は 0120-00-0000 です。\n"), site("b-clean")
    clean.unlink()
    assert compliance.gate("a-blocked")  # 前回の結果だけなら通ってしまう
    compliance.run(["a-blocked", "b-clean"])
    issues = json.loads(blocked.read_text(encoding="utf-8"))
    hit = [i for i in issues if i["where"] == "AIレビュー未実施"]
    assert len(hit) == 1 and "電話番号" in hit[0]["reason"]
    assert "0120" not in json.dumps(hit, ensure_ascii=False)  # 検出した中身は残さない
    assert not compliance.gate("a-blocked")
    assert not compliance.fix("a-blocked")
    assert clean.exists()  # 止まった記事のあとも点検が続く


def test_crash_does_not_leave_previous_result(site, monkeypatch):
    path = site("a-crash")

    def boom(*a, **k):
        raise llm.ApiLimitError("上限")
    monkeypatch.setattr(compliance, "claude", boom)
    with pytest.raises(llm.ApiLimitError):
        compliance.run(["a-crash"])
    assert not path.exists()
    assert not compliance.gate("a-crash")


@pytest.mark.parametrize("broken", ["YAML", "記事なし", "設定"])
def test_failure_before_review_does_not_leave_previous_result(site, monkeypatch, broken):
    """記事や設定を読む段階で落ちても、前回の「指摘なし」で公開判定を通さない。"""
    path = site("a-broken")
    art = compliance.ARTICLES_DIR / "a-broken.md"
    if broken == "YAML":
        art.write_text("---\ntitle: [閉じていない\n---\n\n本文\n", encoding="utf-8")
    elif broken == "記事なし":
        art.unlink()
    good = compliance.load_config
    if broken == "設定":
        def bad():
            raise ValueError("設定を読めない")
        monkeypatch.setattr(compliance, "load_config", bad)
    with pytest.raises(Exception):
        compliance.run(["a-broken"], use_ai=False)
    monkeypatch.setattr(compliance, "load_config", good)
    assert not path.exists()
    assert not compliance.gate("a-broken")
