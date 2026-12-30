"""③ 法令・規約チェック: 機械チェック（NG表現・PR表記・リンク形式）＋ Claude によるレビュー。

critical が1件でもあれば終了コード1（CI を失敗させ、公開を止める）。
"""
from __future__ import annotations

import json
import os
import re

from . import sns_sync
from .config import ARTICLES_DIR, REPORTS_DIR, SNS_DIR, load_config, parse_front_matter, program_by_id, render, write_text
from .llm import SensitiveDataError, claude, extract_json


def _programs(cfg: dict, meta: dict, md: str):
    """記事が広告リンクを貼っている案件すべて（主な案件が先頭）。1つだけなら dict、複数なら list。"""
    main = meta.get("program_id", "")
    ids = [main] + [i for i in dict.fromkeys(re.findall(r"\[\[aff:([\w-]+)\|", md)) if i != main]
    found = [p for i in ids if (p := program_by_id(cfg, i))]
    return (found[0] if len(found) == 1 else found) if found else {}

STUB_REVIEW = json.dumps({"verdict": "pass", "issues": []})

# 出典として既定で認める公共・中立のドメイン（2026-12-15 ChatGPTとの会議で採用）。
# 末尾一致。サイトごとの追加は config の compliance.source_domains に書く
SOURCE_DOMAINS = (
    "go.jp", "lg.jp", "ac.jp", "ed.jp", "or.jp", "gr.jp", "metro.tokyo.jp",
    "microsoft.com", "google.com", "apple.com", "amazon.com", "cloudflare.com",
    "letsencrypt.org", "rfc-editor.org", "cabforum.org",
)
AFF_HOSTS = re.compile(r"(a8\.net|moshimo|valuecommerce|afb|accesstrade)")
# 都道府県・政令市などで lg.jp でないもの（www.pref.ibaraki.jp、www.city.sapporo.jp）
LOCAL_GOV = re.compile(r"(^|\.)(pref|city|town|vill)\.[a-z-]+\.jp$")
# X 文面の広告表示（内部のタグ #PR・#広告、先頭の【PR】、従来の PR｜・(PR)）
PR_IN_SNS = re.compile(r"#PR(?![A-Za-z])|#広告|【PR】|^\s*PR｜|[(（]\s*(?:PR|広告)\s*[)）]")
_LEAD_PR_DRAFT = re.compile(r"^\s*(?:【PR】|PR｜)")


def _domain_match(host: str, doms) -> bool:
    return any(host == d or host.endswith("." + d) for d in doms)


def external_domains(body: str) -> list[str]:
    """本文の外部リンク（markdownリンク・生URL・href）のドメイン。HTMLコメント内は除く。出てきた順・重複なし。"""
    from urllib.parse import urlsplit
    text = re.sub(r"<!--.*?-->", "", body, flags=re.S)
    hosts = []
    for m in re.finditer(r"https?://[^\s)<>\]\"'）」]+", text):
        host = (urlsplit(m.group(0)).hostname or "").lower()
        if host and host not in hosts:
            hosts.append(host)
    return hosts


def site_issues(cfg: dict) -> list[dict]:
    """サイトの設定の漏れ。広告案件があるのに提携先ドメインが空だと、直リンクのチェックが働かない（2026-12-15 shikaku）。"""
    if cfg.get("programs") and not cfg["compliance"].get("advertiser_domains"):
        return [{"severity": "critical", "quote": "advertiser_domains: []", "where": "サイトの設定",
                 "reason": "広告案件（programs）があるのに compliance.advertiser_domains が空。提携先の公式サイトへの直リンクを止められないため、各案件の広告主の公式ドメインを入れる"}]
    return []


def heading_notes(title: str, body: str) -> list[str]:
    """見出しの読点は人が要否を判断する。本文・コード例・リンク先・旧IDは対象外。"""
    import html

    import markdown

    rendered = markdown.markdown(body, extensions=["tables", "fenced_code", "attr_list"])
    labels = [title]
    for m in re.finditer(r"<h([1-6])\b[^>]*>(.*?)</h\1>", rendered, re.I | re.S):
        labels.append(html.unescape(re.sub(r"<[^>]*>", "", m.group(2))).strip())
    return [f"見出し「{label}」の読点は必要？ 助詞や語順で直せるか検討。正式名や引用は維持し「！」は適宜可。"
            for label in labels if "、" in label]


def check_article(slug: str, cfg: dict, use_ai: bool = True) -> list[dict]:
    md = (ARTICLES_DIR / f"{slug}.md").read_text(encoding="utf-8")
    meta, body = parse_front_matter(md)
    issues: list[dict] = []

    for rule in cfg["compliance"]["ng_patterns"]:
        for m in re.finditer(rule["pattern"], body):
            issues.append({"severity": rule["level"], "quote": m.group(0), "reason": rule["reason"], "where": "記事"})

    issues += site_issues(cfg)
    # 提携前のサイト（compliance.allow_no_program: true）は program_id: none の広告なし記事を認める（2026-12-13、新サイト3つの立ち上げ）
    no_ad = meta.get("program_id") == "none" and cfg["compliance"].get("allow_no_program")
    if no_ad and "[[aff:" in body:
        issues.append({"severity": "critical", "quote": "program_id: none", "reason": "広告なしの記事に広告リンクがある", "where": "front matter"})
    # 空欄・未定義は認めない（広告なしは none と書く。2026-12-15）
    if not str(meta.get("program_id") or "").strip():
        issues.append({"severity": "critical", "quote": repr(meta.get("program_id")), "reason": "program_id が空欄または未定義。案件IDを書く（広告なしの記事は none）", "where": "front matter"})
    elif not no_ad and not program_by_id(cfg, meta["program_id"]):
        issues.append({"severity": "critical", "quote": str(meta.get("program_id")), "reason": "config.yaml に無い案件ID", "where": "front matter"})
    if re.search(r"https?://\S*(a8\.net|moshimo|valuecommerce|afb|accesstrade)", body):
        issues.append({"severity": "critical", "quote": "生の広告URL", "reason": "広告リンクは [[aff:案件ID|文言]] 形式で書く（計測と rel=sponsored のため）", "where": "記事"})
    # 提携先の公式サイトへの直リンク（A8を通らない申込みになる。2026-12-10 追加）
    doms = cfg["compliance"].get("advertiser_domains", [])
    if doms:
        pat = re.compile(r"\]\((https?://(?:[\w-]+\.)*(?:" + "|".join(re.escape(d) for d in doms) + r")[^)\s]*)\)")
        for line in body.splitlines():
            for m in pat.finditer(line):
                is_source = line.lstrip().startswith("|") or "出典" in line
                # 出典も文字で書く（2026-12-14 運営者決定：「GMOとくとくBBの料金ページ（2026年12月14日確認）」のようにリンクなし）
                issues.append({"severity": cfg["compliance"].get("advertiser_link_level", "critical"), "quote": m.group(1)[:60],
                               "reason": ("出典としての提携先サイトへの直リンク。A8を通らない申込みになるため、出典はリンクなしの文字で書く（会社名・ページ名・確認日）" if is_source
                                          else "本文から提携先の公式サイトへの直リンク。A8を通らない申込みになり成果が付かない。文字だけにするか [[aff:案件ID|文言]] にする"),
                               "where": "記事"})
    # 外部リンクの分類（2026-12-15）。提携先・広告・自サイト・公共/中立の出典のどれでもないドメインは warn で知らせる
    from urllib.parse import urlsplit
    own = (urlsplit(cfg.get("site", {}).get("url", "")).hostname or "").removeprefix("www.")
    known = list(doms) + list(SOURCE_DOMAINS) + list(cfg["compliance"].get("source_domains", [])) + ([own] if own else [])
    for host in external_domains(body):
        if AFF_HOSTS.search(host) or LOCAL_GOV.search(host) or _domain_match(host, known):
            continue
        issues.append({"severity": "warn", "quote": host, "where": "記事",
                       "reason": f"未分類の外部リンク：{host}。提携先なら advertiser_domains、公共・中立の出典なら compliance.source_domains に入れる"})
    # 広告の章の注記（inline の案件＝文中にPRラベルが付くものだけの記事は不要）
    notice = cfg["compliance"].get("pr_notice")
    inline_ids = {p["id"] for p in cfg.get("programs", []) if p.get("inline")}
    ad_lines = [ln for ln in body.splitlines() if any(i not in inline_ids for i in re.findall(r"\[\[aff:([\w-]+)", ln))]
    labeled = all(re.search(r"（(広告|PR)）", ln) for ln in ad_lines)  # リンクごとに（広告）を付ける書き方も可（セカイVPN記事）
    if notice and ad_lines and notice not in body and not labeled:
        issues.append({"severity": "critical", "quote": notice[:20], "reason": "広告の章の冒頭の注記がない、または古い文言（config の compliance.pr_notice と同じ文にする）", "where": "記事"})
    if "[[aff:" not in body and not no_ad:
        issues.append({"severity": "warn", "quote": "", "reason": "広告リンクが1つもない", "where": "記事"})
    import datetime as _dt0
    _today = (_dt0.datetime.now(_dt0.timezone.utc) + _dt0.timedelta(hours=9)).date().isoformat()
    for m in re.finditer(r"<!--\s*要確認[:：]?(.*?)-->", body, re.S):
        issues.append({"severity": "warn", "quote": m.group(1).strip()[:40], "reason": "人による事実確認が必要", "where": "記事"})
        # 要確認には【期限 YYYY-MM-DD／確かめ方：…】を付けて追いかける（2026-12-14 運営者の指示。一覧は python -m affteam.youkakunin）
        due = re.search(r"【期限 (\d{4}-\d{2}-\d{2})", m.group(1))
        if not due:
            issues.append({"severity": "warn", "quote": m.group(1).strip()[:40], "reason": "要確認に期限がない。末尾に【期限 YYYY-MM-DD／確かめ方：…】を付ける", "where": "記事"})
        elif due.group(1) <= _today:
            issues.append({"severity": "warn", "quote": m.group(1).strip()[:40], "reason": f"要確認の期限（{due.group(1)}）が来た。確かめ方のとおり確認して本文を直すか、期限を延ばす", "where": "記事"})
    # 時事の記事は front matter の review_by（YYYY-MM-DD）の日から、書き換え・削除を促す。warn のみで公開は止めない
    if meta.get("review_by"):
        import datetime as _dt
        if _dt.date.today().isoformat() >= str(meta["review_by"]):
            issues.append({"severity": "warn", "quote": str(meta["review_by"]), "reason": "時事の見直し日（review_by）を過ぎている。日付入りの節やタイトルを書き換えるか削除する", "where": "front matter"})
    # 公開日・更新日が未来（日本時間の今日より後）。build は今日に抑えて出すが、原稿の日付も直す（2026-12-13）
    import datetime as _dt2
    today_jst = (_dt2.datetime.now(_dt2.timezone.utc) + _dt2.timedelta(hours=9)).date().isoformat()
    for k in ("date", "updated"):
        if meta.get(k) and str(meta[k]) > today_jst:
            issues.append({"severity": "warn", "quote": f"{k}: {meta[k]}", "reason": f"未来の日付（今日は {today_jst}）。公開する日の日付にする", "where": "front matter"})
    if cfg.get("automation", {}).get("no_experience_claims"):
        # 体験談の言い回しだけを拾う（「実際に使うツール」のような普通の表現は対象外）
        for m in re.finditer(r"(使ってみ(た|まし)|使った感想|実際に使って(み|い)|個人の感想|愛用して)", body):
            issues.append({"severity": "warn", "quote": m.group(0), "reason": "自動公開モードでは体験談を書かない設定", "where": "記事"})

    sns_path = SNS_DIR / f"{slug}.json"
    if sns_path.exists():
        sns = json.loads(sns_path.read_text(encoding="utf-8"))
        # 広告なしの記事（program_id: none）のX文面は #PR / #広告 を求めない（2026-12-15）
        if no_ad:
            # 逆に、広告のない記事の投稿に広告表示を付けない（2026-12-15）。投稿済みの分は直せないので見ない
            for i, post in sns_sync.unposted(slug):
                if m := PR_IN_SNS.search(post):
                    issues.append({"severity": "critical", "quote": post[:40], "where": f"X文面 v{i + 1}（未投稿）",
                                   "reason": f"広告のない記事（program_id: none）の投稿に「{m.group(0)}」がある。広告でない投稿に広告表示を付けない"})
        for post in ([] if no_ad else sns.get("x_posts", [])):
            if not any(t in post for t in cfg["compliance"]["sns_tags"]) and not _LEAD_PR_DRAFT.match(post):
                issues.append({"severity": "critical", "quote": post[:40], "reason": "SNS投稿に冒頭の【PR】または従来の広告表示がない", "where": "SNS"})
    # 記事と未投稿のX文面の照合（数・用語・体験風の言い回し）。warn のみで公開は止めない
    issues += sns_sync.review(slug)

    if use_ai:
        try:
            review = extract_json(claude(
                render("system_claude"),
                render("review", article=md, program=_programs(cfg, meta, md),
                       pr_label=cfg["compliance"]["pr_label"]),
                effort="high",
                stub=STUB_REVIEW,
            ))
        except SensitiveDataError as e:
            # 送信を止めた記事は「AIレビュー未実施」を指摘に残す（gate が自動公開にしない）。残りの記事の点検は続ける
            review = {"issues": [{"severity": "warn", "quote": "", "where": "AIレビュー未実施", "reason": str(e)}]}
        for it in review.get("issues", []):
            it.setdefault("where", "記事（AIレビュー）")
            issues.append(it)
    return issues


def _summary(slug: str, issues: list[dict], notes: list[str]) -> None:
    """GitHub Actions の実行結果ページ（Summary）に、未投稿X文面の照合結果を書く。

    CHANGED_SLUGS（PRで変わった記事）は、指摘がなくても未投稿の文面を一覧にする。
    それ以外の記事は、X文面の指摘があるときだけ書く。"""
    out = os.environ.get("GITHUB_STEP_SUMMARY")
    if not out:
        return
    changed = set(os.environ.get("CHANGED_SLUGS", "").split())
    sns = [i for i in issues if str(i.get("where", "")).startswith("X文面")]
    if slug not in changed and not sns and not notes:
        return
    lines = [f"### {slug}" + ("（このPRで変更）" if slug in changed else ""), ""]
    lines += [f"- ⚠ {i['where']}「{i['quote']}」: {i['reason']}" for i in sns] or ["- X文面の指摘なし"]
    lines += [f"- 編集メモ　{note}" for note in notes]
    if slug in changed:
        lines += ["", "未投稿の文面（記事の項目数・仕様・用語と合っているか確認）:", ""] + sns_sync.listing(slug)
    with open(out, "a", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n\n")


def run(slugs: list[str] | None = None, use_ai: bool = True) -> int:
    slugs = slugs or [p.stem for p in sorted(ARTICLES_DIR.glob("*.md"))]
    # 前回の結果は、設定や記事を読む前に全部消す。読み込みや YAML の解析で落ちても、
    # gate が前回の結果で自動公開を判定しないようにするため（結果が無い記事は人の確認待ちになる）
    for slug in slugs:
        for ext in ("json", "md"):
            (REPORTS_DIR / "compliance" / f"{slug}.{ext}").unlink(missing_ok=True)
    cfg = load_config()
    worst = 0
    for slug in slugs:
        # 編集メモは人が見る報告だけに出す。公開判定と自動修正用の JSON には混ぜない。
        meta, body = parse_front_matter((ARTICLES_DIR / f"{slug}.md").read_text(encoding="utf-8"))
        notes = heading_notes(str(meta.get("title", "")), body)
        issues = check_article(slug, cfg, use_ai)
        crit = [i for i in issues if i.get("severity") == "critical"]
        lines = [f"# 法令・規約チェック: {slug}", "", f"判定: **{'NG（要修正）' if crit else 'OK'}**", ""]
        lines += [f"- [{i['severity']}] {i['where']}「{i.get('quote', '')}」: {i['reason']}"
                  + (f" → {i['suggestion']}" if i.get("suggestion") else "") for i in issues] or ["- 指摘なし"]
        for note in notes:
            print(f"[編集メモ] {slug} {note}")
            lines.append(f"- 編集メモ　{note}")
        lines += ["", "## 未投稿のX文面（記事の項目数・仕様・用語と照合する）", ""] + sns_sync.listing(slug)
        write_text(REPORTS_DIR / "compliance" / f"{slug}.md", "\n".join(lines) + "\n")
        _summary(slug, issues, notes)
        write_text(REPORTS_DIR / "compliance" / f"{slug}.json", json.dumps(issues, ensure_ascii=False, indent=2))
        print(f"[チェック] {slug}: critical {len(crit)} / 全 {len(issues)} 件")
        if crit:
            worst = 1
    return worst


def fix(slug: str) -> bool:
    """直前の check の指摘（critical 以外）を、Claude が記事に反映する。修正したら True。"""
    cfg = load_config()
    path = REPORTS_DIR / "compliance" / f"{slug}.json"
    if not path.exists():
        return False
    issues = [i for i in json.loads(path.read_text(encoding="utf-8")) if i.get("severity") != "critical"]
    if not issues or len(issues) != len(json.loads(path.read_text(encoding="utf-8"))):
        print(f"[自動修正] {slug}: 対象なし（指摘なし、または critical を含むため人の確認へ）")
        return False
    art = ARTICLES_DIR / f"{slug}.md"
    md = art.read_text(encoding="utf-8")
    meta, _ = parse_front_matter(md)
    try:
        fixed = claude(
            render("system_claude"),
            render("fix", article=md, issues=issues, program=_programs(cfg, meta, md)),
            effort="medium",
            stub=md,
        ).strip()
    except SensitiveDataError as e:
        print(f"[自動修正] {slug}: {e}")
        return False
    if fixed.startswith("```"):
        fixed = fixed.strip("`").split("\n", 1)[1]
    if not fixed.startswith("---"):
        print(f"[自動修正] {slug}: 出力の形式が不正なため反映しません")
        return False
    art.write_text(fixed + "\n", encoding="utf-8")
    print(f"[自動修正] {slug}: 指摘 {len(issues)} 件を反映")
    return True


def gate(slug: str) -> bool:
    """自動公開してよいか。直前の check の結果で、指摘が1件も無いときだけ True。"""
    cfg = load_config()
    if not cfg.get("automation", {}).get("auto_merge"):
        print(f"[公開判定] {slug}: auto_merge が無効 → 人の確認待ち")
        return False
    path = REPORTS_DIR / "compliance" / f"{slug}.json"
    if not path.exists():
        print(f"[公開判定] {slug}: チェック結果が無い → 人の確認待ち")
        return False
    issues = json.loads(path.read_text(encoding="utf-8"))
    ok = not issues
    print(f"[公開判定] {slug}: {'自動公開OK' if ok else f'指摘 {len(issues)} 件 → 人の確認待ち'}")
    return ok
