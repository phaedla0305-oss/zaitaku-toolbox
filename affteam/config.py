"""設定ファイル・プロンプト・パスの共通処理。"""
from __future__ import annotations

import datetime as _dt
import json
import os
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
PROMPTS = ROOT / "prompts"

# 複数サイト（2026-12-13 運営者決定の4サイト運営）。環境変数 AFF_SITE でサイトを選ぶ。
# 未指定・"zaitaku" は在宅ワーク道具箱（これまでどおりリポジトリ直下の config.yaml・content/・data/・reports/・_site/）。
# それ以外は properties/<id>/ の下に同じ構成（config.yaml・content/・data/・reports/・_site/、任意で prompts/）を置く
DEFAULT_SITE = "zaitaku"
SITE_ID = (os.getenv("AFF_SITE") or "").strip() or DEFAULT_SITE
if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,40}", SITE_ID):
    raise SystemExit(f"AFF_SITE が不正です: {SITE_ID!r}（英小文字・数字・ハイフン）")
SITE_ROOT = ROOT if SITE_ID == DEFAULT_SITE else ROOT / "properties" / SITE_ID
if not (SITE_ROOT / "config.yaml").exists():
    raise SystemExit(f"サイト {SITE_ID} の設定がありません: {SITE_ROOT / 'config.yaml'}")
DATA_DIR = SITE_ROOT / "data"
PLANS_DIR = DATA_DIR / "plans"
ARTICLES_DIR = SITE_ROOT / "content" / "articles"
SNS_DIR = SITE_ROOT / "content" / "sns"
REPORTS_DIR = SITE_ROOT / "reports"
METRICS_DIR = DATA_DIR / "metrics"
PRIVATE_DIR = SITE_ROOT / ".private"  # コミットしない（.gitignore）。計測の数字の詳細
SITE_DIR = SITE_ROOT / "_site"


def load_config() -> dict:
    with open(SITE_ROOT / "config.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


def is_dry_run() -> bool:
    return os.getenv("AFF_DRY_RUN") == "1"


def today() -> str:
    """日本時間の今日。実行環境（GitHub Actions は UTC）の時計にはよらない（2026-12-28）。"""
    return (_dt.datetime.now(_dt.timezone.utc) + _dt.timedelta(hours=9)).date().isoformat()


def render(name: str, **values) -> str:
    """prompts/<name>.md を読み、{{key}} を値で置き換える。"""
    own = SITE_ROOT / "prompts" / f"{name}.md"  # サイト専用のプロンプトがあれば優先する
    text = (own if own.exists() else PROMPTS / f"{name}.md").read_text(encoding="utf-8")
    # サイト固有の企画・執筆用テンプレートでも同じ編集基準を使う。
    if name in {"brainstorm", "plan", "article", "rewrite", "review", "fix"}:
        guide = (PROMPTS / "reader_guidance.md").read_text(encoding="utf-8").strip()
        if "{{reader_guidance}}" in text:
            text = text.replace("{{reader_guidance}}", guide)
        else:
            text = guide + "\n\n" + text
    for key, val in values.items():
        if not isinstance(val, str):
            val = json.dumps(val, ensure_ascii=False, indent=2)
        text = text.replace("{{" + key + "}}", val)
    return text


def program_by_id(cfg: dict, pid: str) -> dict | None:
    return next((p for p in cfg.get("programs", []) if p["id"] == pid), None)


def slugify(s: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9-]+", "-", s.lower()).strip("-")
    return s or "article"


def write_text(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def write_json(path: Path, data) -> Path:
    return write_text(path, json.dumps(data, ensure_ascii=False, indent=2))


def parse_front_matter(md: str) -> tuple[dict, str]:
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n(.*)$", md, re.S)
    if not m:
        return {}, md
    return yaml.safe_load(m.group(1)) or {}, m.group(2)
