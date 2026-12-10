"""使い方:
  python -m affteam plan                    # ① 企画（ChatGPT→Claude→Issue起票）
  python -m affteam produce --issue 12      # ② 制作（Issue の企画データから記事とSNS案）
  python -m affteam produce --plan data/plans/xxx.json
  python -m affteam check [--slug s] [--no-ai]  # ③ 法令・規約チェック
  python -m affteam rewrite --slug s [--note 方針]  # 公開済み記事の改稿（Claude API）
  python -m affteam sns-refill --slug s [--value 10]  # X 投稿文の在庫を補充（Claude API）
  python -m affteam media --kind image|video|text --name n --prompt "..."  # Vertex AI で画像・動画・文章
  python -m affteam build                   # ④ サイト生成（_site/）
  python -m affteam sns                     # ⑤ SNS告知
  python -m affteam measure                 # ⑥ 効果測定と改善タスク起票
  python -m affteam all --dry-run           # 全工程をAPIなしで通しテスト
"""
from __future__ import annotations

import argparse
import os
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(prog="affteam")
    ap.add_argument("--dry-run", action="store_true", help="APIを呼ばずスタブで動かす")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("schedule-check", help="定時の自動企画を実行するか判定（GITHUB_OUTPUT に出力）")
    sub.add_parser("research")
    sub.add_parser("plan")
    p = sub.add_parser("produce")
    p.add_argument("--issue", type=int)
    p.add_argument("--plan")
    c = sub.add_parser("check")
    c.add_argument("--slug", action="append")
    c.add_argument("--no-ai", action="store_true")
    g = sub.add_parser("gate")
    g.add_argument("--slug", required=True)
    rv = sub.add_parser("review", help="チェック → 自動修正 → 再チェック → 公開判定（終了コード0=自動公開OK）")
    rv.add_argument("--slug", required=True)
    an = sub.add_parser("a8-notice", help="公開した記事のA8提出依頼Issueを作る")
    an.add_argument("--slug", required=True)
    rw = sub.add_parser("rewrite", help="公開済み記事を Claude API で改稿し、改稿メモを reports/rewrite/ に残す")
    rw.add_argument("--slug", required=True)
    rw.add_argument("--note", default="", help="改稿方針（空なら既定の方針）")
    sr = sub.add_parser("sns-refill", help="X 投稿文の在庫を Claude API で補充（告知文は未投稿分を作り直し、役立つ投稿は追加）")
    sr.add_argument("--slug", action="append", default=[], help="告知文を作り直す記事（複数可）")
    sr.add_argument("--count", type=int, default=5, help="記事ごとの未投稿の案の数")
    sr.add_argument("--value", type=int, default=0, help="追加する役立つ投稿の数（0=追加しない）")
    sr.add_argument("--value-slug", action="append", default=[], help="役立つ投稿の材料にする記事（複数可。省略で全記事）")
    sr.add_argument("--ads", type=int, default=0, help="X広告で宣伝する投稿の案の数（reports/ads/ に出力。0=作らない）")
    sd = sub.add_parser("sns-draft", help="公開済み記事のSNS投稿案だけをChatGPTで作る")
    sd.add_argument("--slug", required=True)
    md = sub.add_parser("media", help="Vertex AI（Googleのクレジット）で画像・動画・文章を作る。出力は output/media/")
    md.add_argument("--kind", choices=["image", "video", "text"], required=True)
    md.add_argument("--name", default="media")
    md.add_argument("--prompt", required=True)
    md.add_argument("--aspect", default="")
    md.add_argument("--n", type=int, default=1, help="画像の枚数")
    md.add_argument("--seconds", type=int, default=8)
    sub.add_parser("build")
    sub.add_parser("sns")
    sub.add_parser("sns-reply", help="伸びた役立つ投稿に記事リンク付きのリプライを付ける（1日1回・1件まで）")
    sub.add_parser("measure")
    mt = sub.add_parser("metrics", help="GA4・Search Console・A8の数字を取得（Claude APIは使わない）")
    mt.add_argument("--days", type=int, default=28)
    mt.add_argument("--include-today", action="store_true")
    cs = sub.add_parser("chatgpt-share", help="共有プロンプトをChatGPT（API）に送り、回答をIssueに残す")
    cs.add_argument("--file", required=True)
    sub.add_parser("all")
    args = ap.parse_args()
    if args.dry_run:
        os.environ["AFF_DRY_RUN"] = "1"

    from . import build, compliance, measure, plan, produce, research, sns
    from .config import PLANS_DIR, today

    if args.cmd == "schedule-check":
        from . import schedule
        schedule.run()
    elif args.cmd == "research":
        research.run()
    elif args.cmd == "plan":
        plan.run()
    elif args.cmd == "produce":
        if not (args.issue or args.plan):
            ap.error("--issue か --plan を指定してください")
        produce.run(plan_path=args.plan, issue=args.issue)
    elif args.cmd == "chatgpt-share":
        from . import chatgpt_share
        sys.exit(chatgpt_share.run(args.file))
    elif args.cmd == "check":
        return compliance.run(args.slug, use_ai=not args.no_ai)
    elif args.cmd == "gate":
        return 0 if compliance.gate(args.slug) else 2
    elif args.cmd == "review":
        compliance.run([args.slug])
        if not compliance.gate(args.slug) and compliance.fix(args.slug):
            compliance.run([args.slug])  # 修正後にもう一度だけチェック
        return 0 if compliance.gate(args.slug) else 2
    elif args.cmd == "a8-notice":
        from . import gh
        gh.a8_submit_notice(args.slug)
    elif args.cmd == "rewrite":
        from . import rewrite
        return 0 if rewrite.run(args.slug, args.note) else 1
    elif args.cmd == "media":
        from . import media
        if args.kind == "image":
            print(media.image(args.prompt, args.name, aspect=args.aspect or "16:9", n=args.n))
        elif args.kind == "video":
            v = media.video(args.prompt, args.name, seconds=args.seconds, aspect=args.aspect or "9:16")
            if v:
                media.frames(v, tuple(x for x in (1.0, args.seconds / 2, args.seconds - 1.0)))
        else:
            print(media.text("日本語で、事実に基づき簡潔に答える。", args.prompt))
    elif args.cmd == "sns-refill":
        from . import sns_refill
        rc = 0
        for s in args.slug:
            try:
                sns_refill.article(s, args.count)
            except Exception as e:  # 1記事の失敗で全体を止めない
                print(f"[補充] {s}: 失敗（{e}）")
                rc = 1
        if args.value:
            sns_refill.value(args.value, args.value_slug or None)
        if args.ads:
            sns_refill.ads(args.ads)
        return rc
    elif args.cmd == "sns-draft":
        produce.sns_draft(args.slug)
    elif args.cmd == "build":
        build.run()
    elif args.cmd == "sns":
        sns.run()
    elif args.cmd == "sns-reply":
        from . import sns_reply
        sns_reply.run()
    elif args.cmd == "measure":
        measure.run()
    elif args.cmd == "metrics":
        from . import metrics
        metrics.run(args.days, args.include_today)
    elif args.cmd == "all":
        research.run()
        plans = plan.run()
        for pl in plans:
            produce.run(plan_path=str(PLANS_DIR / f"{today()}_{pl['slug']}.json"))
        if compliance.run([pl["slug"] for pl in plans]):
            print("[停止] 法令チェックで critical があるため公開工程に進みません")
            return 1
        for pl in plans:
            compliance.gate(pl["slug"])
        build.run()
        sns.run()
        measure.run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
