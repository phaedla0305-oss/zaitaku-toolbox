"""GMOとくとくBB光（派遣工事あり）の試算が、公式の分割表（初回と2回目以降で額が違う）と一致するか。"""
import json
import pathlib
import re
import shutil
import subprocess
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from affteam import tools  # noqa: E402

# 建物: (月額, 工事費, 初回, 2〜36回目)
OFFICIAL = {"戸建て": (5390, 26400, 990, 726), "マンション": (4290, 25300, 1045, 693)}
CASES = [(b, m) for b in OFFICIAL for m in (1, 12, 36, 37)]


def _row(building):
    return next(r for r in tools.load("hikari")["plans"] if r["service"].startswith("GMOとくとくBB光 1ギガ") and r["building"] == building)


def _expected(building, months):
    monthly, fee, first, rest = OFFICIAL[building]
    discount = first + rest * (min(months, 36) - 1)
    return monthly * months + 3300 + fee - discount


@pytest.mark.parametrize("building,months", CASES)
def test_total_matches_official_table(building, months):
    _, fee, first, rest = OFFICIAL[building]
    assert first + rest * 35 == fee
    assert tools.total(_row(building), months) == _expected(building, months)


@pytest.mark.skipif(not shutil.which("node"), reason="node がない")
@pytest.mark.parametrize("building,months", CASES)
def test_browser_calc_matches(building, months):
    """期間を選んだときにブラウザで動く計算も、同じ額になる。"""
    fn = re.search(r"function tot\(.*?return t\}", tools.JS).group(0)
    out = subprocess.run(["node", "-e", f"{fn};console.log(tot({json.dumps(_row(building), ensure_ascii=False)},{months},''))"],
                         capture_output=True, text=True, encoding="utf-8", check=True)
    assert int(out.stdout) == _expected(building, months)


def test_says_dispatch_only():
    for b in OFFICIAL:
        r = _row(b)
        assert "派遣工事あり" in r["service"] and "試算" in r["note"] and "35回" not in r["note"]
