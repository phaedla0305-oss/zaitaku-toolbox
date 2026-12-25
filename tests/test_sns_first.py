"""時期が決まっている告知を、その期間だけ先に出す（content/sns/*.json の first_from・first_to・first_count）。X には接続しない。"""
import json
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from affteam import sns  # noqa: E402
from affteam.config import load_config  # noqa: E402

CFG = load_config()
REAL = {"yasumiake-kaisha-vpn-tsunagaranai": ("2027-01-02", "2027-01-08"), "auhikari-price-up-telework-switch": ("2027-01-09", "2027-01-31")}


def _send(tmp_path, monkeypatch, day, posted=None):
    """実際の文面を使い、day に最初に送られる1件を返す。"""
    (tmp_path / "s.json").write_text(json.dumps({"posts": posted or {}, "last_post_date": None, "posted_today": 0}), encoding="utf-8")
    sent = []
    cfg = {**CFG, "sns": {**CFG["sns"], "live": True, "value_every": 99, "quiet_hours_jst": [0, 0]}}
    for name, value in {"STATE": tmp_path / "s.json", "VALUE": tmp_path / "v.json", "VIDEO": tmp_path / "m.json", "REPORTS_DIR": tmp_path,
                        "load_config": lambda: cfg, "is_dry_run": lambda: False, "_jst_today": lambda: day,
                        "_post_x": lambda t, *a: sent.append(t) or "1"}.items():
        monkeypatch.setattr(sns, name, value)
    for k in ("X_API_KEY", "X_API_SECRET", "X_ACCESS_TOKEN", "X_ACCESS_SECRET"):
        monkeypatch.setenv(k, "dummy")
    assert sns.run() == 1
    return sent[0]


@pytest.mark.parametrize("day,slug", [(d, s) for s, w in REAL.items() for d in w])
def test_window_goes_first(tmp_path, monkeypatch, day, slug):
    assert slug in _send(tmp_path, monkeypatch, day)


@pytest.mark.parametrize("day", ["2027-01-01", "2027-02-01"])
def test_outside_window(tmp_path, monkeypatch, day):
    text = _send(tmp_path, monkeypatch, day)
    assert not any(s in text for s in REAL)


def test_back_to_normal_after_count(tmp_path, monkeypatch):
    slug = "yasumiake-kaisha-vpn-tsunagaranai"
    assert slug in _send(tmp_path, monkeypatch, "2027-01-05", {slug: 2})
    assert slug not in _send(tmp_path, monkeypatch, "2027-01-05", {slug: 3})


@pytest.mark.parametrize("slug", REAL)
def test_posts_in_window_are_not_expired(slug):
    d = json.loads((ROOT / f"content/sns/{slug}.json").read_text(encoding="utf-8"))
    for t in d["x_posts"][: d["first_count"]]:
        assert not sns._expired(slug, t, CFG, d["first_to"])
