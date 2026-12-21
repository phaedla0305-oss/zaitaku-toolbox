"""自動返信（sns_reply.run）が、投稿しない時間帯（0〜7時）に X の API を呼ばず、その日の1回（last_check）も使わないかの検査。
python tests/test_sns_reply_quiet.py でも pytest でも動く。tweepy を偽物に差し替え、ネットワークの接続も止めるので X には接続しない。"""
import datetime as dt
import json
import os
import socket
import sys
import tempfile
import types
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from affteam import sns_reply  # noqa: E402

CFG = {"site": {"url": "https://zaitaku-toolbox.com"}, "sns": {"quiet_hours_jst": [0, 7]}}
ENV = {"SNS_LIVE": "1", "X_API_KEY": "k", "X_API_SECRET": "s", "X_ACCESS_TOKEN": "123-t", "X_ACCESS_SECRET": "a"}


class _Client:
    calls: list = []

    def __init__(self, **kw):
        _Client.calls.append("init")

    def get_users_tweets(self, *a, **kw):
        _Client.calls.append("get_users_tweets")
        return types.SimpleNamespace(data=[])

    def create_tweet(self, **kw):  # 返信の候補がないので呼ばれない
        _Client.calls.append("create_tweet")
        raise AssertionError("create_tweet は呼ばれない想定")


def _run_at(hh: int, mm: int, log: Path, day: str = "2026-12-22") -> list:
    _Client.calls = []
    y, m, d = (int(x) for x in day.split("-"))
    now = dt.datetime(y, m, d, hh, mm, tzinfo=dt.timezone.utc)  # _jst_now は日本時間の「時刻」として使う
    value = log.parent / "value.json"
    value.write_text(json.dumps({"posts": []}), encoding="utf-8")
    fake = types.SimpleNamespace(Client=_Client)
    env = {k: v for k, v in os.environ.items() if k != "AFF_DRY_RUN"} | ENV
    with mock.patch.dict(sys.modules, {"tweepy": fake}), mock.patch.dict(os.environ, env, clear=True), \
            mock.patch.object(sns_reply, "load_config", return_value=CFG), \
            mock.patch.object(sns_reply, "_jst_now", return_value=now), \
            mock.patch.object(sns_reply, "LOG", log), mock.patch.object(sns_reply, "VALUE", value), \
            mock.patch.object(socket, "create_connection", side_effect=OSError("ネットワーク禁止")):
        assert sns_reply.run() == 0
    return list(_Client.calls)


def test_quiet_hours_do_not_call_api_or_use_last_check():
    with tempfile.TemporaryDirectory() as d:
        log = Path(d) / "x_self_replies.json"
        for hh, mm in [(0, 0), (2, 17), (5, 17), (6, 59)]:
            assert _run_at(hh, mm, log) == [], (hh, mm)
            assert not log.exists(), "投稿しない時間帯に記録（last_check）を書いた"


def test_boundary_7am_checks_once_per_day():
    with tempfile.TemporaryDirectory() as d:
        log = Path(d) / "x_self_replies.json"
        assert _run_at(6, 59, log) == []
        assert _run_at(7, 0, log) == ["init", "get_users_tweets"]
        assert json.loads(log.read_text(encoding="utf-8"))["last_check"] == "2026-12-22"
        # 同じ日の2回目以降は API を呼ばない（1日1回）
        assert _run_at(12, 17, log) == []
        assert _run_at(23, 59, log) == []
        # 翌日の深夜は時間帯で止まり、記録も前日のまま
        assert _run_at(0, 30, log, "2026-12-23") == []
        assert json.loads(log.read_text(encoding="utf-8"))["last_check"] == "2026-12-22"
        # 翌日7時以降で1回だけ確認する
        assert _run_at(9, 5, log, "2026-12-23") == ["init", "get_users_tweets"]
        assert json.loads(log.read_text(encoding="utf-8"))["last_check"] == "2026-12-23"


def test_existing_log_is_kept_in_quiet_hours():
    with tempfile.TemporaryDirectory() as d:
        log = Path(d) / "x_self_replies.json"
        before = {"replies": [{"parent_id": "1"}], "last_check": "2026-12-21"}
        log.write_text(json.dumps(before), encoding="utf-8")
        assert _run_at(5, 17, log) == []
        assert json.loads(log.read_text(encoding="utf-8")) == before


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
