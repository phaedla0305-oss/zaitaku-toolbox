"""計測データの取得（Claude API を使わない）。

- GA4 Data API: 記事別の閲覧数・利用者数、広告クリック（affiliate_click）と中継ページ到達（affiliate_redirect）
- Search Console API: 記事別の表示回数・クリック数・検索語、サイトマップ、インデックス状況
取れたもの・取れなかったものを区別して返す（取れなければ値を作らず status に理由を書く）。

必要な環境変数:
  GOOGLE_APPLICATION_CREDENTIALS … サービスアカウント鍵（閲覧権限のみ）
  GA4_PROPERTY_ID               … GA4 のプロパティID
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import urllib.parse

from .config import PRIVATE_DIR, load_config, write_json

# 広告が見えた回数（affiliate_view）を1日分そろって数えられる最初の日。計測の最終修正が12/19の途中に入ったため、
# これより前を含む期間は、0 ではなく未取得として扱う（docs/decision-strategy_2026-12-18.md）
AD_VIEW_FROM = "2026-12-20"

SLUG_RE = re.compile(r"/articles/([a-z0-9-]+)\.html")
GSC_SCOPE = "https://www.googleapis.com/auth/webmasters.readonly"


def public_status(v: dict) -> str:
    """公開のログ・レポートに出す取得状況。エラーの文にはプロパティやアカウントの情報が入りうるので、種類だけにする。"""
    if v.get("status") != "取得":
        return "未取得"
    return "取得" if v.get("pages_status", "取得") == "取得" else "一部未取得"


def _slug(path: str) -> str | None:
    m = SLUG_RE.search(path or "")
    return m.group(1) if m else None


def _period(days: int, include_today: bool = False) -> tuple[str, str]:
    today = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=9)).date()  # 実行環境の時計によらず日本時間
    end = today - dt.timedelta(days=0 if include_today else 1)
    return (end - dt.timedelta(days=days - 1)).isoformat(), end.isoformat()


# ---------------- GA4 ----------------
BOT_RULE = "日本以外（国が不明を含む）から、かつ画面800×600またはページに留まった操作が0回の訪問"


def _suspected_bot(country: str, resolution: str, engaged: float) -> bool:
    """自動アクセスの疑い（2026-12-14 運営者決定で集計から除く）。
    12/7〜14 の「直接」の訪問は、米国のデータセンターの町（Council Bluffs・Boardman・Ashburn など）から、
    画面 800×600、トップに約1秒、操作0回が大半だった。日本語のサイトなので、日本以外で操作のない訪問は読者として数えない。"""
    return country != "Japan" and (resolution == "800x600" or not engaged)  # 国が不明（(not set)）も日本以外として扱う


def ga4(start: str, end: str) -> dict:
    prop = os.getenv("GA4_PROPERTY_ID") or str(load_config()["site"].get("ga4_property_id") or "")
    if not prop or not os.getenv("GOOGLE_APPLICATION_CREDENTIALS"):
        return {"status": "未取得（GA4の認証情報が未設定）"}
    try:
        from google.analytics.data_v1beta import BetaAnalyticsDataClient
        from google.analytics.data_v1beta.types import (DateRange, Dimension, Filter, FilterExpression,
                                                        FilterExpressionList, Metric, RunReportRequest)
        client = BetaAnalyticsDataClient()

        def run(dims, metrics, event=None, hosts=None):
            req = RunReportRequest(property=f"properties/{prop}", dimensions=[Dimension(name=d) for d in dims],
                                   metrics=[Metric(name=m) for m in metrics],
                                   date_ranges=[DateRange(start_date=start, end_date=end)], limit=10000)
            exps = []
            if event:
                exps.append(FilterExpression(filter=Filter(
                    field_name="eventName", string_filter=Filter.StringFilter(value=event))))
            if hosts:
                exps.append(FilterExpression(filter=Filter(
                    field_name="hostName", in_list_filter=Filter.InListFilter(values=hosts))))
            if exps:
                req.dimension_filter = exps[0] if len(exps) == 1 else FilterExpression(
                    and_group=FilterExpressionList(expressions=exps))
            return [([v.value for v in r.dimension_values], [float(v.value or 0) for v in r.metric_values])
                    for r in client.run_report(req).rows]

        # 本番のホスト名（例：zaitaku-toolbox.com）。ほかのホスト（手元の確認用サーバーなど）は記事の数に入れない
        site = load_config()["site"]
        prod = urllib.parse.urlparse(site["url"]).hostname or ""
        # 記事として数える（ホスト, パスの先頭）。新URLに加えて、移行前の旧URL（site.legacy_urls）で見られた分も入れる
        bases = [urllib.parse.urlparse(u) for u in [site["url"], *site.get("legacy_urls", [])]]
        bases = [(b.hostname or "", b.path.rstrip("/") + "/") for b in bases]

        def is_article(host: str, path: str) -> bool:
            return any(host == h and path.startswith(pre) for h, pre in bases)
        pages, other_paths, hosts = {}, {}, {}
        bot_pv = 0
        for (host, path, country, res), (pv, users, eng) in run(["hostName", "pagePath", "country", "screenResolution"],
                                                                ["screenPageViews", "totalUsers", "engagedSessions"]):
            hosts[host] = hosts.get(host, 0) + int(pv)
            if _suspected_bot(country, res, eng):  # 海外のデータセンターなどからの自動アクセス（2026-12-14 運営者決定で集計から除く）
                bot_pv += int(pv)
                continue
            s = _slug(path)
            if s and is_article(host, path):
                p = pages.setdefault(s, {"pageviews": 0, "users": 0})
                p["pageviews"] += int(pv)
                p["users"] += int(users)  # パスごとの利用者数の合計（同じ人が複数パスにいると重複しうる）
            else:
                key = path if host == prod else f"{host}{path}"
                other_paths[key] = other_paths.get(key, 0) + int(pv)  # トップ・旧URL・中継ページ・本番以外のホストなど
        # 流入元（GA4 の既定チャネル：Organic Search／Direct／Organic Social など）を記事ごとに
        for (host, path, ch), (pv,) in run(["hostName", "pagePath", "sessionDefaultChannelGroup"], ["screenPageViews"]):
            s = _slug(path)
            if s and is_article(host, path) and s in pages:
                src = pages[s].setdefault("sources", {})
                src[ch] = src.get(ch, 0) + int(pv)
        clicks, other_host_events = {}, {}
        for event in ("affiliate_click", "affiliate_redirect"):
            for (host, article, pid), (cnt,) in run(["hostName", "customEvent:article", "customEvent:program_id"],
                                                    ["eventCount"], event=event):
                if host not in {h for h, _ in bases}:  # 本番（新旧）以外のホストのイベントは別枠
                    k = f"{host}|{event}"
                    other_host_events[k] = other_host_events.get(k, 0) + int(cnt)
                    continue
                c = clicks.setdefault(f"{article}|{pid}", {"article": article, "program_id": pid,
                                                             "affiliate_click": 0, "affiliate_redirect": 0})
                c[event] += int(cnt)
        # 広告が見えた回数。クリックと同じ本番ホストだけを数える。取れないときは None（未取得）にし、ほかの集計は残す。
        # 人数は「記事」だけを項目にして取り直す。案件やホスト（旧URLと新URL）ごとの人数を足すと、同じ人が重なって増えるため、
        # ホストは項目に入れず絞り込みに使う
        views, article_users = None, None
        try:
            if start >= AD_VIEW_FROM:
                v: dict[str, dict] = {}
                for (host, article, pid), (cnt,) in run(["hostName", "customEvent:article", "customEvent:program_id"],
                                                        ["eventCount"], event="affiliate_view"):
                    if host in {h for h, _ in bases}:
                        d = v.setdefault(article, {})
                        d[pid] = d.get(pid, 0) + int(cnt)
                views = v
            u: dict[str, dict] = {}
            for event in ("affiliate_view", "affiliate_click"):
                for (article,), (users,) in run(["customEvent:article"], ["totalUsers"], event=event,
                                                hosts=sorted({h for h, _ in bases})):
                    u.setdefault(article, {"affiliate_view": 0, "affiliate_click": 0})[event] = int(users)
            article_users = u
        except Exception as e:  # noqa: BLE001  表示の集計だけの失敗で、週次全体を未取得にしない
            views = article_users = None
            print(f"[計測] 広告の表示は未取得（{type(e).__name__}）")
        # 訪問（セッション）を、自動アクセスの疑いを除いた数と除いた数に分ける
        sess = {"all": 0, "suspected_bot": 0, "readers": 0, "bot_pageviews": bot_pv, "readers_by_channel": {}, "bot_by_country": {}}
        for (country, res, ch), (n, eng) in run(["country", "screenResolution", "sessionDefaultChannelGroup"],
                                                ["sessions", "engagedSessions"]):
            sess["all"] += int(n)
            if _suspected_bot(country, res, eng):
                sess["suspected_bot"] += int(n)
                sess["bot_by_country"][country] = sess["bot_by_country"].get(country, 0) + int(n)
            else:
                sess["readers"] += int(n)
                sess["readers_by_channel"][ch] = sess["readers_by_channel"].get(ch, 0) + int(n)
        return {"status": "取得", "pages": pages, "other_paths": other_paths, "hosts": hosts, "prod_host": prod, "sessions": sess,
                "other_host_events": other_host_events, "ad_events": list(clicks.values()),
                "ad_views": views, "ad_article_users": article_users}
    except Exception as e:  # 権限・API無効などはそのまま理由を返す
        return {"status": f"未取得（{type(e).__name__}: {str(e)[:200]}）"}


# ---------------- Search Console ----------------
def gsc(start: str, end: str) -> dict:
    path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
    if not path:
        return {"status": "未取得（認証情報が未設定）"}
    cfg = load_config()["site"]
    site = cfg["url"].rstrip("/") + "/"
    # API で指定するプロパティ。ドメインプロパティは "sc-domain:ドメイン"。未設定なら URL プレフィックス（site.url）
    prop = (cfg.get("gsc_property") or "").strip() or site
    legacy = [u.rstrip("/") + "/" for u in cfg.get("legacy_urls") or []]
    try:
        from google.auth.transport.requests import AuthorizedSession
        from google.oauth2 import service_account
        sess = AuthorizedSession(service_account.Credentials.from_service_account_file(path, scopes=[GSC_SCOPE]))

        def _base(p: str) -> str:
            return f"https://searchconsole.googleapis.com/webmasters/v3/sites/{urllib.parse.quote(p, safe='')}"

        QUERY_ROW_LIMIT = 25000

        def _fetch(p: str, dims: list[str]):
            """(行のリスト, None) か (None, 失敗の理由)。例外も失敗として返し、ほかの取得済みの値を消さない"""
            try:
                resp = sess.post(f"{_base(p)}/searchAnalytics/query",
                                 json={"startDate": start, "endDate": end, "dimensions": dims, "rowLimit": QUERY_ROW_LIMIT})
            except Exception as e:  # noqa: BLE001  タイムアウトなど
                return None, f"{type(e).__name__}"
            if resp.status_code != 200:
                return None, f"{resp.status_code}"
            return resp.json().get("rows", []), None

        # 記事の表示・クリックは「page」だけで取った値を使う。「page＋query」の行を足すと、
        # 匿名化された検索語（プライバシーのため Search Console が出さない語）の分が抜けて少なくなる。
        # 検索語の内訳は別に取り、合計と一致しなくてよい。取れなかった数は推定・補完せず None（未取得）にする
        base = _base(prop)
        prows, err = _fetch(prop, ["page"])
        if prows is None:
            return {"status": f"未取得（Search Console API page {err}）", "property": prop}
        # データがない日は返らず、日付は米国太平洋時間（公式の Search Analytics: query）。最後の行が期間の終わりより前なら、
        # まだ集計されていないのか本当に表示がないのかを区別できないので、残りの日を 0 とみなさない
        drows, _ = _fetch(prop, ["date"])
        data_through = max((r["keys"][0] for r in drows), default=None) if drows is not None else None
        pages: dict[str, dict] = {}
        page_notes, query_notes = [], []

        def _add_pages(rows: list) -> None:
            for row in rows:
                s = _slug(row["keys"][0]) or row["keys"][0]
                p = pages.setdefault(s, {"impressions": 0, "clicks": 0, "queries": []})
                p["impressions"] += int(row.get("impressions", 0))
                p["clicks"] += int(row.get("clicks", 0))

        query_rows: list[tuple[list, str]] = []
        _add_pages(prows)
        qrows, err = _fetch(prop, ["page", "query"])
        if qrows is None:
            query_notes.append(f"{prop}：検索語は未取得（{err}）")
        else:
            query_rows.append((qrows, prop))
            if len(qrows) >= QUERY_ROW_LIMIT:
                query_notes.append(f"{prop}：検索語の行が上限（{QUERY_ROW_LIMIT}行）に達した（一部未取得）")
        # 旧URLのプロパティ（移行前の公開URL）。検索結果に旧URLが残っている間の分も記事の数に入れる
        legacy_status = {}
        for lp in legacy:
            rows, err = _fetch(lp, ["page"])
            if rows is None:
                legacy_status[lp] = f"未取得（page {err}）"
                page_notes.append(f"{lp}：page は未取得（{err}）")
                query_notes.append(f"{lp}：検索語も未取得（page が取れないため）")
                continue
            _add_pages(rows)
            lq, err = _fetch(lp, ["page", "query"])
            if lq is None:
                legacy_status[lp] = f"取得（ページ {len(rows)}行、検索語は未取得 {err}）"
                query_notes.append(f"{lp}：検索語は未取得（{err}）")
            else:
                query_rows.append((lq, lp))
                legacy_status[lp] = f"取得（ページ {len(rows)}行）"
                if len(lq) >= QUERY_ROW_LIMIT:
                    query_notes.append(f"{lp}：検索語の行が上限（{QUERY_ROW_LIMIT}行）に達した（一部未取得）")
        pages_ok = not page_notes
        queries_ok = not query_notes
        for rows, origin in query_rows:
            for row in rows:
                page, query = row["keys"]
                s = _slug(page) or page
                # page 単位の行がない URL は、表示・クリックを 0 にせず未取得のままにする
                p = pages.setdefault(s, {"impressions": None, "clicks": None, "queries": [],
                                         "page_status": "未取得（page 単位の行なし）"})
                p["queries"].append({"query": query, "impressions": int(row.get("impressions", 0)),
                                     "clicks": int(row.get("clicks", 0)), "position": round(row.get("position", 0), 1),
                                     "property": origin})
        for p in pages.values():
            p.setdefault("page_status", "取得" if pages_ok else "一部未取得（旧URLの page が取れていない）")
            p["queries_status"] = "取得" if queries_ok else "未取得（検索語の内訳が一部のプロパティで取れていない）"
            qi = sum(q["impressions"] for q in p["queries"])
            qc = sum(q["clicks"] for q in p["queries"])
            p["query_impressions"] = qi if queries_ok else None
            p["query_clicks"] = qc if queries_ok else None
            # 検索語の一覧に出ない分（匿名化）。page と検索語の両方がそろったときだけ出す
            both = queries_ok and p["page_status"] == "取得" and p["impressions"] is not None
            p["unlisted_impressions"] = max(p["impressions"] - qi, 0) if both else None
            p["unlisted_clicks"] = max(p["clicks"] - qc, 0) if both else None
        sm = sess.get(f"{base}/sitemaps")
        sitemaps = [{"path": s.get("path"), "lastDownloaded": s.get("lastDownloaded"), "errors": s.get("errors"),
                     "warnings": s.get("warnings"), "isPending": s.get("isPending")}
                    for s in (sm.json().get("sitemap", []) if sm.status_code == 200 else [])]
        index = {}
        for url in _article_urls(site):
            ir = sess.post("https://searchconsole.googleapis.com/v1/urlInspection/index:inspect",
                           json={"inspectionUrl": url, "siteUrl": prop})
            res = ir.json().get("inspectionResult", {}).get("indexStatusResult", {}) if ir.status_code == 200 else {}
            index[_slug(url) or url] = res.get("coverageState") or f"取得失敗 {ir.status_code}"
        return {"status": "取得", "property": prop, "legacy": legacy_status, "data_through": data_through,
                "aggregation": "記事の表示・クリック＝page 単位の合計（匿名の検索語を含む）。queries＝page＋query の内訳（合計と一致しない）",
                # page 単位の合計がすべてのプロパティで取れたか。欠けたら記事の表示・クリックは未取得として扱う
                "pages_status": "取得" if pages_ok else "一部未取得",
                "page_notes": page_notes,
                # 検索語の内訳がすべてのプロパティで取れたか。欠けたら検索語ごとの数は 0 ではなく未取得
                "queries_status": "取得" if queries_ok else "未取得",
                "query_notes": query_notes,
                "pages": pages, "sitemaps": sitemaps, "index": index}
    except Exception as e:
        return {"status": f"未取得（{type(e).__name__}: {str(e)[:200]}）"}


def _article_urls(site: str) -> list[str]:
    from .config import ARTICLES_DIR
    return [f"{site}articles/{p.stem}.html" for p in sorted(ARTICLES_DIR.glob("*.md"))]


# ---------------- A8（CSV） ----------------
def a8(start: str, end: str) -> dict:
    """A8 の成果。status 列（発生／確定／否認／入金）で分けて集計する。
    status 列がない古い形式は「確定」とみなす。期間は成果の発生日（date）で区切る。"""
    from .measure import _num, _read
    rows = [r for r in _read("asp") if start <= r.get("date", "") <= end]
    if not rows:
        return {"status": "未取得（A8の成果CSVがない）"}
    by, clicks = {}, {}
    for r in rows:
        st = (r.get("status") or "確定").strip()
        if st == "クリック":  # A8の日別クリック（成果ではない）。GA4との照合用
            pid = (r.get("program_id") or "").strip() or "（不明）"
            clicks[pid] = clicks.get(pid, 0) + int(_num(r.get("clicks")))
            continue
        b = by.setdefault(st, {"conversions": 0, "revenue": 0})
        b["conversions"] += int(_num(r.get("conversions")))
        b["revenue"] += int(_num(r.get("revenue")))
    if not by:  # クリックの行だけ（成果の行がない）。成果は0ではなく未取得として扱う
        return {"status": "取得", "by_status": {}, "clicks": clicks, "conversions": None, "revenue": None,
                "pending_conversions": None, "pending_revenue": None}
    conf = by.get("確定", {"conversions": 0, "revenue": 0})
    return {"status": "取得", "by_status": by, "clicks": clicks if any(
                (r.get("status") or "").strip() == "クリック" for r in rows) else None,
            "conversions": conf["conversions"], "revenue": conf["revenue"],  # 収益の評価は確定のみ
            "pending_conversions": by.get("発生", {}).get("conversions", 0),
            "pending_revenue": by.get("発生", {}).get("revenue", 0)}


def snapshot(days: int = 28, include_today: bool = False) -> dict:
    start, end = _period(days, include_today)
    return {"period": {"start": start, "end": end, "note": "両端を含む。GA4・Search Console・A8 で同じ期間"},
            "ga4": ga4(start, end), "search_console": gsc(start, end), "a8": a8(start, end)}


def run(days: int = 28, include_today: bool = False) -> dict:
    snap = snapshot(days, include_today)
    write_json(PRIVATE_DIR / "metrics_snapshot.json", snap)  # 数字の詳細はコミットしない（.gitignore の .private/）
    print(json.dumps({k: (v if k == "period" else {"status": public_status(v)}) for k, v in snap.items()},
                     ensure_ascii=False))
    return snap
