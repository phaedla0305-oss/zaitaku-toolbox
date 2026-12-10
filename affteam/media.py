"""Google Cloud（Vertex AI）で画像・動画・文章を作る（2026-12-10 導入）。

無料トライアルのクレジット（2027-03-11 まで）を X・note・記事のクリック増に使う。
- 文章：Gemini（gemini-3.5-flash）… X投稿文の別案・改稿の第2案・チェックの別の目
- 画像：Gemini の画像生成（gemini-nano-banana-2.1）… note見出し・記事アイキャッチ・X画像
- 動画：Veo（veo-3.1-fast-generate-001、us-central1 のみ）… X用の縦型ショート

認証は ADC（Actions では Workload Identity で affteam-media サービスアカウント。鍵ファイルは使わない）。
決まり：体験談・効果の捏造、実在の人物・商品ロゴの再現、画像内の文字は入れない（文字は投稿文側で書く）。
生成物は output/media/（Git 管理外）に置き、人の確認を通してから使う。費用の目安は data/media/log.csv に残す。

2026-12-10 時点：無料トライアルでは Gemini の文章・画像モデルが 403（"Access requires an eligible paid billing account"）で使えない。
Veo は使える。画像は Veo の動画からコマを切り出して作る（frames）。アップグレードするかは運営者の判断
"""
from __future__ import annotations

import csv
import datetime as dt
import os
import time
from pathlib import Path

from .config import is_dry_run
from .llm import _count_call, guard

PROJECT = os.getenv("GOOGLE_CLOUD_PROJECT", "affiliate-team")
TEXT_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash")
IMAGE_MODEL = os.getenv("GEMINI_IMAGE_MODEL", "gemini-nano-banana-2.1")
VIDEO_MODEL = os.getenv("VEO_MODEL", "veo-3.1-fast-generate-001")
OUT_DIR = Path("output/media")
LOG = Path("data/media/log.csv")

# 料金の目安（USD）。公式の料金ページ（2026-12-10 確認）の値。変わったら直す
PRICE = {
    "text_in_per_m": 1.50, "text_out_per_m": 9.00,          # gemini-3.5-flash（Global）
    "image_1k": 30.00 * 1120 / 1_000_000,                   # 画像出力 $30/1M トークン × 1K=1120 トークン
    "video_per_sec": {("720p", True): 0.10, ("1080p", True): 0.12, ("720p", False): 0.08, ("1080p", False): 0.10},
}
# 画像・動画のプロンプトに必ず足す決まり
RULES = "No text, letters, logos or brand names. No real people or celebrities. Do not depict results, testimonials or before/after claims."


_CLIENTS: dict = {}


def _client(location: str):
    # 使い捨てにすると直後に接続が閉じられるため、場所ごとに1つを使い回す
    if location not in _CLIENTS:
        from google import genai
        _CLIENTS[location] = genai.Client(vertexai=True, project=PROJECT, location=location)
    return _CLIENTS[location]


def _log(kind: str, model: str, usd: float, out: str, note: str) -> None:
    LOG.parent.mkdir(parents=True, exist_ok=True)
    new = not LOG.exists()
    with LOG.open("a", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["date", "kind", "model", "usd_estimate", "output", "note"])
        w.writerow([dt.date.today().isoformat(), kind, model, f"{usd:.4f}", out, note])
    print(f"[Vertex] {kind} 費用の目安 ${usd:.4f}（{model}）")


def text(system: str, prompt: str, *, stub: str = "") -> str:
    guard(system, prompt)
    if is_dry_run():
        return stub
    from google.genai import types as t
    _count_call("Gemini")
    r = _client("global").models.generate_content(
        model=TEXT_MODEL, contents=prompt, config=t.GenerateContentConfig(system_instruction=system))
    u = r.usage_metadata
    usd = (u.prompt_token_count or 0) / 1e6 * PRICE["text_in_per_m"] + (u.candidates_token_count or 0) / 1e6 * PRICE["text_out_per_m"]
    _log("text", TEXT_MODEL, usd, "", prompt[:40].replace("\n", " "))
    return r.text or ""


def image(prompt: str, name: str, *, aspect: str = "16:9", n: int = 1) -> list[Path]:
    guard(prompt)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    if is_dry_run():
        print(f"[Vertex] 画像（ドライラン）: {name} ×{n}")
        return []
    from google.genai import types as t
    paths = []
    for i in range(n):
        _count_call("Gemini画像")
        r = _client("global").models.generate_content(
            model=IMAGE_MODEL, contents=f"{prompt}\n{RULES}",
            config=t.GenerateContentConfig(response_modalities=["IMAGE"], image_config=t.ImageConfig(aspect_ratio=aspect, image_size="1K")))
        for p in r.candidates[0].content.parts:
            if p.inline_data:
                path = OUT_DIR / f"{name}-{i + 1}.png"
                path.write_bytes(p.inline_data.data)
                paths.append(path)
                _log("image", IMAGE_MODEL, PRICE["image_1k"], str(path), prompt[:40])
                break
    return paths


def video(prompt: str, name: str, *, seconds: int = 8, aspect: str = "9:16", resolution: str = "720p", audio: bool = True) -> Path | None:
    guard(prompt)
    if seconds not in (4, 6, 8):
        raise ValueError("Veo の長さは 4・6・8 秒のどれか")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    if is_dry_run():
        print(f"[Vertex] 動画（ドライラン）: {name} {seconds}秒")
        return None
    from google.genai import types as t
    _count_call("Veo")
    c = _client("us-central1")
    op = c.models.generate_videos(
        model=VIDEO_MODEL, source=t.GenerateVideosSource(prompt=f"{prompt}\n{RULES}"),
        config=t.GenerateVideosConfig(aspect_ratio=aspect, duration_seconds=seconds, resolution=resolution,
                                      generate_audio=audio, number_of_videos=1))
    for _ in range(60):  # 最大10分待つ
        if op.done:
            break
        time.sleep(10)
        op = c.operations.get(op)
    if not op.done or op.error or not op.response or not op.response.generated_videos:
        raise RuntimeError(f"動画を作れませんでした: {getattr(op, 'error', None) or 'タイムアウトまたは安全フィルタ'}")
    v = op.response.generated_videos[0].video
    path = OUT_DIR / f"{name}.mp4"
    path.write_bytes(v.video_bytes)
    _log("video", VIDEO_MODEL, PRICE["video_per_sec"].get((resolution, audio), 0.12) * seconds, str(path), prompt[:40])
    return path


def frames(video_path: Path, at: tuple[float, ...] = (1.0, 4.0, 7.0)) -> list[Path]:
    """動画から静止画を切り出す（無料トライアルで画像モデルが使えない間の画像の作り方）。費用はかからない。"""
    import subprocess
    import imageio_ffmpeg
    exe = imageio_ffmpeg.get_ffmpeg_exe()
    out = []
    for sec in at:
        p = video_path.with_name(f"{video_path.stem}-{sec:g}s.png")
        subprocess.run([exe, "-loglevel", "error", "-y", "-ss", str(sec), "-i", str(video_path), "-frames:v", "1", str(p)], check=True)
        out.append(p)
    print(f"[Vertex] 静止画 {len(out)} 枚: {', '.join(x.name for x in out)}")
    return out
