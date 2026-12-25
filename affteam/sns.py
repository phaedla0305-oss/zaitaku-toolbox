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
        if p.get("posted") or not text or "http" in text.lower():
            continue
        if p.get("expires") and day >= str(p["expires"]):  # 時事の投稿は期限（YYYY-MM-DD、日本時間）の日から使わない
            continue
        if any(re.search(r["pattern"], text) for r in cfg["compliance"]["ng_patterns"]):
            print(f"[販売] 役立つ投稿 #{i + 1} は NG 表現を含むため使いません")
            continue
        return i, text
    return None


def _x_len(text: str) -> int:
    """X の文字数（日本語などは2、URL は23として数える。投稿できる上限は280）。"""
    text = _URL.sub("x" * 23, text)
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
    # 送る直前の保証：広告の表示が要る投稿は先頭が「【PR】」でなければ送らない。長すぎるものも送らない
    if needs_pr(text) and not text.startswith(PR_LABEL):
        raise ValueError(f"先頭に「{PR_LABEL}」がない広告の投稿は送りません")
    if not url_ok(text):
        raise ValueError("自サイト・note の記事以外の URL を含む投稿は送りません")
    if _x_len(text) > 280:
        raise ValueError("280字相当を超える投稿は送りません")
    import tweepy  # pip install tweepy（実投稿するときだけ必要）

    client = tweepy.Client(
        consumer_key=os.environ["X_API_KEY"], consumer_secret=os.environ["X_API_SECRET"],
        access_token=os.environ["X_ACCESS_TOKEN"], access_token_secret=os.environ["X_ACCESS_SECRET"],
    )
    if video:
        return str(client.create_tweet(text=text, media_ids=[_upload_video(video)]).data["id"])
    return str(client.create_tweet(text=text).data["id"])


def _video_post(cfg: dict) -> tuple[int, dict] | None:
    """date（日本時間）を過ぎた未投稿の動画付き告知を1件返す。
    時期が過ぎたもの（_expired。文字だけの告知と同じ規則）は出さずに次を見る（2026-12-25）"""
    if not VIDEO.exists():
        return None
    day = _jst_today()
    for i, p in enumerate(json.loads(VIDEO.read_text(encoding="utf-8")).get("posts", [])):
        if (not p.get("posted") and str(p.get("date", "")) <= day and not _expired(p["slug"], p["text"], cfg, day)
                and (ROOT / p["media"]).exists()):
            return i, p
    return None


# X の広告表示。先頭に【PR】を1つ。過去の表記も読み取る。
PR_LABEL = "【PR】"
# 先頭にすでにある広告の表示（旧形式・表記ゆれ）。PR_LABEL にそろえる
_LEAD_PR = re.compile(r"^\s*(?:【\s*(?:PR|ＰＲ|広告)\s*】|\[\s*(?:PR|ＰＲ|広告)\s*\]|[(（]\s*(?:PR|ＰＲ|広告)\s*[)）]|(?:PR|ＰＲ|広告)\s*[:：|｜]|[#＃](?:PR|ＰＲ|広告)(?![\w]))\s*", re.I)
# 本文の末尾に単独で付いた旧形式の表示（【PR】・(PR)・（広告）など）。先頭の1つにまとめるために外す。
# 文中の「Amazonのリンク（広告）を含みます」のような説明は本文なので残す（2026-12-21 レビュー）
_TRAIL_PR = re.compile(r"[ \t　]*(?:【\s*(?:PR|ＰＲ|広告)\s*】|[(（]\s*(?:PR|ＰＲ|広告)\s*[)）])[ \t　]*$", re.I)
# 末尾のタグ（#PR・#広告。全角の ＃・ＰＲ も）
_TAG_PR = r"[ \t　]*[#＃](?:PR|ＰＲ|広告)(?![\w])"
_URL_LINE = re.compile(r"^\s*(?:https?://|[A-Za-z0-9.-]+\.[A-Za-z]{2,}/)\S*\s*$", re.I)


def _split_body(text: str) -> tuple[list[str], list[str]]:
    """本文の行と、末尾の URL だけの行に分ける（URL の前の改行を保つため）。"""
    lines = text.split("\n")
    k = len(lines)
    while k > 0 and (_URL_LINE.match(lines[k - 1]) or not lines[k - 1].strip()):
        k -= 1
    return lines[:k], lines[k:]


def _has_trail_pr(text: str) -> bool:
    body, _ = _split_body(text.strip())
    return bool(body) and bool(_TRAIL_PR.search(body[-1]))


def strip_pr(text: str) -> str:
    """先頭の広告表示（新旧どちらも・重ね付けも）を外した本文。返信先の照合で、表示の違いを無視して本文だけを比べるのに使う。"""
    body = (text or "").strip()
    while True:
        stripped = _LEAD_PR.sub("", body, count=1)
        if stripped == body:
            return body
        body = stripped
# 案件・ブランドの名前（表記ゆれは _brand_key でそろえて比べる）。config の sns.value_pr_keywords に足して使う
_BRANDS = ("マイIP", "myip", "マイIPソフトイーサ", "ソフトイーサ", "セカイVPN", "インターリンク")


def pr_first(text: str, tags=("#PR", "#広告")) -> str:
    """広告であることを最初に分かるようにする：文中・文末の #PR / #広告 を外し、先頭に「【PR】」を付ける。
    （ステマ規制への対応。表示位置を本文の最後から先頭へ移すだけで、本文は変えない）
    先頭の「PR｜」「[PR]」「(PR)」「PR：」「【広告】」「#PR」などの旧形式・表記ゆれも「【PR】」1つにそろえる。"""
    # 先頭の表示（旧形式・表記ゆれ・重ね付け）を外す。すでに PR 表示で始まる文の末尾の #広告 なども外し、二重に出さない
    body = strip_pr(text)
    for t in tags:  # 内部のタグ（#PR・#広告）は従来どおり外す（全角の ＃・ＰＲ も）
        name = t.lstrip("#＃")
        pat = "(?:PR|ＰＲ)" if name.upper() == "PR" else re.escape(name)
        body = re.sub(r"[ \t　]*[#＃]" + pat + r"(?![\w])", "", body, flags=re.I)
    # 本文の最後の行の末尾に単独で付いた【PR】・(PR) などを外す。文中の（広告）などの説明と、URL の前の改行は変えない
    lines, urls = _split_body(body)
    while lines and _TRAIL_PR.search(lines[-1]):
        lines[-1] = _TRAIL_PR.sub("", lines[-1])
        while lines and not lines[-1].strip():
            lines.pop()
    body = "\n".join([ln.rstrip(" \t　") for ln in lines] + urls).strip()
    body = strip_pr(body)  # 外した結果、先頭にもう一つ表示が出てきた場合もまとめる
    return PR_LABEL + body


# URL の範囲は ASCII の文字だけ（「https://example.com。」の後に日本語が続いても、本文を URL に含めて少なく数えない）
_URL = re.compile(r"https?://[A-Za-z0-9\-._~:/?#\[\]@!$&'()*+,;=%]+", re.I)
# スキームのない URL（例：zaitaku-toolbox.com/articles/…、www.…）
_BARE = re.compile(r"(?<![\w@/.])(?:www\.)?(?:[a-z0-9-]+\.)+[a-z]{2,}(?=/)", re.I)
# 投稿に載せてよい URL の行き先：自サイト（config の site.url）と、既存の note の記事だけ。A8 などの広告URLは載せない
_NOTE_HOSTS = ("note.com",)


# マイIP（インターリンク）の名前。これを出す投稿は、自サイトの記事（/articles/）への案内だけにする（2026-12-21 広告主回答）
_MYIP = ("マイIP", "myip", "ソフトイーサ", "セカイVPN", "インターリンク")


def _links(text: str) -> list[tuple[str, str]]:
    """投稿の中の URL を (ホスト, パス) で返す。スキームのない URL も拾う。読み取れない URL は ("", "")（送らない扱い）。"""
    import unicodedata
    from urllib.parse import urlsplit
    t = unicodedata.normalize("NFKC", text)
    urls = _URL.findall(t)
    rest = _URL.sub(" ", t)
    for m in _BARE.finditer(rest):
        tail = re.match(r"[A-Za-z0-9\-._~:/?#@!$&'()*+,;=%]*", rest[m.end():]).group(0)
        urls.append("//" + m.group(0) + tail)
    out = []
    for u in urls:
        try:
            s = urlsplit(u)
            out.append(((s.hostname or "").lower(), s.path or "/"))
        except ValueError:
            out.append(("", ""))
    return out


def _hosts(text: str) -> list[str]:
    return [h for h, _ in _links(text)]


def url_ok(text: str, cfg: dict | None = None) -> bool:
    """投稿の URL がすべて自サイトか note の記事か。ほかの行き先（広告URL・外部サイト・中継ページ /go/・読み取れない URL）
    があれば False。マイIPの名前を出す投稿は、自サイトの記事（/articles/）への案内だけを認める（note も不可）。"""
    from urllib.parse import urlsplit
    cfg = cfg if cfg is not None else load_config()
    try:
        site = (urlsplit((cfg.get("site") or {}).get("url", "")).hostname or "").lower()
    except ValueError:
        return False
    sites = {h for h in (site, "www." + site) if h}
    myip = any(_brand_key(w) in _brand_key(text) for w in _MYIP)
    for host, path in _links(text):
        if not host:
            return False
        if host in sites:
            if path.startswith("/go/") or path.startswith("/go?") or path == "/go":
                return False
            if myip and not path.startswith("/articles/"):
                return False
        elif host in _NOTE_HOSTS and not myip:
            continue
        else:
            return False
    return True


def _brand_key(s: str) -> str:
    import unicodedata
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", s)).lower()


def needs_pr(text: str, cfg: dict | None = None) -> bool:
    """広告の表示が要る投稿か：URL（自サイトの記事への誘導も広告として扱う）を含む、または案件・サービスの名前を出す。"""
    import unicodedata
    if re.search(r"https?://|www\.", unicodedata.normalize("NFKC", text), flags=re.I) or _hosts(text):
        return True
    cfg = cfg if cfg is not None else load_config()
    words = list(_BRANDS) + list((cfg.get("sns") or {}).get("value_pr_keywords") or [])
    key = _brand_key(text)
    return any(_brand_key(w) in key for w in words if w)


def ready_text(text: str, cfg: dict | None = None) -> str | None:
    """送る直前の最終確認。自サイト・note 以外の URL があれば送らない（None）。広告の表示が要るなら先頭を「【PR】」にし、
    280字相当を超えるものは送らない（None）。
    長すぎるときに PR 表示を外して送ることはしない。"""
    t = text.strip()
    if not url_ok(t, cfg):
        return None
    if needs_pr(t, cfg) or _LEAD_PR.match(t) or _has_trail_pr(t) or re.search(r"[#＃](?:PR|ＰＲ|広告)(?![\w])", t, flags=re.I):
        t = pr_first(t)  # 広告の表示が要る投稿と、すでに PR の表示がある投稿は、先頭の「【PR】」1つにそろえる
    if _x_len(t) > 280:
        return None
    return t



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


def _expired(slug: str, text: str, cfg: dict, day: str) -> bool:
    """時期が過ぎて、いま出すと誤りや場違いになる告知文か（day は日本時間の YYYY-MM-DD）。
    - season_boost.stale_words（「年末」など）：stale_after の翌日から
    - expire_rules：words のどれかを含む文は from の日から。slug があれば、その記事の文だけ
    案の番号ではなく言葉で判定する（文面の補充で番号と中身がずれても効くように。2026-12-25）"""
    sb = cfg["sns"].get("season_boost") or {}
    if sb.get("stale_after") and day > str(sb["stale_after"]) and any(w in text for w in sb.get("stale_words", [])):
        return True
    return any(day >= str(r["from"]) and r.get("slug", slug) == slug and any(w in text for w in r["words"])
               for r in cfg["sns"].get("expire_rules") or [])


def _first(sns: dict, n: int, day: str) -> bool:
    """期間を決めて先に出す告知か（content/sns/<slug>.json の first_from〜first_to。日本時間、両端を含む）。
    first_count があれば、投稿済みがその本数に届くまで。残りはふだんの順番に戻る（同じ記事ばかり続けない。2026-12-26）"""
    a, b = sns.get("first_from"), sns.get("first_to")
    return bool(a and b) and str(a) <= day <= str(b) and n < int(sns.get("first_count", len(sns.get("x_posts", []))))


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
            items.append({"n": n, "created": str(sns.get("created", "")), "slug": slug, "posts": posts, "url": sns.get("url"),
                          "first": _first(sns, n, day)})
    items.sort(key=lambda x: x["created"], reverse=True)  # 新しい記事を先に
    items.sort(key=lambda x: x["n"])                      # 投稿回数が少ない記事を優先（安定ソート）
    sb = cfg["sns"].get("season_boost") or {}
    if sb and str(sb.get("from", "")) <= day <= str(sb.get("to", "")):  # 季節の記事を期間中だけ先に出す（2026-12-09 試行）
        boost = set(sb.get("slugs", []))
        items.sort(key=lambda x: x["slug"] not in boost)
    items.sort(key=lambda x: not x["first"])  # 仕事始め・申し出の期限など、時期が決まっている告知はその期間だけ最優先（2026-12-26）

    queue = []
    # value_every 投稿に1回は、案件名を出さない役立つ投稿にする（宣伝ばかりにならないように。リンクはサイトのトップだけ）
    every = max(1, int(cfg["sns"].get("value_every", VALUE_EVERY)))
    # 期限切れで飛ばした文（state["skipped"]）は posts の番号を進めるだけで投稿していないため、実際の投稿数から除く（2026-12-25）
    total = sum(state["posts"].values()) - len(state.get("skipped", [])) + state.get("value_posted", 0)
    # 予定日の来た動画付きの告知を、他の投稿より先に1件出す（失敗したら文字だけの投稿に戻る。2026-12-10）
    if live and can_post():
        nv = _video_post(cfg)
        if nv:
            i, p = nv
            text = ready_text(pr_first(p["text"]) + "\n" + (f"{base}/articles/{p['slug']}.html?utm_source=x&utm_medium=social"
                                                            f"&utm_campaign={p['slug']}&utm_content=video{i + 1}"), cfg)
            try:
                if text is None:
                    raise ValueError("長すぎるため送りません")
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
        # 扱う（A8の案内）ため、先頭に「【PR】」を付ける。sns.value_link: false で元のリンクなしに戻せる
        if cfg["sns"].get("value_link", True):
            linked = ready_text(pr_first(text) + "\n" + f"{base}/?utm_source=x&utm_medium=social&utm_campaign=value&utm_content=v{i + 1}", cfg)
            if linked:
                text = linked
        # リンクなしでも、回線・サービスの名前を出す投稿（値上げ・乗り換えの話）は宣伝と受け取られうるので「【PR】」を付ける（2026-12-14）。
        # 名前の表記ゆれ（全角・空白・大文字小文字）もそろえて判定し、リンクを付けられず長いときもPR表示を外さない（2026-12-21）
        text = ready_text(text, cfg) or ""
    if vp and not text:
        print(f"[販売] 役立つ投稿 #{i + 1} は「【PR】」を付けると280字相当を超えるため、送りません")
        vp = None
    if vp:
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
    # 時期が過ぎた投稿文は出さずに飛ばす。投稿済みと同じ扱いで先へ進め、飛ばした分は state["skipped"] に残す（2026-12-10）
    for it in items:
        while it["n"] < len(it["posts"]) and _expired(it["slug"], it["posts"][it["n"]], cfg, day):
            if live:
                state.setdefault("skipped", []).append([it["slug"], it["n"], day])
                state["posts"][it["slug"]] = it["n"] + 1
            print(f"[販売] 時期が過ぎたため飛ばす: {it['slug']} v{it['n'] + 1}")
            it["n"] += 1
    items = [it for it in items if it["n"] < len(it["posts"])]
    for it in items:
        n, slug = it["n"], it["slug"]
        # サイトの記事はUTM付きのURL。note など外部の記事は JSON の "url" をそのまま使う（2026-12-10）
        url = it.get("url") or f"{base}/articles/{slug}.html?utm_source=x&utm_medium=social&utm_campaign={slug}&utm_content=v{n + 1}"
        text = ready_text(pr_first(it["posts"][n]) + "\n" + url, cfg)
        if text is None:
            print(f"::warning::{slug} v{n + 1} は280字相当を超えるか、載せられない URL を含むため送りません（文面を直す）")
            continue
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
