"""行末に <!-- until YYYY-MM-DD --> と書いた行が、その日の生成から消えることを確かめる。"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from affteam import build  # noqa: E402

BODY = "残る\n\n| 窓口 | 受付 |<!-- until 2027-01-05 -->\n\n消える。<!-- 出典メモ --><!-- until 2027-01-05 -->\n最後"


def test_line_disappears_on_the_day():
    assert build._drop_expired(BODY, "2027-01-04") == BODY
    assert build._drop_expired(BODY, "2027-01-05") == "残る\n\n\n最後"


def test_markers_in_articles_are_well_formed():
    """書き間違えた印はただのコメントとして扱われ、古い案内が残る。原稿の印が全部読めることを確かめる。"""
    for p in [*ROOT.glob("content/articles/*.md"), *ROOT.glob("properties/*/content/articles/*.md")]:
        for line in p.read_text(encoding="utf-8").split("\n"):
            n = len(re.findall(r"<!--\s*until", line))
            assert n == len(build._UNTIL.findall(line)) and n <= 1, f"{p.name}: {line[:60]}"
            assert not n or build._UNTIL.search(line).end() == len(line.rstrip()), f"{p.name}: 印は行末に書く"
