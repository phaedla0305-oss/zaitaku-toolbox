"""サイトごとの見た目（2026-12-28 の全面刷新）。config.yaml の site.design.skin で選ぶ。
骨格・ロゴ・挿絵・ナビ・組版は skin ごとに別のファイルに持ち、共通の部品だけを core.py に置く。"""
from __future__ import annotations

from importlib import import_module

SKINS = ("zaitaku", "jikka", "shikaku", "soumu")


def load(name: str):
    """(見た目のモジュール, 挿絵のモジュール)"""
    if name not in SKINS:
        raise SystemExit(f"site.design.skin が不正です: {name!r}（{'・'.join(SKINS)} のどれか）")
    return import_module(f".{name}", __name__), import_module(f".art_{name}", __name__)
