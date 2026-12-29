"""全サイトの企画・記事・書き直しと公開前の見出し確認。"""
import json

import pytest

from affteam import compliance, config


@pytest.mark.parametrize("name", ["brainstorm", "plan", "article", "rewrite", "fix", "review"])
def test_reader_guidance_is_rendered_once(name):
    guide = (config.PROMPTS / "reader_guidance.md").read_text(encoding="utf-8").strip()
    prompt = config.render(name)
    assert prompt.count(guide) == 1
    assert "{{reader_guidance}}" not in prompt
    assert "WRT-028" in guide and "「！」" in guide


def test_reader_guidance_for_site_override(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "SITE_ROOT", tmp_path)
    (tmp_path / "prompts").mkdir()
    (tmp_path / "prompts/article.md").write_text("個別の指示 {{plan}}", encoding="utf-8")
    prompt = config.render("article", plan="光回線")
    assert "WRT-028" in prompt and "個別の指示 光回線" in prompt


def test_heading_punctuation_only_looks_at_visible_headings():
    body = """## [まず、確認](url) {#以前のid}

### 次はここ！ {#以前、ここ}

本文の、読点

```md
## 例、例
```

#### [参考資料](https://example.com/資料、一覧)

手順、例
--------

<h6>何を、<em>選ぶ？</em></h6>
"""
    notes = compliance.heading_notes("回線、変える？", body)
    assert len(notes) == 4
    for label, note in zip(["回線、変える？", "まず、確認", "手順、例", "何を、選ぶ？"], notes):
        assert label in note
    assert not compliance.heading_notes("ここに注目！", "## 契約前の確認事項")


def test_heading_notes_are_separate_from_publication_and_fix(tmp_path, monkeypatch):
    monkeypatch.setattr(compliance, "ARTICLES_DIR", tmp_path)
    monkeypatch.setattr(compliance, "REPORTS_DIR", tmp_path)
    monkeypatch.setattr(compliance, "check_article", lambda *args: [])
    monkeypatch.setattr(compliance.sns_sync, "listing", lambda slug: [])
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(tmp_path / "summary.md"))
    (tmp_path / "example.md").write_text("---\ntitle: 新居、どこから？\n---\n本文", encoding="utf-8")
    assert compliance.run(["example"], use_ai=False) == 0
    report = tmp_path / "compliance"
    for f in (report / "example.md", tmp_path / "summary.md"):
        assert "新居、どこから？" in f.read_text(encoding="utf-8")
    assert json.loads((report / "example.json").read_text(encoding="utf-8")) == []
    assert not compliance.fix("example")
