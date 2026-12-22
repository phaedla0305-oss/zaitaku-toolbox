"""伸びた「役立つ投稿」に、記事リンク付きのリプライを自動で付ける（2026-12-09 運営者決定の試行）。

- 役立つ投稿（data/sns_value_posts.json、リンク・案件名なし）は広告ではない。表示が伸びたものにだけ、
  関連する記事への案内をリプライで1回付ける。リプライは広告（記事に提携広告がある）なので、先頭に「【PR】」を付ける
  （消費者庁 ステマQ&A Q14 が問題にするのは「広告の本文に表記がなく、リプライにだけ書く」場合で、これには当たらない）
- 1日（日本時間）1回だけ確認し、リプライは1日1件まで。同じ投稿には1回だけ。投稿しない時間帯（0〜7時）は確認しない
- 費用（docs.x.com の料金表、2026-12-09確認）：自分の投稿の読み取り（GET /2/users/{id}/tweets）は1件 $0.001、
  URL付きの投稿は1件 $0.200。1日の上限は 読み取り20件＋リプライ1件 ≒ $0.22
- 記録：data/x_self_replies.json（手作業で付けたものと同じ形）
"""
from __future__ import annotations

import datetime as _d
import json
import os
import re

from .config import ARTICLES_DIR, DATA_DIR, load_config

VALUE = DATA_DIR / "sns_value_posts.json"
LOG = DATA_DIR / "x_self_replies.json"
KEYS = ("X_API_KEY", "X_API_SECRET", "X_ACCESS_TOKEN", "X_ACCESS_SECRET")


def _jst_now() -> _d.datetime:
    return _d.datetime.now(_d.timezone.utc) + _d.timedelta(hours=9)


def _norm(text: str) -> str:
    """X の投稿と役立つ投稿の原稿を照合するキー。先頭の広告表示（【PR】・PR｜ など）は外して本文だけで比べる（2026-12-21）。"""
    from .sns import strip_pr
    return re.sub(r"\s+", "", strip_pr(text))[:40]


def reply_text(slug: str, base: str, title: str) -> str:
    url = (f"{base}/articles/{slug}.html?utm_source=x&utm_medium=social"
           f"&utm_campaign={slug}&utm_content=reply")
    from .sns import PR_LABEL
    return f"{PR_LABEL}詳しい確かめ方は、記事「{title}」にまとめています。\n{url}"


def pick(tweets: list[dict], values: list[dict], replied: set[str], now: _d.datetime,
         min_impressions: int, days: int) -> tuple[dict, dict] | None:
    """リプライする投稿を1件選ぶ（表示回数が多い順）。tweets は {id, text, created_at(datetime), impressions}。"""
    by_text: dict[str, dict] = {}
    clash: set[str] = set()
    for v in values:
        if not (v.get("slug") and v.get("text")):
            continue
        k = _norm(v["text"])
        if k in by_text and by_text[k]["slug"] != v["slug"]:
            clash.add(k)  # 本文の先頭が同じで別の記事に当たる原稿は、どちらか決められないので返信しない
        by_text.setdefault(k, v)
    for k in clash:
        by_text.pop(k, None)
    cands = []
    for t in tweets:
        v = by_text.get(_norm(t["text"]))
        if not v or t["id"] in replied or t["impressions"] < min_impressions:
            continue
        if now - t["created_at"] > _d.timedelta(days=days):
            continue
        cands.append((t["impressions"], t, v))
    if not cands:
        return None
    cands.sort(key=lambda x: -x[0])
    return cands[0][1], cands[0][2]


def run() -> int:
    from .config import is_dry_run, parse_front_matter

    cfg = load_config()
    sns = cfg["sns"]
    min_imp = int(sns.get("reply_min_impressions", 1000))
    days = int(sns.get("reply_within_days", 3))
    live = (sns.get("live") or os.getenv("SNS_LIVE") == "1") and not is_dry_run()
    if not live or not all(os.getenv(k) for k in KEYS):
        print("[リプライ] 実投稿モードでない（または X の API キーが未登録）ため、確認しません")
        return 0

    now_jst = _jst_now()
    # 投稿と同じ「投稿しない時間帯」（config の sns.quiet_hours_jst、既定 0〜7時）は、X の API を読まず、
    # その日の1回（last_check）も使わない。定期実行が深夜・早朝にずれ込んでも、返信の確認は7時以降の実行に回る（2026-12-22）
    q0, q1 = (int(x) for x in sns.get("quiet_hours_jst", [0, 7]))
    if q0 <= now_jst.hour < q1:
        print(f"[リプライ] 日本時間 {now_jst.hour} 時は投稿しない時間帯（{q0}〜{q1}時）のため、確認しません")
        return 0

    log = json.loads(LOG.read_text(encoding="utf-8")) if LOG.exists() else {"replies": []}
    today = now_jst.date().isoformat()
    if log.get("last_check") == today:
        print("[リプライ] 今日はもう確認済みです（1日1回）")
        return 0
    log["last_check"] = today

    import tweepy

    client = tweepy.Client(consumer_key=os.environ["X_API_KEY"], consumer_secret=os.environ["X_API_SECRET"],
                           access_token=os.environ["X_ACCESS_TOKEN"], access_token_secret=os.environ["X_ACCESS_SECRET"])
    token = os.environ["X_ACCESS_TOKEN"]
    uid = token.split("-", 1)[0] if "-" in token and token.split("-", 1)[0].isdigit() else None
    if not uid:  # アクセストークンの先頭がユーザーIDでない場合だけ問い合わせる
        uid = str(client.get_me(user_auth=True).data.id)
    res = client.get_users_tweets(uid, max_results=20, exclude=["replies", "retweets"],
                                  tweet_fields=["public_metrics", "created_at"], user_auth=True)
    tweets = [{"id": str(t.id), "text": t.text, "created_at": t.created_at,
               "impressions": int((t.public_metrics or {}).get("impression_count", 0))} for t in (res.data or [])]
    values = json.loads(VALUE.read_text(encoding="utf-8")).get("posts", [])
    replied = {str(r.get("parent_id")) for r in log.get("replies", [])}
    hit = pick(tweets, values, replied, _d.datetime.now(_d.timezone.utc), min_imp, days)
    if not hit:
        print(f"[リプライ] {min_imp}表示を超えた役立つ投稿（{days}日以内・未リプライ）はありません")
        LOG.write_text(json.dumps(log, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return 0
    t, v = hit
    meta, _ = parse_front_matter((ARTICLES_DIR / f"{v['slug']}.md").read_text(encoding="utf-8"))
    base = cfg["site"]["url"].rstrip("/")
    from .sns import PR_LABEL, ready_text
    text = ready_text(reply_text(v["slug"], base, meta.get("title", v["slug"])), cfg)
    if not text or not text.startswith(PR_LABEL):
        print(f"[リプライ] 記事 {v['slug']} の案内が280字相当を超える、または「{PR_LABEL}」がないため送りません")
        LOG.write_text(json.dumps(log, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return 0
    r = client.create_tweet(text=text, in_reply_to_tweet_id=t["id"])
    print(f"[リプライ] {t['impressions']}表示の投稿 {t['id']} に記事 {v['slug']} を案内（id={r.data['id']}）")
    log.setdefault("replies", []).append({
        "parent_id": t["id"], "parent_posted": t["created_at"].astimezone(_d.timezone(_d.timedelta(hours=9))).date().isoformat(),
        "replied": today, "views_at_reply": t["impressions"], "slug": v["slug"], "pr": True,
        "reply_id": str(r.data["id"]), "by": "auto"})
    LOG.write_text(json.dumps(log, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0
