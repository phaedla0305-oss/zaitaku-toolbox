"""期日が過ぎた告知文を飛ばす（config の sns.expire_rules・season_boost.stale_words）。X には接続しない。"""
import json
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from affteam import sns  # noqa: E402
from affteam.config import load_config  # noqa: E402

CFG = load_config()


def _posts(slug):
    return json.loads((ROOT / f"content/sns/{slug}.json").read_text(encoding="utf-8"))["x_posts"]


@pytest.mark.parametrize("slug,text,last,first", [
    ("yasumiake-kaisha-vpn-tsunagaranai", "仕事始めの朝、つながらない", "2027-01-15", "2027-01-16"),
    ("nenmatsu-nenshi-telework-junbi-matome", "年末年始の準備", "2027-01-03", "2027-01-04"),
    ("auhikari-price-up-telework-switch", "改定を理由に1/31までに解約を申し出て", "2027-01-31", "2027-02-01"),
])
def test_boundary(slug, text, last, first):
    assert not sns._expired(slug, text, CFG, last)
    assert sns._expired(slug, text, CFG, first)


def test_slug_limits_rule_and_missing_rules():
    assert not sns._expired("other", "4月の引っ越し", CFG, "2027-05-01")
    assert not sns._expired("other", "仕事始め", {"sns": {}}, "2027-05-01")


def test_rules_match_real_posts():
    """規則の言葉が、いまの文面のどれかに当たる（書き間違いの規則を残さない）。"""
    for r in CFG["sns"]["expire_rules"]:
        slugs = [r["slug"]] if r.get("slug") else [p.stem for p in (ROOT / "content/sns").glob("*.json")]
        for w in r["words"]:
            assert any(w in t for s in slugs for t in _posts(s)), w


def test_run_skips_expired_and_sends_next(tmp_path, monkeypatch):
    """live のとき、期限切れの案を飛ばして次の案を送り、飛ばした記録を残す。"""
    d = tmp_path / "sns"
    d.mkdir()
    slug = "yasumiake-kaisha-vpn-tsunagaranai"
    (d / "a.json").write_text(json.dumps({"slug": slug, "x_posts": ["仕事始めの朝の話", "休み明けの話"]}, ensure_ascii=False), encoding="utf-8")
    sent = []
    cfg = {**CFG, "sns": {**CFG["sns"], "live": True, "value_every": 99, "quiet_hours_jst": [0, 0]}}
    for name, value in {"SNS_DIR": d, "STATE": tmp_path / "s.json", "VALUE": tmp_path / "v.json", "VIDEO": tmp_path / "m.json",
                        "REPORTS_DIR": tmp_path, "load_config": lambda: cfg, "is_dry_run": lambda: False,
                        "_jst_today": lambda: "2027-01-20", "_post_x": lambda t, *a: sent.append(t) or "1"}.items():
        monkeypatch.setattr(sns, name, value)
    for k in ("X_API_KEY", "X_API_SECRET", "X_ACCESS_TOKEN", "X_ACCESS_SECRET"):
        monkeypatch.setenv(k, "dummy")
    assert sns.run() == 1
    assert len(sent) == 1 and "休み明けの話" in sent[0]
    st = json.loads((tmp_path / "s.json").read_text(encoding="utf-8"))
    assert st["skipped"] == [[slug, 0, "2027-01-20"]] and st["posts"][slug] == 2
