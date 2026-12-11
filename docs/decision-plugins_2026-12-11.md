# プラグイン導入の判断（2026-12-11）

運営者の依頼（12/11）：「プラグイン導入により改善できるポイントがあればまとめてマージ」。Claude の公式プラグイン一覧（Anthropic Directory）を「SEO・アフィリエイト・SNS・分析・Search Console・X・画像・アクセシビリティ」で検索し、今の運用と照らした。

## 1. 入れる（運営者がプラグインのカードから追加）
| プラグイン | 作り手 | 使う機能 | 何が良くなるか | データの扱い |
|---|---|---|---|---|
| **Marketing** | Anthropic | seo-audit／content-creation／brand-review／competitive-brief／performance-report | 記事の公開前に、検索意図・見出し・内部リンクの点検を決まった手順で行える。X・noteの文面を、サイトの言い回しとそろえて点検できる。週次レポートの型をそろえられる | 手順（スキル）のみ。付属のコネクタ（Ahrefs・Canva など）は使わない・つながない |
| **Design** | Anthropic | accessibility-review／ux-copy／design-critique | 記事ページ・トップの色のコントラスト、見出しの順番、リンクの文言、画像の代替テキストを点検できる（参加表示のコントラスト4.5以上の決まりも確かめやすい）。CTAボタンの文言の見直し | 同上。付属のコネクタ（Figma・Slack など）は使わない |

- どちらも、使った結果は今までどおり1改善1PRで出す。プラグインがサイトや投稿を直接変えることはない
- 初回の使い道：①夜の改善（23時）で、公開済み16本のうち PV 上位3本に seo-audit をかける ②トップと記事1本に accessibility-review をかけ、直す点を別PRにする

## 2. 入れない
| 候補 | 理由 |
|---|---|
| Search Console 系（AdCopilot for GSC、SEO Reports by HYPD、search-visibility-kit） | `affteam/metrics.py` がサービスアカウントで Search Console を直接読んでいる（検索の数字・URL検査）。外部の会社にサイトのデータを渡すことになり、増える機能が少ない |
| 広告・分析の集約系（Supermetrics、Windsor.ai、Adspirer、Trackian、AdvisorPPC、dataslayer、Hyper Marketing） | 有料のサービスへの登録と、GA4・広告アカウントの権限を外部に渡す必要がある。今の広告はX広告だけで、対応していないものが多い。GA4 は analytics-mcp で読めている |
| Social Media Skills（106スキル） | 作り手が個人（community）で量が多く、Xの投稿の決まり（【PR】表記・A8の条件・体験談を作らない）とずれる文面を出すおそれがある。Marketing の content-creation で足りる |
| image-generation（プロンプトの手引き） | 画像・動画は Vertex（Veo）で作れており、手引きは knowhow に足りている |
| アクセシビリティ専用（A11y Enforcer、Axe、WebAbility） | Design の accessibility-review で足りる。Axe・WebAbility は外部サーバーにページを送る |

## 3. 見直し
- 2027-01-11 の週次で、Marketing・Design を使った回数と、そこから出たPRの数を見る。使っていなければ外す
