"""公開済み記事の改稿（Claude API）。検索語句・提携案件・最新の公式情報をもとに記事を書き直し、改稿メモを残す。

使い方: python -m affteam rewrite --slug <slug> [--note "改稿方針"]
このあと python -m affteam review --slug <slug> で法令・規約チェックと公開判定を通す（11-rewrite.yml が自動で行う）。
"""
from __future__ import annotations

import datetime as dt
import json
import re

from .config import ARTICLES_DIR, PRIVATE_DIR, REPORTS_DIR, load_config, parse_front_matter, render, today, write_text
from .llm import claude

MEMO_MARK = "===改稿メモ==="
DEFAULT_NOTE = "検索語句と読者の状況に合わせて冒頭・見出し・導線を見直す。古くなった事実を公式情報で更新する"
KEEP_KEYS = ("slug", "date", "program_id", "keyword", "review_by")


QUERY_MAX_AGE_DAYS = 28


def _queries(slug: str) -> list:
    """手元の非公開の計測（.private/、`python -m affteam metrics` が書く）の検索語。
    公開の reports/metrics_snapshot.json は更新を止めたので読まない。ファイルがない・期間が古いときは空（2026-12-28）。"""
    p = PRIVATE_DIR / "metrics_snapshot.json"
    try:
        snap = json.loads(p.read_text(encoding="utf-8"))
        age = (dt.date.fromisoformat(today()) - dt.date.fromisoformat(snap["period"]["end"])).days
        if not 0 <= age <= QUERY_MAX_AGE_DAYS:
            return []
        pages = snap.get("search_console", {}).get("pages") or {}
        return [{k: q.get(k) for k in ("query", "impressions", "clicks", "position")}
                for q in (pages.get(slug) or {}).get("queries", [])]
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return []


def _published() -> list[dict]:
    out = []
    for p in sorted(ARTICLES_DIR.glob("*.md")):
        meta, _ = parse_front_matter(p.read_text(encoding="utf-8"))
        out.append({"link": f"{p.stem}.html", "title": meta.get("title", p.stem)})
    return out


def _set_updated(md: str, day: str) -> str:
    """front matter の updated を今日にする（無ければ date の次の行に足す）。"""
    head, sep, rest = md.partition("\n---")
    if re.search(r"^updated:.*$", head, flags=re.M):
        head = re.sub(r"^updated:.*$", f"updated: {day}", head, flags=re.M)
    else:
        head = re.sub(r"^(date:.*)$", rf"\1\nupdated: {day}", head, count=1, flags=re.M)
    return head + sep + rest


def _problems(old_meta: dict, new_md: str, old_len: int) -> list[str]:
    if not new_md.startswith("---"):
        return ["front matter で始まっていない"]
    meta, body = parse_front_matter(new_md)
    out = [f"front matter の {k} が変わった" for k in KEEP_KEYS if str(old_meta.get(k, "")) != str(meta.get(k, ""))]
    if "[[aff:" not in body:
        out.append("広告リンクが無い")
    if re.search(r"https?://px\.a8\.net", body):
        out.append("生の広告URLがある")
    if len(new_md) < old_len * 0.6:
        out.append(f"文字数が大きく減った（{old_len}→{len(new_md)}）")
    return out


def run(slug: str, note: str = "") -> bool:
    cfg = load_config()
    path = ARTICLES_DIR / f"{slug}.md"
    md = path.read_text(encoding="utf-8")
    meta, _ = parse_front_matter(md)
    if cfg.get("automation", {}).get("no_experience_claims"):
        experience_rule = "体験談・使用感・「使ってみた」系の記述は一切書かない。公式情報・仕様・一般的な選び方の解説だけで構成する"
    else:
        experience_rule = "体験に基づく記述は「個人の感想です」と添える。実際の体験がない内容を体験として書かない"
    out = claude(
        render("system_claude"),
        render("rewrite", note=note or DEFAULT_NOTE, article=md, programs=cfg.get("programs", []),
               queries=_queries(slug), articles=_published(), experience_rule=experience_rule,
               ng_rules=cfg["compliance"]["ng_patterns"], date=today()),
        effort="high",
        web_search=int(cfg.get("research", {}).get("rewrite_searches", cfg.get("research", {}).get("article_searches", 6))),
        stub=md.rstrip() + f"\n{MEMO_MARK}\n- （ドライラン）変更なし\n",
    ).strip()
    if out.startswith("```"):
        out = out.strip("`").split("\n", 1)[1]
    article, _, memo = out.partition(MEMO_MARK)
    article = article.strip()
    problems = _problems(meta, article, len(md))
    if problems:
        print(f"[改稿] {slug}: 反映しません（{' / '.join(problems)}）")
        return False
    write_text(path, _set_updated(article, today()) + "\n")
    write_text(REPORTS_DIR / "rewrite" / f"{slug}.md",
               f"# 改稿メモ: {slug}（{today()}）\n\n方針: {note or DEFAULT_NOTE}\n\n{memo.strip() or '- （メモなし）'}\n")
    print(f"[改稿] {slug}: 反映しました（メモ: reports/rewrite/{slug}.md）")
    return True
