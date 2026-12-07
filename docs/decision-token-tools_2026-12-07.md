# AIの利用量を減らす・測るツールの採否（2026-12-07）

## きっかけ
運営者の依頼：Xのポスト（@naka_1717、12/6時点の「使う量を減らす・測るGitHub9選」）の内容を調べ、セキュリティ上問題なければ導入する。

## 調べ方
- 9件とも GitHub の公開コード・README・SECURITY.md・公開済みのセキュリティ勧告（GHSA）を読むだけ。インストール・実行はしていない
- 主な指摘は Claude Code が原文で再確認した（下の「確認済み」）

## 結論
| # | リポジトリ | 種類 | 判定 | 理由 |
|---|---|---|---|---|
| 01 | JuliusBrussee/caveman | 返答を短くするプラグイン | **ツールは入れない**。考え方のみ CLAUDE.md に反映 | CLI は利用データの送信が既定でオン（SECURITY.md、Supabase へ IP 付きで保存）。常時動くフックが4つ。任意のクラウド経路はプロンプト本文を送る |
| 02 | rtk-ai/rtk | コマンド出力の圧縮 | 入れない | すべての Bash コマンドを書き換えるフックを入れる。公開勧告3件（GHSA-7gxq-fvfc-g327：許可の判定をすり抜けられる〈high〉など） |
| 03 | oraios/serena | 関数単位のコード検索（MCP） | 入れない | 公開勧告3件（悪意あるリポジトリを開くとコード実行：critical 1件・high 2件、修正済み）。起動ごとに利用状況を外部へ送る（既定オン）。記事中心のこのリポジトリでは効果が小さい |
| 04 | drona23/claude-token-efficient | CLAUDE.md の雛形 | **文言の一部を CLAUDE.md に反映** | 本体は6行の指示文。ただし同梱の `.claude/settings.json` は、要約の前に `git add -A` で全ファイルを `--no-verify` でコミットするフック。未追跡のファイルや秘密情報まで入るため採らない |
| 05 | getagentseal/codeburn | 使用量・金額の計測 | 運営者の確認が必要 | デスクトップ版は利用データの送信が既定でオン（api.codeburn.app）。`quota` は Claude のログイン情報（`~/.claude/.credentials.json`）を読む。設定を書き換える機能あり。Windows 版は署名なし |
| 06 | junhoyeo/tokscale | 使用量の計測 | 運営者の確認が必要 | 公開ランキングへの送信（submit・autosubmit）が売り。手元の集計だけなら送信なし |
| 07 | Javis603/token-monitor | 使用量の計測アプリ | 運営者の確認が必要 | 同期・上限の取得・Discord を切れば送信は限られる。同期の受け口を自分のPCに置くと LAN にポートが開く |
| 08 | matt1398/claude-devtools | 会話記録のビューア | 運営者の確認が必要 | 会話の全文を読む。Docker・単体モードでは既定で 0.0.0.0 で待ち受け、LAN から記録が見える |
| 09 | phuryn/claude-usage | 使用量の計測 | **最も安全**（PCに入れる場合の候補） | Python 標準機能のみ（依存なし）、集計はオフライン、書き込みは `~/.claude/usage.db` だけ。**PyPI の同名パッケージ `claude-usage` は別人のもの**。入れるなら GitHub から取得し、`pip install claude-usage` は使わない |

## GitHub（このリポジトリ）に入れたもの
- `CLAUDE.md` に「利用枠の節約」の節を追加：対話・コメントの返答は短く、読み直しを減らす、推測で書かない
- 記事・SNS文面・レビュー・`docs/`・`reports/` は**短くしない**と明記（短くする指示が記事の質や根拠の記載を損なわないように）
- フック・MCP・プラグイン・GitHub Actions の変更はなし。どれも権限を広げるため

## 入れていないもの（運営者の判断）
- 05〜09 は PC に入れて手元の記録を読むツールで、GitHub には入れられない。入れる場合は 09 を GitHub から取得し、CLI（`scan` / `today` / `week`）だけを使う。VS Code 拡張は使わない
- インストールは外部のプログラムを PC で動かすことになるため、運営者の了承を得てから行う

## 確認済み（Claude Code が原文で再確認）
- 04 の CLAUDE.md 本文と `.claude/settings.json` の PreCompact フック
- 02・03 の公開勧告（GitHub の security-advisories）
- 09 の `pyproject.toml`（`dependencies = []`）と、PyPI の `claude-usage` の作者が別人であること
- 05 の利用データ送信先 `https://api.codeburn.app/v1/telemetry`（`app/electron/telemetry.ts`）

## 効果の見方
- 12/16 の見直しで、Max の利用枠で止まった回数・@claude の応答の長さが変わったかを見る。測るツールを入れていない間は、体感と止まった回数で判断する
