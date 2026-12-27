"""配信候補の計測用パラメータ（2026-12-28）。"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_every_unposted_external_url_has_utm():
    """JSON に url を直接書いた告知（note など）で、まだ出していない文が残るものは、X からの流入と分かる印を付ける。"""
    posted = json.loads((ROOT / "data/sns_posted.json").read_text(encoding="utf-8")).get("posts", {})
    for p in sorted((ROOT / "content/sns").glob("*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        if not d.get("url") or posted.get(d.get("slug", p.stem), 0) >= len(d.get("x_posts", [])):
            continue
        assert "utm_source=x" in d["url"] and "utm_medium=social" in d["url"], p.name
