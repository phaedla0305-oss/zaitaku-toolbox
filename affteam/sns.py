"""⑤ 販売（集客）: 公開済み記事の SNS 告知。

既定は「投稿キュー（reports/sns_queue.md）を作るだけ」。
config.yaml の sns.live: true か環境変数 SNS_LIVE=1、かつ X API の鍵があるときだけ実投稿する。
A/B テストのため、投稿ごとに案を順番に使い、UTM で案番号を記録する。
"""
from __future__ import annotations

import json
from pathlib import Path
import re
import os

from .config import DATA_DIR, ROOT, REPORTS_DIR, SNS_DIR, is_dry_run, load_config, today, write_json, write_text

STATE = DATA_DIR / "sns_posted.json"
VALUE = DATA_DIR / "sns_value_posts.json"  # リンクなし・案件名なしの役立つ投稿（ChatGPT 作成 → 検証済み）
VIDEO = DATA_DIR / "sns_video_posts.json"  # 動画付きの告知（Veo で作成、運営者確認済み。date の日から1件ずつ。2026-12-10）
VALUE_EVERY = 3  # 既定は3投稿に1回。config の sns.value_every で変えられる


def _value_post(cfg: dict) -> tuple[int, str] | None:
    """未投稿の役立つ投稿を1件返す。NG表現・広告リンク・URLを含むものは使わない。"""
    import re

    if not VALUE.exists():
        return None
    data = json.loads(VALUE.read_text(encoding="utf-8"))
    posts = list(enumerate(data.get("posts", [])))
    # 季節の先出しの期間中は、season_boost.slugs の記事の役立つ投稿を先に使う（広告投稿と同じ扱い。2026-12-10）
    sb = cfg["sns"].get("season_boost") or {}
    day = _jst_today()
    if sb and str(sb.get("from", "")) <= day <= str(sb.get("to", "")):
        boost = set(sb.get("slugs", []))
        posts.sort(key=lambda x: x[1].get("slug") not in boost)  # 安定ソート：それ以外の順番は変えない
    # first_from（YYYY-MM-DD、日本時間）の日が来た投稿は、ほかより先に使う。在庫が多いと、期限（expires）つきの投稿が
    # 順番待ちのまま期限切れになるため（2026-12-18）
    posts.sort(key=lambda x: not (x[1].get("first_from") and str(x[1]["first_from"]) <= day))
    for i, p in posts:
        text = p.get("text", "")
        if p.get("posted") or not text or "http" in text:
            continue
        if p.get("expires") and today() >= p["expires"]:  # 時事の投稿は期限（YYYY-MM-DD）の日から使わない
            continue
        if any(re.search(r["pattern"], text) for r in cfg["compliance"]["ng_patterns"]):
            print(f"[販売] 役立つ投稿 #{i + 1} は NG 表現を含むため使いません")
            continue
        return i, text
    return None


def _x_len(text: str) -> int:
    """X の文字数（日本語などは2、URL は23として数える。投稿できる上限は280）。"""
    text = re.sub(r"https?://\S+", "x" * 23, text)
    return sum(1 if ord(c) <= 0x10FF or 0x2000 <= ord(c) <= 0x200D or 0x2010 <= ord(c) <= 0x201F or 0x2032 <= ord(c) <= 0x2037
               else 2 for c in text)


def _upload_video(path: Path) -> str:
    """X API v2 の分割アップロード（initialize → append → finalize → 処理待ち）。媒体IDを返す。
    手順は docs.x.com「Chunked media upload」（2026-12-10 確認）。認証は投稿と同じ OAuth 1.0a のユーザー鍵。"""
    import time
    from requests_oauthlib import OAuth1Session

    s = OAuth1Session(os.environ["X_API_KEY"], os.environ["X_API_SECRET"],
                      os.environ["X_ACCESS_TOKEN"], os.environ["X_ACCESS_SECRET"])
    base = "https://api.x.com/2/media/upload"
    data = path.read_bytes()
    r = s.post(f"{base}/initialize", json={"media_type": "video/mp4", "total_bytes": len(data), "media_category": "tweet_video"})
    r.raise_for_status()
    mid = r.json()["data"]["id"]
    step = 4 * 1024 * 1024
    for i in range(0, len(data), step):
        s.post(f"{base}/{mid}/append", data={"segment_index": str(i // step)},
               files={"media": data[i:i + step]}).raise_for_status()
    r = s.post(f"{base}/{mid}/finalize")
    r.raise_for_status()
    info = r.json().get("data", {}).get("processing_info")
    for _ in range(60):
        if not info or info.get("state") == "succeeded":
            return mid
        if info.get("state") == "failed":
            raise RuntimeError(f"X の動画処理に失敗しました: {info}")
        time.sleep(int(info.get("check_after_secs", 5)))
        r = s.get(base, params={"command": "STATUS", "media_id": mid})
        r.raise_for_status()
        info = r.json().get("data", {}).get("processing_info")
    raise RuntimeError("X の動画処理が終わりませんでした")


def _post_x(text: str, video: Path | None = None) -> str:
    import tweepy  # pip install tweepy（実投稿するときだけ必要）

    client = tweepy.Client(
        consumer_key=os.environ["X_API_KEY"], consumer_secret=os.environ["X_API_SECRET"],
        access_token=os.environ["X_ACCESS_TOKEN"], access_token_secret=os.environ["X_ACCESS_SECRET"],
    )
    if video:
        return str(client.create_tweet(text=text, media_ids=[_upload_video(video)]).data["id"])
    return str(client.create_tweet(text=text).data["id"])


def _video_post() -> tuple[int, dict] | None:
    """date（日本時間）を過ぎた未投稿の動画付き告知を1件返す。"""
    if not VIDEO.exists():
        return None
    day = _jst_today()
    for i, p in enumerate(json.loads(VIDEO.read_text(encoding="utf-8")).get("posts", [])):
        if not p.get("posted") and str(p.get("date", "")) <= day and (ROOT / p["media"]).exists():
            return i, p
    return None


def pr_first(text: str, tags=("#PR", "#広告")) -> str:
    """広告であることを最初に分かるようにする：文中・文末の #PR / #広告 を外し、先頭に【PR】を付ける。
    （ステマ規制への対応。表示位置を本文の最後から先頭へ移すだけで、本文は変えない）"""
    import re

    body = text.strip()
    if body.startswith("【PR】"):
        return body
    for t in tags:
        body = re.sub(r"\s*" + re.escape(t) + r"(?![\w])", "", body)
    return "【PR】" + body.strip()



def _jst_today() -> str:
    import datetime as _d
    return (_d.datetime.now(_d.timezone.utc) + _d.timedelta(hours=9)).date().isoformat()


def _hours_since(iso: str | None) -> float:
    import datetime as _d
    if not iso:
        return 1e9
    try:
        return (_d.datetime.now(_d.timezone.utc) - _d.datetime.fromisoformat(iso)).total_seconds() / 3600
    except ValueError:
        return 1e9


def run(max_posts: int | None = None) -> int:
    """1日（日本時間）に最大 max_posts 件（既定は config の sns.posts_per_day）投稿する。
    1回の実行で投稿するのは1件まで。前の投稿から sns.min_hours_between 時間たっていなければ投稿しない
    （公開のたびに呼ばれても、続けて投稿しない）。
    投稿する記事は「投稿回数が少ない記事 → 新しい記事」の順に選び、同じ記事を続けて投稿しない。"""
    import datetime as _d

    cfg = load_config()
    if max_posts is None:
        max_posts = int(cfg["sns"].get("posts_per_day", 1))
    gap = float(cfg["sns"].get("min_hours_between", 0))
    live = (cfg["sns"].get("live") or os.getenv("SNS_LIVE") == "1") and not is_dry_run()
    keys = ("X_API_KEY", "X_API_SECRET", "X_ACCESS_TOKEN", "X_ACCESS_SECRET")
    if live and not all(os.getenv(k) for k in keys):
        print("[販売] X の API キーが未登録のため、投稿キューの作成に切り替えます")
        live = False
    raw = json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else {}
    state = raw if "posts" in raw else {"posts": raw, "last_post_date": None, "posted_today": 0}  # 旧形式から移行
    day = _jst_today()
    if state.get("last_post_date") != day:
        state["posted_today"] = 0
    since = _hours_since(state.get("last_post_at"))
    # GitHub の定期実行は数時間遅れることがあり、深夜・早朝の投稿でその日の上限を使い切らないよう、投稿しない時間帯を設ける
    q0, q1 = (int(x) for x in cfg["sns"].get("quiet_hours_jst", [0, 7]))
    hour = (_d.datetime.now(_d.timezone.utc) + _d.timedelta(hours=9)).hour
    quiet = q0 <= hour < q1
    if quiet:
        print(f"[販売] 日本時間 {hour} 時は投稿しない時間帯（{q0}〜{q1}時）のため、投稿しません")
    # 投稿してよいか：投稿しない時間帯でない・その日の上限未満・1回の実行で1件まで・前の投稿から gap 時間以上
    can_post = lambda: not quiet and state["posted_today"] < max_posts and posted < 1 and since >= gap  # noqa: E731
    base = cfg["site"]["url"].rstrip("/")
    posted = 0

    items = []
    for f in SNS_DIR.glob("*.json"):
        sns = json.loads(f.read_text(encoding="utf-8"))
        slug, posts = sns["slug"], sns.get("x_posts", [])
        n = state["posts"].get(slug, 0)
        if n < len(posts):
            items.append({"n": n, "created": str(sns.get("created", "")), "slug": slug, "posts": posts, "url": sns.get("url")})
    items.sort(key=lambda x: x["created"], reverse=True)  # 新しい記事を先に
    items.sort(key=lambda x: x["n"])                      # 投稿回数が少ない記事を優先（安定ソート）
    sb = cfg["sns"].get("season_boost") or {}
    if sb and str(sb.get("from", "")) <= day <= str(sb.get("to", "")):  # 季節の記事を期間中だけ先に出す（2026-12-09 試行）
        boost = set(sb.get("slugs", []))
        items.sort(key=lambda x: x["slug"] not in boost)

    queue = []
    # value_every 投稿に1回は、案件名を出さない役立つ投稿にする（宣伝ばかりにならないように。リンクはサイトのトップだけ）
    every = max(1, int(cfg["sns"].get("value_every", VALUE_EVERY)))
    total = sum(state["posts"].values()) + state.get("value_posted", 0)
    # 予定日の来た動画付きの告知を、他の投稿より先に1件出す（失敗したら文字だけの投稿に戻る。2026-12-10）
    if live and can_post():
        nv = _video_post()
        if nv:
            i, p = nv
            text = pr_first(p["text"]) + "\n" + (f"{base}/articles/{p['slug']}.html?utm_source=x&utm_medium=social"
                                                 f"&utm_campaign={p['slug']}&utm_content=video{i + 1}")
            try:
                pid = _post_x(text, ROOT / p["media"])
                print(f"[販売] X に動画付きで投稿: {p['slug']} video{i + 1} (id={pid})")
                data = json.loads(VIDEO.read_text(encoding="utf-8"))
                data["posts"][i]["posted"] = day
                write_json(VIDEO, data)
                state["posted_today"] += 1
                state["last_post_date"] = day
                state["last_post_at"] = _d.datetime.now(_d.timezone.utc).isoformat(timespec="seconds")
                posted += 1
            except Exception as e:  # 動画で失敗しても、ふだんの投稿は止めない
                print(f"::warning::動画付きの投稿に失敗しました（{p['slug']} video{i + 1}）: {e}")
    vp = _value_post(cfg) if (live and can_post() and total % every == every - 1) else None
    if vp:
        i, text = vp
        # 役立つ投稿にサイトのトップのURL（UTM付き）を添える（2026-12-10 運営者提案）。自サイトへの誘導も広告として
        # 扱う（A8の案内）ため、【PR】を先頭に付ける。sns.value_link: false で元のリンクなしに戻せる
        if cfg["sns"].get("value_link", True):
            linked = pr_first(text) + "\n" + f"{base}/?utm_source=x&utm_medium=social&utm_campaign=value&utm_content=v{i + 1}"
            if _x_len(linked) <= 280:
                text = linked
        elif any(k in text for k in (cfg["sns"].get("value_pr_keywords") or [])):
            # リンクなしでも、回線・サービスの名前を出す投稿（値上げ・乗り換えの話）は宣伝と受け取られうるので【PR】を付ける（2026-12-14）
            text = pr_first(text)
        pid = _post_x(text)
        print(f"[販売] X に投稿（役立つ投稿 #{i + 1}{'・トップのURL付き' if 'utm_campaign=value' in text else ''}）(id={pid})")
        data = json.loads(VALUE.read_text(encoding="utf-8"))
        data["posts"][i]["posted"] = day
        write_json(VALUE, data)
        state["value_posted"] = state.get("value_posted", 0) + 1
        state["posted_today"] += 1
        state["last_post_date"] = day
        state["last_post_at"] = _d.datetime.now(_d.timezone.utc).isoformat(timespec="seconds")
        posted += 1
    # 季節が過ぎた投稿文（「年末年始」など）は出さずに飛ばす。stale_after（日本時間）を過ぎたら、
    # stale_words を含む投稿文を投稿済みと同じ扱いで先へ進め、飛ばした分は state["skipped"] に残す（2026-12-10）
    stale_after = str(sb.get("stale_after", "")) if sb else ""
    stale_re = re.compile("|".join(map(re.escape, sb.get("stale_words", [])))) if stale_after and sb.get("stale_words") else None
    if stale_re and day > stale_after:
        for it in items:
            while it["n"] < len(it["posts"]) and stale_re.search(it["posts"][it["n"]]):
                if live:
                    state.setdefault("skipped", []).append([it["slug"], it["n"], day])
                    state["posts"][it["slug"]] = it["n"] + 1
                print(f"[販売] 季節が過ぎたため飛ばす: {it['slug']} v{it['n'] + 1}")
                it["n"] += 1
        items = [it for it in items if it["n"] < len(it["posts"])]
    for it in items:
        n, slug = it["n"], it["slug"]
        # サイトの記事はUTM付きのURL。note など外部の記事は JSON の "url" をそのまま使う（2026-12-10）
        url = it.get("url") or f"{base}/articles/{slug}.html?utm_source=x&utm_medium=social&utm_campaign={slug}&utm_content=v{n + 1}"
        text = pr_first(it["posts"][n]) + "\n" + url
        if live and can_post():
            pid = _post_x(text)
            print(f"[販売] X に投稿: {slug} v{n + 1} (id={pid})")
            state["posts"][slug] = n + 1
            state["posted_today"] += 1
            state["last_post_date"] = day
            state["last_post_at"] = _d.datetime.now(_d.timezone.utc).isoformat(timespec="seconds")
            posted += 1
        else:
            queue.append(f"## {slug}（案 v{n + 1}）\n\n```\n{text}\n```\n")
    if live and not posted:
        if state["posted_today"] >= max_posts:
            print(f"[販売] 本日（{day}）は上限 {max_posts} 件まで投稿済みのため、追加の投稿はしません")
        elif since < gap:
            print(f"[販売] 前の投稿から {since:.1f} 時間（{gap:g} 時間あける）のため、今回は投稿しません")

    write_json(STATE, state)
    if queue:
        header = f"# SNS 投稿キュー（{today()}）\n\n手動投稿する場合はコピーして使ってください。\n\n"
        write_text(REPORTS_DIR / "sns_queue.md", header + "\n".join(queue))
        print(f"[販売] 投稿キュー {len(queue)} 件: reports/sns_queue.md")
    return posted
