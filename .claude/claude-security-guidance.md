# 在宅ワーク道具箱（zaitaku-toolbox）のセキュリティ規則

security-guidance プラグインの差分レビューが読む、このリポジトリ固有の規則。日本語で報告すること。

## 前提
- このリポジトリは**公開**。コミットした内容はすべて誰でも読める
- 在宅ワーク道具箱のほか、`properties/<id>/`（jikka・shikaku・soumu）の各サイトも同じ仕組みで作る。下の規則はすべてのサイトに当てはまる
- 秘密情報は GitHub Actions の secrets だけに置く：ANTHROPIC_API_KEY、OPENAI_API_KEY、X_API_KEY / X_API_SECRET / X_ACCESS_TOKEN / X_ACCESS_SECRET、GA4_SA_KEY、AUTOMATION_TOKEN、CLAUDE_CODE_OAUTH_TOKEN

## 必ず指摘すること
- キー・トークン・パスワード・サービスアカウントJSONの直書き。`.env`・`*-key.json`・`*credentials*.json` の追加
- ワークフローやスクリプトで secrets・環境変数の値を `echo`・`print`・ログ・成果物・コミット・Issue/PRコメントに出すこと（`env` の丸ごと出力を含む）
- Issue・PR・コメントの本文やタイトル、コミットメッセージを `run:` の中に `${{ }}` で直接埋め込むこと（`env:` で渡して引用する）
- `pull_request_target` の追加や、`workflow_run` で外部から来たコードを secrets 付きで実行すること
- `.github/workflows/claude.yml` の `author_association`（OWNER / MEMBER / COLLABORATOR）の制限を外す・緩めること
- ワークフローの `permissions` を必要以上に広げること。`AUTOMATION_TOKEN` を新しいジョブに渡すこと
- `affteam/templates/team.html` など公開ページで、GitHub API・raw.githubusercontent.com・CSV から来た文字列を `esc()` か `textContent` を通さずに `innerHTML` へ入れること
- 記事の Markdown から HTML を作る処理で、エスケープや許可リストを外すこと。広告リンク（`[[aff:案件ID|文言]]` の展開）に `rel="sponsored"` と `noopener` が付かなくなること
- 個人情報（氏名・メールアドレス・住所・電話番号・アクセス元IP）をログ・レポート・`data/`・`reports/` に書くこと

## 指摘しなくてよいこと
- `reports/metrics_snapshot.json` や `data/metrics/` の集計値が公開されていること（ワークショップのページが読むため、意図して公開している）
- 文書（`docs/`）の中の、例として書かれたダミーの値（`xxxx`、`<YOUR_KEY>` など）
- 記事本文の表現（法令・規約のチェックは `python -m affteam check` が行う）
