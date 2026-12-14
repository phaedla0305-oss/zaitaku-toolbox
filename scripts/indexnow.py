"""IndexNow で、4サイトの新しい・更新したページを Bing などに知らせる（2026-12-14）。

公開中の sitemap.xml を読み、lastmod が直近 N 日（既定2日）のURLだけを送る。
送るのは公開ページのURLだけ。鍵は公開値（各サイト直下の <鍵>.txt と同じ）で、秘密ではない。
使い方: python scripts/indexnow.py [--days 2] [--dry-run]
"""
import argparse, datetime as dt, json, re, sys, urllib.error, urllib.request

KEY = "de96a02fb066e9435f27d1faa52e7243"  # affteam/build.py の INDEXNOW_KEY と同じ値
SITES = ["https://zaitaku-toolbox.com", "https://hanareta-jikka.com", "https://hataraki-shikaku.com", "https://hitori-soumu.com"]
ENDPOINT = "https://api.indexnow.org/indexnow"
UA = {"User-Agent": "affteam-indexnow/1.0"}


def get(url: str) -> str:
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        return r.read().decode("utf-8")


def recent_urls(site: str, days: int) -> list[str]:
    xml = get(f"{site}/sitemap.xml")
    since = (dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date() - dt.timedelta(days=days)).isoformat()
    out = []
    for loc, mod in re.findall(r"<url><loc>([^<]+)</loc>(?:<lastmod>([^<]+)</lastmod>)?", xml):
        if loc.startswith(site) and (mod or "")[:10] >= since:
            out.append(loc)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=2)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    failed = 0
    for site in SITES:
        host = site.split("//", 1)[1]
        try:
            try:
                published = get(f"{site}/{KEY}.txt").strip() == KEY
            except urllib.error.HTTPError:
                published = False
            if not published:
                print(f"[IndexNow] {host}: 鍵ファイルが公開されていないので送らない（次のデプロイ後に送る）")
                continue
            urls = recent_urls(site, a.days)
        except Exception as e:  # サイト1つの失敗で全体を止めない
            print(f"[IndexNow] {host}: 読めなかった {e}")
            failed += 1
            continue
        if not urls:
            print(f"[IndexNow] {host}: 直近{a.days}日の更新なし")
            continue
        body = json.dumps({"host": host, "key": KEY, "keyLocation": f"{site}/{KEY}.txt", "urlList": urls[:10000]}).encode()
        if a.dry_run:
            print(f"[IndexNow] {host}: {len(urls)}件（dry-run、送らない）")
            continue
        req = urllib.request.Request(ENDPOINT, data=body, headers={**UA, "Content-Type": "application/json; charset=utf-8"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                print(f"[IndexNow] {host}: {len(urls)}件 送信 → HTTP {r.status}")
        except urllib.error.HTTPError as e:
            print(f"[IndexNow] {host}: HTTP {e.code} {e.read()[:200]!r}")
            failed += 1
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
