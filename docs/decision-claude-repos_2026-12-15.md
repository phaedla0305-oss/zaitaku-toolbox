# Anthropic の公開リポジトリ7件の採否（2026-12-15）

## きっかけ
運営者の依頼（12/15）：Xのポスト（@kaigooddev、12/14「Claude を使いこなすなら押さえておくGitHubリポジトリ7つ」）の内容を精査し、セキュリティを確かめ、導入できるものを実装する。

## 調べ方
- ポストのリンク（t.co）の飛び先を確かめた。7件とも `github.com/anthropics/…`（Anthropic の公式の organization）で、7件とも実在する。似た名前の別人のリポジトリではない
- 7件とも手元に取得し、README・設定・フック・スクリプトを読んだ。取得したプログラムは実行していない
- 入れるものは、Claude のプラグイン一覧（Anthropic Directory）のカードから入れる。カードの版（2.0.26、作り手の区分 anthropic）と GitHub の版が同じことを確かめた

## 結論
| # | リポジトリ（最終更新） | 中身 | 判定 | 理由 |
|---|---|---|---|---|
| 1 | anthropics/claude-code-playground（2026-10-01） | Anthropic の DevRel チームの設定例集。フック・設定・ワークフローの欄はまだ README だけ。中身があるのは mods 3つ（blast-radius：危険なコマンドを止めてボタンで確認、replay-theater、token-weather） | 入れない | README に「公式の製品ではない・保守しない」とある。mods はターミナルにボタンを出して人の操作を待つ作りで、無人で動く定期タスクでは、危険なコマンドが10分止まったあとに拒否される。PC のターミナルで対話するとき専用 |
| 2 | anthropics/skills（2026-12-04） | Word・PDF・PowerPoint・Excel を作るスキル、skill-creator など | 導入済み | Claude のアカウントに組み込みのスキル（docx・pdf・pptx・xlsx・skill-creator）として使えている。追加の作業なし |
| 3 | anthropics/claude-plugins-official（2026-12-14） | Claude Code の公式プラグイン一覧（316件） | **Security Guidance を入れる** | 下の「Security Guidance の中身」。ほかは 12/11 の判断（`docs/decision-plugins_2026-12-11.md`：Marketing・Design）のまま。Claude Security（エージェントで脆弱性を探す）は、12/12 に入れた Cloudflare の security-audit スキルと役割が重なるので入れない。Telegram 連携は外からのメッセージで Claude を動かせるようになるので入れない |
| 4 | anthropics/launch-your-agent（2026-09-23） | Claude Managed Agents を自分の API アカウントに作り、定期実行まで進める手順のスキル | 入れない | API キー（従量課金）が必須で、エージェントは自分の Console に作られる。定期実行は claude.ai の定期タスクで足りている。支出は運営者の判断 |
| 5 | anthropics/knowledge-work-plugins（2026-12-14） | 職種別のプラグイン（123件。営業・財務・法務など） | 追加なし | Marketing・Design は 12/11 に導入済み。外部サービスにつなぐもの（MCP）はサイトや会社のデータを外に渡す。SNS の予約投稿（postiz など）は「自動投稿は在宅ワーク道具箱のXだけ」の決まりと合わない |
| 6 | anthropics/claude-quickstarts（2026-12-09） | API を使うアプリの見本（サポートの対話・金融データの分析・コンピューター操作） | 入れない（参考のみ） | API キーが必須。サイト・記事の仕組みに使う場面がない |
| 7 | anthropics/prompt-eng-interactive-tutorial（2024-04-07） | プロンプトの書き方の練習帳（Jupyter） | 入れない（読み物） | API キーが必須。2024年4月から更新がない |

## Security Guidance の中身（読んで確かめたこと）
- 作り手：Anthropic（`plugin.json` の作者は Anthropic の社員。ライセンス Apache-2.0。版 2.0.26）
- 3つの層（README と `hooks/hooks.json`）：
  1. **編集のたびの危険パターンの警告**：約37種（`yaml.load`、`pickle.load`、`innerHTML`、キーの直書き、`curl -k` など）。手元の正規表現だけで判定し、通信しない
  2. **ターンの終わりの差分レビュー**：変更の差分をモデルに送り、重大な指摘を Claude に返して直させる。このリポジトリの `.claude/claude-security-guidance.md` を規則として読む
  3. **コミット・push のときのレビュー**と、追加した行に**有効なキー・トークンがないかの検出**（約20社の形式）。キーの検出は手元だけで、モデルも認証も使わない。Claude には「どのファイルの何行目に、どの種類のキーがあるか」だけが伝わり、キーそのものは伝わらない
- 通信先：`api.anthropic.com` だけ（`hooks/` のコードで確認）。初回だけ Python の Agent SDK を PyPI から入れる。クラウドのネットワーク設定で失敗した場合は、時間をおいてやり直し、その間は簡易のレビューになる
- 差分レビューに送らないもの：`.env`・秘密鍵・`credentials` など、名前で秘密と分かるファイル。ただし、コミットのレビューは関連するファイルを読みに行く
- 利用データ：レビューの回数・件数・時間などの数字だけを Claude Code に渡す。コード・差分・ファイル名・URL・リポジトリ名は含まない（README の Usage data）
- 利用枠：2・3 は Max の利用枠を使う（既定は最新の Opus）。コミットのレビューは1セッションで1時間20回まで（既定）。Markdown・テキスト（記事・調査・`docs/`）はレビューの対象外なので、記事だけの変更ではほとんど使わない。JSON・YAML（`content/sns/*.json`、設定、ワークフロー）とコードは対象になる

## このリポジトリに入れたもの（このPR）
- `.claude/claude-security-guidance.md`：差分レビューが読む、このリポジトリ固有の規則（公開リポジトリであること、secrets の扱い、ワークフローの注意、公開ページの `innerHTML`、広告リンクの `rel`、個人情報）
- `CLAUDE.md` に「セキュリティの道具」の節
- この文書
- フック・権限・ワークフロー・サイトの変更はなし

## 運営者の操作
- プラグインのカードから **Security Guidance** を追加する。追加しない場合も、規則のファイルが読まれないだけで害はない
- 利用枠を使いすぎるときは、クラウドの環境の環境変数に `ENABLE_STOP_REVIEW=0`（ターンの終わりのレビューだけ止める）か `SECURITY_GUIDANCE_DISABLE=1`（すべて止める）を設定する

## 見直し
- 2027-01-15 ごろ：指摘の件数・誤検知・作業が止まった回数・利用枠への影響を見て、続けるか決める
