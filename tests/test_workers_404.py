"""Cloudflare Workers の404ページの設定（2026-12-28）。"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_workers_return_the_404_page():
    text = (ROOT / "wrangler.jsonc").read_text(encoding="utf-8")
    cfg = json.loads(re.sub(r"^\s*//.*$", "", text, flags=re.M))
    assert cfg["assets"] == {"not_found_handling": "404-page"}  # 公開フォルダは公開コマンドで渡す
    assert "name" not in cfg and "main" not in cfg and "routes" not in cfg
    assert "pages_build_output_dir" not in cfg                   # Cloudflare Pages（jikka）はこのファイルを使わない
