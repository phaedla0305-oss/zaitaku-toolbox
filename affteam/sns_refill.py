"""X 投稿文の補充（Claude API）。リーチ（リンクなしの役立つ投稿）とクリック（記事の告知文）のための在庫を足す。

- 記事の告知文: 投稿済みの文面は残し、未投稿分を記事の今の本文に合わせて作り直す（content/sns/<slug>.json）
- 役立つ投稿: 公開済み記事の事実だけで、リンク・商品名なしの投稿を足す（data/sns_value_posts.json）
どちらも機械チェック（タグ・長さ・NG表現・sns_sync の言い回し/数の照合）を通った案だけを使う。
"""
from __future__ import annotations

import json
import re

from . import sns_sync
from .config import ARTICLES_DIR, SNS_DIR, load_config, parse_front_matter, render, today, write_json
from .llm import claude, extract_json
from .produce import _xlen
from .rewrite import _queries
from .sns import STATE, VALUE

BRANDS = re.compile(r"マイIP|セカイVPN|GMO|とくとく|ソフトバンク|ホームWi-Fi|インターリンク|ZTE|WiMAX")


def _ng(cfg: dict, text: str) -> str | None:
    for r in cfg["compliance"]["ng_patterns"]:
        if re.search(r["pattern"], text):
            return r["reason"]
    for pat, reason in sns_sync.RULES:
        if pat.search(text):
            return reason
    return None


def _count_ok(text: str, article_text: str) -> bool:
    art = sns_sync._to_half(article_text)
    for m in sns_sync.COUNT.finditer(text):
        n, unit = sns_sync._to_half(m.group(1)), m.group(2)
        circled = "①②③④⑤⑥⑦⑧⑨⑩"[int(n) - 1] if 1 <= int(n) <= 10 else None
        if not re.search(rf"{n}\s*{unit}", art) and not (circled and circled in art):
            return False
    return True


def article(slug: str, count: int = 5) -> int:
    """未投稿の告知文を count 案にそろえる（投稿済みは残す）。足した数を返す。"""
    cfg = load_config()
    tags = cfg["compliance"]["sns_tags"]
    md = (ARTICLES_DIR / f"{slug}.md").read_text(encoding="utf-8")
    meta, body = parse_front_matter(md)
    path = SNS_DIR / f"{slug}.json"
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"x_posts": [], "ad_headlines": [], "slug": slug}
    done = json.loads(STATE.read_text(encoding="utf-8")).get("posts", {}).get(slug, 0) if STATE.exists() else 0
    posted = data.get("x_posts", [])[:done]
    raw = claude(
        render("system_claude"),
        render("sns_refill", count=str(count + 3), article=md, queries=_queries(slug), posted=posted,
               tags=tags, ng_rules=cfg["compliance"]["ng_patterns"]),
        effort="medium",
        stub=json.dumps({"x_posts": [f"（ドライラン{i}）記事の要点をまとめました #PR" for i in (1, 2)]}, ensure_ascii=False),
    )
    full = str(meta.get("title", "")) + "\n" + body
    good, seen = [], set(posted)
    for p in extract_json(raw).get("x_posts", []):
        p = p.strip() if isinstance(p, str) else ""
        why = (None if p else "空") or ("タグなし" if not any(t in p for t in tags) else None) \
            or ("長すぎる" if _xlen(p) + 24 + 6 > 280 else None) or ("URLあり" if "http" in p else None) \
            or _ng(cfg, p) or (None if _count_ok(p, full) else "記事に無い数") or ("重複" if p in seen else None)
        if why:
            print(f"[補充] {slug}: 除外（{why}）: {p[:40]}")
            continue
        seen.add(p)
        good.append(p)
    good = good[:count]
    if len(good) < 2:
        raise RuntimeError(f"{slug}: 条件を満たす案が {len(good)} 件しかありません（反映しない）")
    data.update({"x_posts": posted + good, "slug": slug, "refilled": today()})
    data.setdefault("created", today())
    write_json(path, data)
    print(f"[補充] {slug}: 投稿済み {len(posted)} 件を残し、新しい案 {len(good)} 件 → content/sns/{slug}.json")
    return len(good)


def value(count: int = 10, only: list[str] | None = None) -> int:
    """リンクなしの役立つ投稿を count 件まで足す。足した数を返す。
    only を渡すと、その記事（slug）だけを材料にする（在庫の少ない記事を狙って補充する。2026-12-10）。"""
    cfg = load_config()
    arts = []
    for p in sorted(ARTICLES_DIR.glob("*.md")):
        if only and p.stem not in only:
            continue
        meta, body = parse_front_matter(p.read_text(encoding="utf-8"))
        arts.append({"slug": p.stem, "title": meta.get("title", ""), "body": body[:8000]})
    vdata = json.loads(VALUE.read_text(encoding="utf-8"))
    existing = [x.get("text", "") for x in vdata.get("posts", [])]
    raw = claude(
        render("system_claude"),
        render("sns_value", count=str(count + 4), articles=arts, existing=existing,
               ng_rules=cfg["compliance"]["ng_patterns"]),
        effort="medium",
        stub=json.dumps({"posts": [{"text": "（ドライラン）社内ツールに入れないときは、まず会社のルールを確かめる。", "slug": arts[0]["slug"], "expires": ""}]}, ensure_ascii=False),
    )
    slugs = {a["slug"]: a for a in arts}
    added = []
    for item in extract_json(raw).get("posts", []):
        t = (item.get("text") or "").strip()
        s = item.get("slug", "")
        why = (None if t else "空") or ("URL・タグあり" if ("http" in t or "#" in t) else None) \
            or ("商品名あり" if BRANDS.search(t) else None) or ("長すぎる" if _xlen(t) > 240 else None) \
            or ("材料の記事が無い" if s not in slugs else None) or _ng(cfg, t) \
            or (None if s in slugs and _count_ok(t, slugs[s]["title"] + "\n" + slugs[s]["body"]) else "記事に無い数") \
            or ("重複" if t in existing else None)
        if why:
            print(f"[補充] 役立つ投稿 除外（{why}）: {t[:40]}")
            continue
        exp = str(item.get("expires") or "")
        entry = {"text": t, "source": f"Claude {today()} / {s}"}
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", exp):
            entry["expires"] = exp
        existing.append(t)
        added.append(entry)
    added = added[:count]
    vdata["posts"] = vdata.get("posts", []) + added
    write_json(VALUE, vdata)
    print(f"[補充] 役立つ投稿 {len(added)} 件を追加 → data/sns_value_posts.json")
    return len(added)


def ads(count: int = 30) -> int:
    """X広告で宣伝するリンクなし投稿の案を count 件作り、reports/ads/ に書く（投稿の在庫には入れない）。"""
    from .config import REPORTS_DIR, write_text
    cfg = load_config()
    arts = []
    for p in sorted(ARTICLES_DIR.glob("*.md")):
        meta, body = parse_front_matter(p.read_text(encoding="utf-8"))
        arts.append({"slug": p.stem, "title": meta.get("title", ""), "body": body[:8000]})
    existing = [x.get("text", "") for x in json.loads(VALUE.read_text(encoding="utf-8")).get("posts", [])]
    raw = claude(
        render("system_claude"),
        render("sns_ad", count=str(count + 9), articles=arts, existing=existing,
               ng_rules=cfg["compliance"]["ng_patterns"]),
        effort="medium",
        stub=json.dumps({"posts": [{"type": "共感", "text": "（ドライラン）帰省先で仕事をする前に、会社のルールを確かめる。",
                                    "slug": arts[0]["slug"], "expires": "", "why": "ドライラン"}]}, ensure_ascii=False),
    )
    slugs = {a["slug"]: a for a in arts}
    good, dropped, seen = [], [], set(existing)
    for item in extract_json(raw).get("posts", []):
        t = (item.get("text") or "").strip()
        s = item.get("slug", "")
        why = (None if t else "空") or ("URL・タグあり" if ("http" in t or "#" in t) else None) \
            or ("商品名あり" if BRANDS.search(t) else None) or ("長すぎる" if _xlen(t) > 240 else None) \
            or ("手順の詰め込み" if t.count("→") >= 2 else None) \
            or ("材料の記事が無い" if s not in slugs else None) or _ng(cfg, t) \
            or (None if s in slugs and _count_ok(t, slugs[s]["title"] + "\n" + slugs[s]["body"]) else "記事に無い数") \
            or ("重複" if t in seen else None)
        if why:
            dropped.append((why, t))
            continue
        seen.add(t)
        exp = str(item.get("expires") or "")
        good.append({"type": item.get("type", ""), "text": t, "slug": s, "why": item.get("why", ""),
                     "expires": exp if re.fullmatch(r"\d{4}-\d{2}-\d{2}", exp) else ""})
    good = good[:count]
    if len(good) < min(5, count):
        raise RuntimeError(f"広告文：条件を満たす案が {len(good)} 件しかありません（反映しない）")
    d = today()
    write_json(REPORTS_DIR / "ads" / f"x-ad-copy_{d}.json", {"created": d, "posts": good})
    lines = [f"# X広告で宣伝する投稿の案（{d}、Claude API）", "",
             "- リンク・ハッシュタグ・商品名なし。機械チェック（NG表現・言い回し・記事に無い数・商品名・長さ・詰め込み）を通った案のみ",
             "- 使い方：運営者が選んだ案を通常の投稿として出し、反応を見てから宣伝する（記事への誘導は案件ごとの条件を確かめてから入れる。マイIPは2026-12-21の広告主回答でSNS広告による記事への誘導が可・冒頭に「PR｜」（2026-12-21 に【PR】から統一）。ほかの案件は各案件の条件で判断）",
             "- 事実は記事の本文どおりかを機械で照合したが、言い回しの最終確認は運営者", ""]
    for typ in ("共感", "保存", "質問"):
        rows = [g for g in good if g["type"] == typ]
        if not rows:
            continue
        lines += [f"## {typ}（{len(rows)}案）", ""]
        for i, g in enumerate(rows, 1):
            exp = f"／期限 {g['expires']}" if g["expires"] else ""
            lines += [f"### {typ}{i}（{_xlen(g['text'])}字相当、材料 {g['slug']}{exp}）", "", g["text"], "", f"- ねらい：{g['why']}", ""]
    others = [g for g in good if g["type"] not in ("共感", "保存", "質問")]
    for i, g in enumerate(others, 1):
        lines += [f"### その他{i}（材料 {g['slug']}）", "", g["text"], ""]
    if dropped:
        lines += ["## 除外した案", ""] + [f"- {w}：{t[:50]}" for w, t in dropped]
    write_text(REPORTS_DIR / "ads" / f"x-ad-copy_{d}.md", "\n".join(lines) + "\n")
    print(f"[補充] X広告の案 {len(good)} 件 → reports/ads/x-ad-copy_{d}.md（除外 {len(dropped)} 件）")
    return len(good)
