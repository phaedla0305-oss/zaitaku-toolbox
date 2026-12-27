"""週次ファネル: 表示回数 → 検索クリック → 記事閲覧 → 広告クリック → 確定報酬。

方針
- 全ソースを同じ期間で集計する（metrics.snapshot の period）
- 取れなかった値は None（表では「未取得」）。0 と区別する
- 比率の定義を分ける
    検索CTR        = 検索クリック ÷ 表示回数（Search Console）
    広告クリック率   = affiliate_click イベント数 ÷ 記事の表示回数（GA4・回数ベース）
    利用者クリック率 = 広告をクリックした利用者 ÷ 記事の利用者（GA4・人数ベース）
- 改善候補は、サンプルが基準を満たしたものだけ。最大3件。満たさなければ「保留」
"""
from __future__ import annotations

import datetime as dt
import json
import statistics

from .config import ARTICLES_DIR, DATA_DIR, PLANS_DIR, load_config, parse_front_matter, today

# 判断に必要な最低サンプル（これ未満は結論を保留）
MIN_IMPRESSIONS = 100
MIN_PAGEVIEWS = 50
MIN_AD_CLICKS = 20


def _titles() -> dict:
    out = {}
    for p in sorted(ARTICLES_DIR.glob("*.md")):
        meta, _ = parse_front_matter(p.read_text(encoding="utf-8"))
        out[p.stem] = {"title": meta.get("title", p.stem), "program_id": meta.get("program_id", "")}
    return out


def _keyword_ab() -> dict:
    """企画書（data/plans/*.json）の keyword_ab（語句選びA/Bテスト、docs/policy-keyword-ab_2026-12-14.md）を記事ごとに返す"""
    out = {}
    for p in sorted(PLANS_DIR.glob("*.json")):
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if d.get("keyword_ab") in ("A", "B") and d.get("slug"):
            out[d["slug"]] = d["keyword_ab"]
    return out


def _ab_section(f: dict) -> list[str]:
    """語句選びA/Bテストの表。週次の数字（この期間の7日分）を並べ、群ごとの中央値を出す。
    判定（公開28日後の表示回数）は docs/policy-keyword-ab_2026-12-14.md のとおり別に行う"""
    groups = _keyword_ab()
    if not groups:
        return []
    dates = {}
    for p in ARTICLES_DIR.glob("*.md"):
        meta, _ = parse_front_matter(p.read_text(encoding="utf-8"))
        dates[p.stem] = str(meta.get("date", ""))
    end = dt.date.fromisoformat(f["period"]["end"])
    lines = ["", "### 語句選びA/Bテスト（SEO-AB1）", "",
             "| 群 | 記事 | 公開 | 経過日数 | 検索表示 | 検索クリック | 記事表示 | 広告クリック |", "|---|---|---|---|---|---|---|---|"]
    by = {"A": [], "B": []}
    for r in f["rows"]:
        grp = groups.get(r["slug"])
        if not grp:
            continue
        try:
            days = (end - dt.date.fromisoformat(dates.get(r["slug"], "")[:10])).days
        except ValueError:
            days = None
        by[grp].append(r)
        lines.append(f"| {grp} | {r['title'][:24]} | {dates.get(r['slug'], '')[:10]} | {_fmt(days)} | {_fmt(r['impressions'])} | "
                     f"{_fmt(r['search_clicks'])} | {_fmt(r['pageviews'])} | {_fmt(r['ad_clicks'])} |")
    lines.append("")
    for grp in ("A", "B"):
        imps = [r["impressions"] for r in by[grp] if r["impressions"] is not None]
        med = statistics.median(imps) if imps else None
        lines.append(f"- {grp}群：{len(by[grp])}本、この期間の検索表示の中央値 {_fmt(med)}")
    lines.append("- 判定は各群6本以上、または 2027-02-28 の早い方。公開28日後の表示回数で比べる（docs/policy-keyword-ab_2026-12-14.md）")
    return lines


def _rate(a, b):
    return round(a / b, 4) if (a is not None and b) else None


def build(snap: dict) -> dict:
    g, s, a8 = snap["ga4"], snap["search_console"], snap["a8"]
    ga_ok, sc_ok = g.get("status") == "取得", s.get("status") == "取得"
    rows = []
    for slug, meta in _titles().items():
        p = (g.get("pages") or {}).get(slug, {}) if ga_ok else {}
        ev = [e for e in (g.get("ad_events") or []) if e.get("article") == slug] if ga_ok else []
        sc = (s.get("pages") or {}).get(slug, {}) if sc_ok else {}
        pv = p.get("pageviews", 0) if ga_ok else None
        users = p.get("users", 0) if ga_ok else None
        clicks = sum(e["affiliate_click"] for e in ev) if ga_ok else None
        click_users = sum(e["affiliate_click_users"] for e in ev) if ga_ok else None
        redirects = sum(e["affiliate_redirect"] for e in ev) if ga_ok else None
        # 広告の表示と、記事ごとに取り直した人数。古いスナップショットや取得の失敗では None（未取得）。0 にしない
        av = g.get("ad_views") if ga_ok else None
        au = g.get("ad_article_users") if ga_ok else None
        # page 単位の合計が全プロパティでそろわない週・page の行がない URL は、0 にせず未取得
        pg_ok = sc_ok and s.get("pages_status", "取得") == "取得" and sc.get("page_status", "取得") == "取得"
        # 末日までのデータを確認できない週は、行のない記事を 0 と言い切れないので未取得
        if pg_ok and not sc and (s.get("data_through") or "") < snap["period"]["end"]:
            pg_ok = False
        imp = sc.get("impressions", 0) if pg_ok else None
        sclicks = sc.get("clicks", 0) if pg_ok else None
        rows.append({
            "slug": slug, "title": meta["title"], "program_id": meta["program_id"],
            "impressions": imp, "search_clicks": sclicks, "search_ctr": _rate(sclicks, imp),
            "pageviews": pv, "users": users, "sources": p.get("sources", {}) if ga_ok else None,
            "ad_clicks": clicks, "ad_click_rate": _rate(clicks, pv),
            "ad_click_users": click_users, "user_click_rate": _rate(click_users, users),
            "redirects": redirects,
            "ad_views": sum(av.get(slug, {}).values()) if av is not None else None,
            "ad_view_people": au.get(slug, {}).get("affiliate_view", 0) if av is not None and au is not None else None,
            "ad_click_people": au.get(slug, {}).get("affiliate_click", 0) if au is not None else None,
            "index": (s.get("index") or {}).get(slug) if sc_ok else None,
            "top_queries": sorted(sc.get("queries", []), key=lambda q: -q["impressions"])[:3] if sc_ok else [],
            "all_queries": sc.get("queries", []) if sc_ok else [],
            # 検索語の一覧に出ない表示（匿名化など）。検索語が取れていなければ None
            "unlisted_impressions": sc.get("unlisted_impressions") if sc else None,
            "queries_status": (sc.get("queries_status") or s.get("queries_status")) if sc_ok else None,
        })
    ok = a8.get("status") == "取得"
    revenue = a8.get("revenue") if ok else None
    conversions = a8.get("conversions") if ok else None
    pending = (a8.get("pending_conversions"), a8.get("pending_revenue")) if ok else (None, None)
    return {"period": snap["period"], "sources": {k: snap[k]["status"] for k in ("ga4", "search_console", "a8")},
            # 検索語の内訳の取得状況（page 単位の合計とは別）。取れていなければ観測中の検索語は 0 ではなく未取得
            "queries_status": (s.get("queries_status") or "取得") if sc_ok else None,
            "pages_status": (s.get("pages_status") or "取得") if sc_ok else None,
            "rows": rows, "revenue": revenue, "conversions": conversions,
            "pending_conversions": pending[0], "pending_revenue": pending[1],
            # 記事以外のページの表示と、計測した場所（ホスト名）。計測の点検用（記事の評価には使わない）
            "other_pages": g.get("other_paths") if ga_ok else None,
            "hosts": g.get("hosts") if ga_ok else None, "prod_host": g.get("prod_host") if ga_ok else None,
            "sessions": g.get("sessions") if ga_ok else None,
            "other_host_events": g.get("other_host_events") if ga_ok else None,
            "click_check": _click_check(g if ga_ok else None, a8.get("clicks") if ok else None)}


def _click_check(g: dict | None, a8_clicks: dict | None) -> list[dict]:
    """広告クリックの照合：A8が数えたクリックと、GA4の記事内ボタン・中継ページの回数を案件ごとに並べる。
    A8はサイト外（過去のX投稿の旧リンク、巡回プログラムなど）のクリックも数え、GA4は広告ブロック等で欠けるため一致しない。差の推移を見る。"""
    ga: dict[str, dict] = {}
    for e in (g or {}).get("ad_events") or []:
        d = ga.setdefault(e.get("program_id") or "（不明）", {"click": 0, "redirect": 0})
        d["click"] += e["affiliate_click"]
        d["redirect"] += e["affiliate_redirect"]
    out = []
    for pid in sorted(set(ga) | set(a8_clicks or {})):
        gc = ga.get(pid, {}).get("click", 0) if g is not None else None
        gr = ga.get(pid, {}).get("redirect", 0) if g is not None else None
        a = (a8_clicks or {}).get(pid, 0) if a8_clicks is not None else None
        out.append({"program_id": pid, "a8": a, "ga_click": gc, "ga_redirect": gr,
                    "gap": a - gc - gr if None not in (a, gc, gr) else None})
    return out


def _ad_section(f: dict) -> list[str]:
    """広告の表示・クリック・転送を記事ごとに並べる。人数の合計は出さない（同じ人が複数の記事にいるため）"""
    keys = ("ad_views", "ad_view_people", "ad_clicks", "ad_click_people", "redirects")
    rows = [r for r in f["rows"] if any(r.get(k) for k in keys)]
    lines = ["", "### 広告の表示・クリック・転送（記事ごと）", ""]
    unknown = [n for k, n in (("ad_views", "表示"), ("ad_clicks", "クリック"), ("redirects", "転送"))
               if f["rows"] and all(r.get(k) is None for r in f["rows"])]
    if unknown:
        lines += [f"未取得：{'・'.join(unknown)}（0回という意味ではない）", ""]
    if rows:
        lines += ["| 記事 | 表示（回） | 見た人 | クリック（回） | 押した人 | 転送（回） |", "|---|---|---|---|---|---|"]
        lines += [f"| {r['title'][:24]} | " + " | ".join(_fmt(r.get(k)) for k in keys) + " |" for r in rows]
        lines.append("")
    if len(unknown) < 3:
        lines.append("- 表にない記事は、取得できた項目がすべて0回")
    lines += ["- 集計するのは本番のホストだけ。表示・クリック・転送とも同じ条件で、自動アクセスの除外はしていない",
              "- 表示は、案件と位置の区分ごとに、ページを開くたび最初の1回だけ数える。クリックは押すたびに数える。ボタン1つずつの数ではなく、割り算してクリック率にはしない",
              "- 人数は記事の中では重複しないが、複数の記事を読んだ人はそれぞれに入る。縦に足しても全体の実人数にはならない"]
    return lines


def _title_ideas(slug: str) -> list[str]:
    """ChatGPT から受け取ったタイトル案（data/seeds/*.json の title_ideas）。"""
    import json
    ideas = []
    for f in sorted((DATA_DIR / "seeds").glob("*.json")):
        ideas += json.loads(f.read_text(encoding="utf-8")).get("title_ideas", {}).get(slug, [])
    return ideas


def candidates(f: dict) -> list[dict]:
    """実績から改善候補を出す（優先度順・最大3件）。サンプル不足なら出さない。"""
    out = []
    for r in f["rows"]:
        if r["impressions"] is not None and r["impressions"] >= MIN_IMPRESSIONS and (r["search_ctr"] or 0) < 0.02:
            q = "、".join(x["query"] for x in r["top_queries"]) or "（検索語なし）"
            out.append({"priority": r["impressions"], "slug": r["slug"],
                        "title": f"[改善] 表示されるがクリックされない: {r['title'][:30]}",
                        "todo": "検索結果には出ているが、開かれにくい。検索語に合わせてタイトル・説明文を見直す。",
                        "body": f"期間 {f['period']['start']}〜{f['period']['end']}：表示 {r['impressions']}回、検索クリック {r['search_clicks']}回"
                                f"（検索CTR {r['search_ctr']:.1%}）。主な検索語：{q}。\n検索語に合わせてタイトル・説明文を見直す。"
                                + ("\nChatGPT のタイトル案（検索語と照らして検証してから使う）：" + " ／ ".join(_title_ideas(r["slug"]))
                                   if _title_ideas(r["slug"]) else "")})
        if r["pageviews"] is not None and r["pageviews"] >= MIN_PAGEVIEWS and (r["ad_click_rate"] or 0) < 0.01:
            out.append({"priority": r["pageviews"], "slug": r["slug"],
                        "title": f"[改善] 読まれるが広告がクリックされない: {r['title'][:30]}",
                        "todo": "読者の疑問に合った位置に、確認できる内容を具体的に書いた広告ボタンがあるかを見直す（報酬の高さで案件を変えない）。",
                        "body": f"期間 {f['period']['start']}〜{f['period']['end']}：記事の表示 {r['pageviews']}回、広告クリック {r['ad_clicks']}回"
                                f"（表示あたり {(r['ad_click_rate'] or 0):.1%}・利用者ベース {(r['user_click_rate'] or 0):.1%}）。\n"
                                "読者の疑問に合った位置に、確認できる内容を具体的に書いた広告ボタンがあるかを見直す（報酬の高さで案件を変えない）。"})
        if (r["ad_clicks"] or 0) >= MIN_AD_CLICKS and f["conversions"] == 0:
            out.append({"priority": r["ad_clicks"], "slug": r["slug"],
                        "title": f"[改善] 広告はクリックされるが成果がない: {r['title'][:30]}",
                        "todo": "案件と読者の悩みのずれ、記事で伝えている条件と公式ページの差を確認する。",
                        "body": f"広告クリック {r['ad_clicks']}回、A8の成果 0件（同期間）。案件と読者の悩みのずれ、記事で伝えている条件と公式ページの差を確認する。"})
    out.sort(key=lambda c: -c["priority"])
    return out[:3]


def _fmt(v, pct=False):
    if v is None:
        return "未取得"
    return f"{v:.1%}" if pct else f"{v:,}"


def timely_section() -> list[str]:
    """時事の記事（front matter の review_by）。見直し日が近い・過ぎた記事を毎週見えるようにする"""
    timely, lines = [], []
    for p in sorted(ARTICLES_DIR.glob("*.md")):
        meta, _ = parse_front_matter(p.read_text(encoding="utf-8"))
        if meta.get("review_by"):
            timely.append((str(meta["review_by"]), meta.get("slug", p.stem), str(meta.get("title", ""))))
    if timely:
        today_s = today()
        lines = ["", "### 時事の記事の見直し日（review_by）", "", "| 見直し日 | 記事 | 状態 |", "|---|---|---|"]
        for rb, slug, title in sorted(timely):
            state = "**過ぎている：書き換えか削除**" if today_s >= rb else "期限前"
            lines.append(f"| {rb} | {title[:24]}（{slug}） | {state} |")
    return lines


def markdown(f: dict, cands: list[dict]) -> str:
    p = f["period"]
    lines = [f"## ファネル（{p['start']}〜{p['end']}、全ソース同一期間）", "",
             "取得状況：" + " ／ ".join(f"{k}：{v}" for k, v in f["sources"].items()), "",
             "| 記事 | 検索表示 | 検索クリック | 検索CTR | 記事表示 | 利用者 | 広告クリック | 表示あたり | 利用者ベース | インデックス |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for r in f["rows"]:
        lines.append(f"| {r['title'][:24]} | {_fmt(r['impressions'])} | {_fmt(r['search_clicks'])} | {_fmt(r['search_ctr'], True)} | "
                     f"{_fmt(r['pageviews'])} | {_fmt(r['users'])} | {_fmt(r['ad_clicks'])} | {_fmt(r['ad_click_rate'], True)} | "
                     f"{_fmt(r['user_click_rate'], True)} | {r['index'] or '未取得'} |")
    # 案件ごとの記事PV（総PVではなく、その案件の広告を載せた記事のPVだけを合計）
    progs: dict[str, dict] = {}
    for r in f["rows"]:
        g = progs.setdefault(r["program_id"] or "（なし）", {"articles": 0, "pageviews": None, "ad_clicks": None})
        g["articles"] += 1
        for k in ("pageviews", "ad_clicks"):
            if r[k] is not None:
                g[k] = (g[k] or 0) + r[k]
    lines += ["", "### 案件ごと（その案件の広告を載せた記事だけを集計）", "",
              "| 案件 | 記事数 | 記事表示 | 広告クリック | 表示あたり |", "|---|---|---|---|---|"]
    for pid, g in progs.items():
        lines.append(f"| {pid} | {g['articles']} | {_fmt(g['pageviews'])} | {_fmt(g['ad_clicks'])} | "
                     f"{_fmt(_rate(g['ad_clicks'], g['pageviews']), True)} |")
    srcs: dict[str, int] = {}
    for r in f["rows"]:
        for ch, v in (r.get("sources") or {}).items():
            srcs[ch] = srcs.get(ch, 0) + v
    lines += _ab_section(f)
    lines += ["", "### 記事表示の流入元（GA4の既定チャネル）", "",
              ("、".join(f"{ch} {v}回" for ch, v in sorted(srcs.items(), key=lambda x: -x[1])) or
               ("データなし" if f["sources"]["ga4"] == "取得" else "未取得"))]
    # 記事以外のページの表示と、計測した場所（計測の点検用。記事の評価には使わない）
    ga_ok = f["sources"]["ga4"] == "取得"
    other = f.get("other_pages")
    lines += ["", "### 記事以外のページの表示（GA4・計測の点検用）", ""]
    if not ga_ok or other is None:
        lines.append("未取得")
    elif not other:
        lines.append("なし")
    else:
        lines += ["| ページ | 表示 |", "|---|---|"]
        lines += [f"| {k} | {v:,} |" for k, v in sorted(other.items(), key=lambda x: -x[1])[:10]]
        if len(other) > 10:
            lines.append(f"（ほか {len(other) - 10} 件）")
    ss = f.get("sessions")
    lines += ["", "### 訪問（自動アクセスの疑いを除いた数）", ""]
    if not ga_ok or not ss:
        lines.append("未取得")
    else:
        from .metrics import BOT_RULE
        lines += [f"- 読者の訪問：**{ss['readers']:,}**（全体 {ss['all']:,}、うち自動アクセスの疑い {ss['suspected_bot']:,} を除外）",
                  f"- 除いた条件：{BOT_RULE}。記事の表示数からも除いている（除いた表示 {ss.get('bot_pageviews', 0):,}）"]
        if ss.get("readers_by_channel"):
            lines.append("- 読者の流入元：" + "、".join(f"{k} {v:,}" for k, v in sorted(ss["readers_by_channel"].items(), key=lambda x: -x[1])))
        if ss.get("bot_by_country"):
            lines.append("- 除いた訪問の国：" + "、".join(f"{k} {v:,}" for k, v in sorted(ss["bot_by_country"].items(), key=lambda x: -x[1])[:5]))
    hosts = f.get("hosts")
    lines += ["", "### 計測した場所（ホスト名）", ""]
    if not ga_ok or hosts is None:
        lines.append("未取得")
    elif not hosts:
        lines.append("なし")
    else:
        prod = f.get("prod_host") or ""
        lines += ["| ホスト名 | 表示 | 扱い |", "|---|---|---|"]
        lines += [f"| {h} | {v:,} | {'本番（記事の数に入れる）' if h == prod else '本番以外（記事の数に入れない）'} |"
                  for h, v in sorted(hosts.items(), key=lambda x: -x[1])]
        ohe = f.get("other_host_events") or {}
        if ohe:
            lines.append("")
            lines.append("本番以外のホストの広告イベント（記事の数に入れない）：" +
                         "、".join(f"{k.replace('|', ' ')} {v}件" for k, v in ohe.items()))
    lines += _ad_section(f)
    # 広告クリックの照合（A8とGA4）。一致しないのが前提で、差の推移と、差が急に増えた週を見る
    cc = f.get("click_check") or []
    lines += ["", "### 広告クリックの照合（A8とGA4）", ""]
    if not cc or all(c["a8"] is None for c in cc):
        lines.append("A8の日別クリックが未取得（data/metrics/asp に status=クリック の行を入れると表示される）")
    else:
        lines += ["| 案件 | A8のクリック | GA4 記事内ボタン | GA4 中継ページ | 差（A8−GA4） |", "|---|---|---|---|---|"]
        lines += [f"| {c['program_id']} | {_fmt(c['a8'])} | {_fmt(c['ga_click'])} | {_fmt(c['ga_redirect'])} | {_fmt(c['gap'])} |"
                  for c in cc]
        lines += ["", "- 差がプラス＝GA4で見えないクリック（広告ブロック、過去のX投稿などに残る旧中継リンク、巡回プログラム）。"
                  "差がマイナス＝ボタンは押されたがA8に届いていない（離脱・計測遅れ）",
                  "- 差が急に増えた週は、不正なクリックや巡回の疑いとしてA8のレポート（素材別・日別）を確かめる"]
    # 観測中の検索語（data/watch_queries.json）。少ないうちは記事を変えず、推移だけを見る
    import json as _json
    wpath = DATA_DIR / "watch_queries.json"
    if wpath.exists():
        watch = _json.loads(wpath.read_text(encoding="utf-8")).get("queries", [])
        if watch:
            lines += ["", "### 観測中の検索語（記事は変えず、推移だけを見る）", "",
                      "| 検索語 | 記事 | 初めて見た日 | 今期の表示 | 今期のクリック | 平均順位 |", "|---|---|---|---|---|---|"]
            for w in watch:
                import unicodedata as _u
                norm = lambda s: _u.normalize("NFKC", s).replace(" ", "").lower()  # 半角カナ・全角英数・空白の違いを吸収
                hit = [q for r in f["rows"] if r["slug"] == w["article"] for q in r.get("all_queries", [])
                       if norm(q["query"]) == norm(w["query"])]
                sc_ok = f["sources"]["search_console"] == "取得" and f.get("queries_status") == "取得"
                imp = sum(q["impressions"] for q in hit) if sc_ok else None
                clk = sum(q["clicks"] for q in hit) if sc_ok else None
                pos = hit[0]["position"] if hit else "—"
                lines.append(f"| {w['query']} | {w['article'][:20]} | {w['first_seen']} | {_fmt(imp)} | {_fmt(clk)} | {pos} |")
    lines += timely_section()
    if f["revenue"] is None and f["sources"]["a8"] == "取得":
        # クリックの行だけがあり、成果（報酬）の行がない週。報酬は 0 円ではなく未取得
        a8_line = "確定報酬（A8）：未取得（成果のCSVがない。クリックは取得済み＝上の照合の表） ／ 承認待ち（発生）：未取得 ※収益の評価は確定のみ。入金は別管理"
    else:
        a8_line = (f"確定報酬（A8）：{_fmt(f['revenue'])}{'円' if f['revenue'] is not None else ''}（{_fmt(f['conversions'])}件）"
                   f" ／ 承認待ち（発生）：{_fmt(f.get('pending_revenue'))}{'円' if f.get('pending_revenue') is not None else ''}"
                   f"（{_fmt(f.get('pending_conversions'))}件） ※収益の評価は確定のみ。入金は別管理")
    lines += ["", a8_line, "",
              "- 検索表示・検索クリック＝Search Console の page 単位の合計（匿名化された検索語の分を含む）。検索語の内訳の合計とは一致しない",
              "- 広告クリック＝記事内ボタンの affiliate_click イベント。中継ページ到達（affiliate_redirect）は別集計で、合算しない",
              "- 利用者数は記事ごとの合計のため、複数記事を読んだ人は重複して数えられる", "",
              "## 改善候補（実績にもとづく・最大3件）", ""]
    if cands:
        lines += [f"{i}. **{c['title']}** — {c['body']}" for i, c in enumerate(cands, 1)]
    else:
        lines.append(f"データが判断基準（検索表示{MIN_IMPRESSIONS}回・記事表示{MIN_PAGEVIEWS}回・広告クリック{MIN_AD_CLICKS}回）に届いていないため、結論を保留して観測を続けます。")
    return "\n".join(lines) + "\n"
