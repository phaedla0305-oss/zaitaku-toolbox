"""毎日の定時公開（4. 公開）を足しても投稿の機会が増えないことと、役立つ投稿の期限が日本時間で切れることを確かめる。
X には接続しない：送信の入口（sns._post_x）を偽物に差し替え、ネットワークも止める。"""
import datetime
import json
import pathlib
import re
import socket
import sys

import pytest
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from affteam import sns  # noqa: E402

UTC = datetime.timezone.utc


@pytest.fixture(autouse=True)
def _no_network(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("テスト中にネットワークへ接続しようとした")
    monkeypatch.setattr(socket.socket, "connect", boom)
    monkeypatch.setattr(sns, "_post_x", boom)


def _job_if():
    y = yaml.safe_load((ROOT / ".github/workflows/5-sns.yml").read_text(encoding="utf-8"))
    return y["jobs"]["sns"]["if"]


def _runs(event, conclusion=None, origin=None):
    """ジョブの if を、== != && || と括弧だけの式として評価する。"""
    e = _job_if()
    for k, v in (("github.event.workflow_run.conclusion", conclusion), ("github.event.workflow_run.event", origin), ("github.event_name", event)):
        e = e.replace(k, repr(v))
    e = e.replace("&&", " and ").replace("||", " or ")
    assert re.fullmatch(r"[\w\s'()=!]+", e), e
    return eval(e, {"__builtins__": {}})  # noqa: S307 - リポジトリ内の固定の式だけ（上で使える文字を絞っている）


@pytest.mark.parametrize("args,want", [
    (("workflow_run", "success", "schedule"), False),   # 毎日の定時公開のあと：動かさない
    (("workflow_run", "success", "push"), True),        # マージのあと：従来どおり
    (("workflow_run", "success", "workflow_dispatch"), True),
    (("workflow_run", "failure", "push"), False),
    (("workflow_run", "cancelled", "push"), False),
    (("schedule",), True),
    (("workflow_dispatch",), True),
])
def test_sns_job_condition(args, want):
    assert _runs(*args) is want


def _at(monkeypatch, jst):
    real = datetime.datetime

    class Fixed(real):
        @classmethod
        def now(cls, tz=None):
            t = (real.fromisoformat(jst) - datetime.timedelta(hours=9)).replace(tzinfo=UTC)
            return t.astimezone(tz) if tz else t.replace(tzinfo=None)

    monkeypatch.setattr(datetime, "datetime", Fixed)


CFG = {"sns": {}, "compliance": {"ng_patterns": []}}


@pytest.mark.parametrize("jst,want", [
    ("2026-12-27 23:59", "期限つき"),
    ("2026-12-28 00:00", "期限なし"),
    ("2026-12-28 07:00", "期限なし"),   # UTC では 12/27。以前はここで期限切れの文面を選んでいた
    ("2026-12-28 09:00", "期限なし"),
])
def test_value_post_expires_in_japan_time(monkeypatch, tmp_path, jst, want):
    f = tmp_path / "v.json"
    f.write_text(json.dumps({"posts": [{"text": "期限つき", "expires": "2026-12-28"}, {"text": "期限なし"}]}), encoding="utf-8")
    monkeypatch.setattr(sns, "VALUE", f)
    monkeypatch.setattr(sns, "today", lambda: "2026-12-27", raising=False)  # UTC の日付に戻っても気づけるように
    _at(monkeypatch, jst)
    assert sns._value_post(CFG)[1] == want
