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


VIDEO_POST = json.loads((ROOT / "data/sns_video_posts.json").read_text(encoding="utf-8"))["posts"][-1]


def _run_live(tmp_path, monkeypatch, day, videos, x_posts):
    """X に接続せずに live の処理を1回動かし、(送ろうとした文と動画, 状態, 動画の一覧) を返す。"""
    d = tmp_path / "sns"
    d.mkdir()
    (d / "a.json").write_text(json.dumps({"slug": "auhikari-price-up-telework-switch", "x_posts": x_posts}, ensure_ascii=False), encoding="utf-8")
    video = tmp_path / "m.json"
    video.write_text(json.dumps({"posts": videos}, ensure_ascii=False), encoding="utf-8")
    sent = []
    cfg = {**CFG, "sns": {**CFG["sns"], "live": True, "value_every": 99, "quiet_hours_jst": [0, 0]}}
    for name, value in {"SNS_DIR": d, "STATE": tmp_path / "s.json", "VALUE": tmp_path / "v.json", "VIDEO": video,
                        "REPORTS_DIR": tmp_path, "load_config": lambda: cfg, "is_dry_run": lambda: False,
                        "_jst_today": lambda: day, "_post_x": lambda t, *a: sent.append((t, *a)) or "1"}.items():
        monkeypatch.setattr(sns, name, value)
    for k in ("X_API_KEY", "X_API_SECRET", "X_ACCESS_TOKEN", "X_ACCESS_SECRET"):
        monkeypatch.setenv(k, "dummy")
    sns.run()
    return sent, json.loads((tmp_path / "s.json").read_text(encoding="utf-8")), json.loads(video.read_text(encoding="utf-8"))["posts"]


@pytest.mark.parametrize("day,is_video", [("2027-01-03", False), ("2027-01-04", True), ("2027-01-15", True), ("2027-01-16", False)])
def test_video_boundary(tmp_path, monkeypatch, day, is_video):
    """「仕事始め」の動画は 1/4〜1/15 だけ。期間外は動画を出さず、ふだんの告知を1件だけ出す（件数は増えない）。"""
    sent, state, videos = _run_live(tmp_path, monkeypatch, day, [dict(VIDEO_POST)], ["ふだんの告知"])
    assert len(sent) == 1 and state["posted_today"] == 1
    assert (len(sent[0]) == 2) is is_video            # 動画のファイルを渡したか
    assert ("仕事始め" in sent[0][0]) is is_video
    assert ("posted" in videos[0]) is is_video         # 出していない動画を投稿済みにしない
    assert sent[0][0].startswith("【PR】")


def test_expired_video_does_not_block_next(tmp_path, monkeypatch):
    nxt = {**VIDEO_POST, "date": "2027-01-10", "text": "ルーターの置き場所の話"}
    sent, _, videos = _run_live(tmp_path, monkeypatch, "2027-01-16", [dict(VIDEO_POST), nxt], ["ふだんの告知"])
    assert "ルーターの置き場所の話" in sent[0][0] and "posted" not in videos[0] and videos[1]["posted"] == "2027-01-16"


@pytest.mark.parametrize("slug", ["auhikari-price-up-telework-switch", "freelance-fixed-ip-vpn-keihi"])
def test_edited_posts_lead_with_pr(slug):
    for t in _posts(slug):
        out = sns.ready_text(sns.pr_first(t) + f"\nhttps://zaitaku-toolbox.com/articles/{slug}.html?utm_source=x", CFG)
        assert out and out.startswith("【PR】") and out.count("PR") == 1 and "#広告" not in out


@pytest.mark.parametrize("skipped,value_first", [([], True), ([["a", 0, "2027-01-16"]], False), ([["a", 0, "2027-01-16"], ["a", 1, "2027-01-16"]], True)])
def test_skipped_not_counted_in_value_every(tmp_path, monkeypatch, skipped, value_first):
    """value_every（2回に1回は役立つ投稿）は実際に投稿した数で数える。飛ばした文の数で順番が変わらない。"""
    d = tmp_path / "sns"
    d.mkdir()
    slug = "auhikari-price-up-telework-switch"
    (d / "a.json").write_text(json.dumps({"slug": slug, "x_posts": ["x"] * 9 + ["ふだんの告知"] * 9}, ensure_ascii=False), encoding="utf-8")
    # posts=9 は、投稿した数＋飛ばした数
    (tmp_path / "s.json").write_text(json.dumps({"posts": {slug: 9}, "skipped": skipped, "value_posted": 0}), encoding="utf-8")
    (tmp_path / "v.json").write_text(json.dumps({"posts": [{"text": "役立つ話"}]}, ensure_ascii=False), encoding="utf-8")
    sent = []
    cfg = {**CFG, "sns": {**CFG["sns"], "live": True, "value_every": 2, "quiet_hours_jst": [0, 0]}}
    for name, value in {"SNS_DIR": d, "STATE": tmp_path / "s.json", "VALUE": tmp_path / "v.json", "VIDEO": tmp_path / "m.json",
                        "REPORTS_DIR": tmp_path, "load_config": lambda: cfg, "is_dry_run": lambda: False,
                        "_jst_today": lambda: "2027-01-20", "_post_x": lambda t, *a: sent.append(t) or "1"}.items():
        monkeypatch.setattr(sns, name, value)
    for k in ("X_API_KEY", "X_API_SECRET", "X_ACCESS_TOKEN", "X_ACCESS_SECRET"):
        monkeypatch.setenv(k, "dummy")
    sns.run()
    assert len(sent) == 1 and ("役立つ話" in sent[0]) is value_first
