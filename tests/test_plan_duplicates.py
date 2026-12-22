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


def test_non_object_json_keeps_issue_title():
    values = [[], None, "文字列", 123, False]
    issues = [(f"[企画] 題名{i}", f"```json\n{json.dumps(value)}\n```") for i, value in enumerate(values)]
    with mock.patch.object(gh, "open_issues", return_value=issues):
        assert research._in_progress() == [
            {"title": f"題名{i}", "keyword": "", "status": "制作中・公開待ち"} for i in range(len(values))]


def test_non_string_fields_use_safe_fallbacks():
    issues = [
        ("[企画] 代替", issue([], ["不正"], {"key": 1})[1]),
        ("[企画] 空白", issue({}, "  ", None)[1]),
        ("[企画] 別の題名", issue(None, " 正常 ", 123)[1]),
        ("[企画] 予備", issue(5, True, " 有効な語 ")[1]),
    ]
    with mock.patch.object(gh, "open_issues", return_value=issues):
        assert [(p["title"], p["keyword"]) for p in research._in_progress()] == [
            ("代替", ""), ("空白", ""), ("正常", ""), ("予備", "有効な語")]


def test_gh_handles_unexpected_output():
    for value in ["", "not json", "null", "{}"]:
        with mock.patch.object(gh, "_run", return_value=value):
            assert gh.open_issues("kikaku") == []
    rows = [None, {"title": 123}, {"title": "残す", "body": []}, {"title": "正常", "body": "本文"}]
    with mock.patch.object(gh, "_run", return_value=json.dumps(rows)) as run:
        assert gh.open_issues("kikaku") == [("残す", ""), ("正常", "本文")]
        run.assert_called_once_with(["issue", "list", "--state", "open", "--label", "kikaku",
                                     "--limit", "100", "--json", "title,body"])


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


def test_research_prompt_receives_waiting_plan():
    with mock.patch.object(gh, "open_issues", return_value=[issue("not-published-yet", "調査に含める題名", "k")]), \
            mock.patch.object(research, "claude", return_value="{}") as ask, \
            mock.patch.object(research, "write_json"), mock.patch.object(research, "write_text"):
        research.run()
    assert "調査に含める題名" in ask.call_args.args[1]


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
