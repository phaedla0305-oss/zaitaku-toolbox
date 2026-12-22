"""企画の重複防止（公開待ちの企画を一覧に入れる）の検査。
python tests/test_plan_duplicates.py でも pytest でも動く。GitHub・API には接続しない（gh の応答は偽物）。"""
import json
import subprocess
import sys
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from affteam import gh, plan, research  # noqa: E402


def issue(slug, title, keyword):
    data = json.dumps({"slug": slug, "title": title, "keyword": keyword}, ensure_ascii=False)
    return (f"[企画] {title}", f"## 企画書\n\n```json\n{data}\n```\n")


def test_waiting_plan_is_listed():
    with mock.patch.object(gh, "open_issues", return_value=[issue("not-published-yet", "夫婦の同時会議", "夫婦 会議")]):
        assert research._in_progress() == [{"title": "夫婦の同時会議", "keyword": "夫婦 会議", "status": "制作中・公開待ち"}]


def test_published_plan_is_skipped():
    slug = next(research.ARTICLES_DIR.glob("*.md")).stem
    with mock.patch.object(gh, "open_issues", return_value=[issue(slug, "公開済み", "k")]):
        assert research._in_progress() == []


def test_broken_or_missing_json_keeps_title():
    with mock.patch.object(gh, "open_issues", return_value=[("[企画] 題名だけ", "本文"), ("[企画] 壊れた", "```json\n{x\n```")]):
        assert [p["title"] for p in research._in_progress()] == ["題名だけ", "壊れた"]


def test_gh_failure_does_not_stop():
    err = subprocess.CalledProcessError(1, "gh", stderr="error")
    with mock.patch.object(gh, "_run", side_effect=err):
        assert gh.open_issues("kikaku") == []


def test_plan_prompt_receives_waiting_plan():
    """企画のプロンプト（Claude に渡す文）に、公開待ちの企画が入る。"""
    seen = []

    def fake_claude(system, prompt, **kw):
        seen.append(prompt)
        return "[]"

    with mock.patch.object(gh, "open_issues", return_value=[issue("not-published-yet", "公開待ちの企画の題名", "k")]), \
            mock.patch.object(plan, "chatgpt", return_value="[]"), mock.patch.object(plan, "claude", side_effect=fake_claude):
        plan.run()
    assert "公開待ちの企画の題名" in seen[0]


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
