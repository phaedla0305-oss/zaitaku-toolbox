# properties/ — 在宅ワーク道具箱以外のサイト

2026-12-13 運営者決定の4サイト運営で追加。1サイト1フォルダで、中の構成はリポジトリ直下と同じ（`config.yaml`・`content/articles/`・`content/sns/`・`data/`・`reports/`、任意で `prompts/`）。

| フォルダ | サイト | ドメイン | 候補ID |
|---|---|---|---|
| `jikka/` | 離れた実家の手引き | hanareta-jikka.com | NEW-006 |
| `shikaku/` | 働きながら取る資格と給付金 | hataraki-shikaku.com | NEW-007 |
| `soumu/` | ひとり総務のIT | hitori-soumu.com | NEW-008 |

## 使い方
環境変数 `AFF_SITE` でサイトを選ぶ。未指定は在宅ワーク道具箱（これまでどおり）。

```
AFF_SITE=jikka python -m affteam build          # → properties/jikka/_site/
AFF_SITE=jikka python -m affteam check --slug <slug>
```

## まだ決まっていないこと（運営者の判断）
- ドメインの購入（Cloudflare Registrar）と公開先（Cloudflare Pages の予定。GitHub Pages は商用サイトの無料公開に制限あり）
- GA4・Cloudflare Web Analytics・Search Console・Amazon のトラッキングID・X アカウント
- A8 へのサイト登録と提携（`programs` は空）
- Actions（公開・SNS告知・定時の企画）は在宅ワーク道具箱だけが動く。新サイト向けは公開先が決まってから別PRで足す
