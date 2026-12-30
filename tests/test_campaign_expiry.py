"""特典の表示（config の programs[].campaign）が期限の日に消えることと、日本時間で判定することを確かめる。"""
import datetime
import json
import pathlib
import re
import shutil
import subprocess
import sys

import pytest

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


def test_pin_until_boundary():
    """季節の入口は pin_until の日まで表紙のすぐ下、翌日からは「困っていること」の並びに戻る。"""
    from affteam.skins import zaitaku
    a = {"slug": "x", "title": "題", "updated": "2026-12-01", "date": "2026-12-01"}
    s = {"entry_points": [{"title": "季節", "slugs": ["x"], "pin_until": "2027-01-04"}]}
    c = lambda day: zaitaku.home({"by_slug": {"x": a}, "s": s, "today": day, "recent": [a], "groups": []})
    assert '<section class="season">' in c("2027-01-04") and '<h3 class="sy-q">季節' not in c("2027-01-04")
    assert '<section class="season">' not in c("2027-01-05") and '<h3 class="sy-q">季節' in c("2027-01-05")


HARNESS = """
const code=process.argv[1], cases=JSON.parse(process.argv[2]); const out=[];
for(const c of cases){
  let now=Date.parse(c[0]); const h={}, dh={}; let left=['2026-12-28','2027-01-06'];
  const D=class extends Date{static now(){return now} constructor(...a){a.length?super(...a):super(now)}};
  const document={querySelectorAll:()=>left.map(x=>({dataset:{expires:x},remove(){left=left.filter(y=>y!==x)}})),
    addEventListener:(k,f)=>dh[k]=f};
  let timer; new Function('Date','document','addEventListener','setInterval',code)(D,document,(k,f)=>h[k]=f,(f)=>timer=f);
  const first=left.slice(); now=Date.parse(c[1]);
  ({pageshow:h.pageshow,visible:dh.visibilitychange,timer}[c[2]])(); out.push([first,left.slice()]);
}
console.log(JSON.stringify(out));
"""


@pytest.mark.skipif(not shutil.which("node"), reason="node がない")
@pytest.mark.parametrize("tz", ["Asia/Tokyo", "UTC", "America/Los_Angeles"])
def test_browser_guard(tz):
    """古いHTML・戻る操作・開いたままのタブでも、日本時間の期限から枠が消える。期限前と、期限が先の枠は残る。"""
    import os
    js = re.fullmatch(r"<script>(.*)</script>", build._CAMPAIGN_JS, re.S).group(1)
    both, later = ["2026-12-28", "2027-01-06"], ["2027-01-06"]
    before, after = "2026-12-27T23:59:59+09:00", "2026-12-28T00:00:00+09:00"
    cases = [[before, before, "pageshow"], [before, after, "pageshow"], [before, after, "visible"], [before, after, "timer"],
             [after, after, "pageshow"], ["2027-01-06T00:00:00+09:00"] * 2 + ["pageshow"]]
    r = subprocess.run(["node", "-e", HARNESS, js, json.dumps(cases)], capture_output=True, text=True, env={**os.environ, "TZ": tz}, check=True)
    assert json.loads(r.stdout) == [[both, both], [both, later], [both, later], [both, later], [later, later], [[], []]]
