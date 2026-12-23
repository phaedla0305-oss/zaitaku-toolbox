"""特典の表示（config の programs[].campaign）が期限の日に消えることと、日本時間で判定することを確かめる。"""
import datetime
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from affteam import build  # noqa: E402

PROGS = {"x": {"campaign": {"headline": "特典の見出し", "conditions": "条件", "checked": "2026-12-14", "expires": "2026-12-28"}}}
BODY = "本文\n\n[[aff:x|リンク]]\n"


def test_box_disappears_on_expiry_day():
    assert "特典の見出し" in build._campaign_boxes(BODY, PROGS, "2026-12-27")
    assert build._campaign_boxes(BODY, PROGS, "2026-12-28") == BODY


def test_today_is_japan_time(monkeypatch):
    real = datetime.datetime

    class Fixed(real):
        @classmethod
        def now(cls, tz=None):  # UTC では 12/27、日本時間では 12/28 の 0:17
            return real(2026, 12, 27, 15, 17, tzinfo=datetime.timezone.utc).astimezone(tz)

    monkeypatch.setattr(datetime, "datetime", Fixed)
    assert build._today_jst() == "2026-12-28"


def test_build_uses_japan_time_for_campaign():
    src = pathlib.Path(build.__file__).read_text(encoding="utf-8")
    assert "_campaign_boxes(body, progs, _today_jst())" in src
