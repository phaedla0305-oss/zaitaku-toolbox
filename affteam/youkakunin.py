"""4サイトの記事に残る <!-- 要確認: … --> を、期限の早い順に一覧にする（2026-12-14〜）

使い方: python -m affteam.youkakunin [--due]   （--due は期限が来たものだけ）
要確認の末尾には【期限 YYYY-MM-DD／確かめ方：…】を付ける。期限が来たら確かめ方のとおり確認し、
本文を直して要確認を消すか、出典が出ていなければ期限を延ばす。サイトごとに違うなど解消できないものは
「編集メモ（据え置き）」に書き換え、一覧から外す。夜の改善タスクがこの一覧を見て期限切れを片付ける。
"""
from __future__ import annotations

import datetime as dt
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAT = re.compile(r"<!--\s*要確認[:：]?(.*?)-->", re.S)
DUE = re.compile(r"【期限 (\d{4}-\d{2}-\d{2})／確かめ方：(.*?)】", re.S)


def collect() -> list[dict]:
    files = sorted((ROOT / "content" / "articles").glob("*.md")) + sorted(ROOT.glob("properties/*/content/articles/*.md"))
    rows = []
    for f in files:
        rel = f.relative_to(ROOT).as_posix()
        site = rel.split("/")[1] if rel.startswith("properties/") else "zaitaku"
        text = f.read_text(encoding="utf-8")
        for m in PAT.finditer(text):
            body = re.sub(r"\s+", " ", m.group(1)).strip()
            d = DUE.search(body)
            what = re.sub(r"（2026-1\d-\d\d (公式で確認できず|一部のみ確認|Chromeで).*$", "", DUE.sub("", body)).strip()
            rows.append({"site": site, "slug": f.stem, "line": text[:m.start()].count("\n") + 1,
                         "due": d.group(1) if d else "期限なし", "how": d.group(2).strip() if d else "", "what": what[:90]})
    return sorted(rows, key=lambda r: (r["due"], r["site"], r["slug"]))


def main() -> int:
    today = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=9)).date().isoformat()
    rows = collect()
    if "--due" in sys.argv:
        rows = [r for r in rows if r["due"] == "期限なし" or r["due"] <= today]
    print(f"# 要確認の一覧（{today}時点・{len(rows)}件）\n")
    print("| 期限 | サイト | 記事:行 | 内容 | 確かめ方 |\n|---|---|---|---|---|")
    for r in rows:
        mark = "**期限切れ** " if r["due"] != "期限なし" and r["due"] <= today else ""
        print(f"| {mark}{r['due']} | {r['site']} | {r['slug']}:{r['line']} | {r['what']} | {r['how']} |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
