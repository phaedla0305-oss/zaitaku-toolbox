# 独自ドメインへの移行：手順書（2026-12-06）

## 1. 決定
- 運営者（12/6）：「独自ドメインで進める」
- 理由：①URLを自分の資産にする（GitHubから置き場所を移してもURLが変わらない）②URLから個人のアカウント名を外す ③見た目と信頼。アカウント名の変更・組織への移管は、旧URLが転送されない（GitHub Docs「Transferring a repository」：Pagesは転送しない）ため採らない
- ドメイン名：**運営者が決めて購入する**。推奨は `zaitaku-toolbox.com`（サイト名・X @zaitaku_toolbox と一致）。12/6時点で、候補（zaitaku-toolbox / zaitakutoolbox / zaitaku-dougu / zaitaku-netguide / wfh-toolbox の .com・.net）は公開の登録情報（RDAP）で未登録。最終確認は購入画面で

## 2. 移行後のURL
- 新：`https://<ドメイン>/`（サイトはドメイン直下。今の `/zaitaku-toolbox/` は付かない）
- 旧：`https://phaedla0305-oss.github.io/zaitaku-toolbox/...`。GitHubの公式文書には、プロジェクトのサイトの旧URLを独自ドメインへ転送するとの記載がない。**移行後に実際に確かめ**、転送されなければ旧URLに案内ページ（新URLへ移動、正規URLは新URL）を置く
- ドメイン直下になるため、`robots.txt` が置けるようになる（affteam/build.py 201行のコメント）

## 3. 手順（順番が大事）
| # | 作業 | 担当 | 目安 | 待ち |
|---|---|---|---|---|
| 1 | ドメインを購入。**WHOIS公開代行を有効**、**自動更新をオン**、登録会社のアカウントに2段階認証 | 運営者 | 15〜30分 | ― |
| 2 | GitHubのアカウント設定 → Pages →「Add a domain」でドメインを登録し、表示されるTXTレコード（`_github-pages-challenge-<アカウント名>.<ドメイン>`）をDNSに追加して「Verify」。**ドメインの乗っ取り防止**（GitHub Docs「Verifying your custom domain」）。TXTは消さずに残す | 運営者（Claude Code がサイドブラウザで案内） | 15分 | 即時〜最大24時間 |
| 3 | リポジトリの Pages 設定で、カスタムドメインを登録（DNSより先に登録するのが公式の順番） | Claude Code（`gh api`） | 5分 | ― |
| 4 | DNSに公開用のレコードを追加（下の4章） | 運営者 | 10分 | 最大24時間（公式） |
| 5 | 「Enforce HTTPS」を有効にする | Claude Code | 5分 | 最大1〜24時間（公式の記載が2通り） |
| 6 | コードの変更をPRで：`config.yaml` の `site.url`、robots.txt の生成、計測の本番ホスト（metrics.py は site.url から自動）、手順書・プロフィール文書のURL。`python -m affteam --dry-run all` と build で確認 | Claude Code | 1〜2時間 | ― |
| 7 | 5が済んだら、すぐに6をマージ（新ドメインで表示されるのに正規URLが旧のまま、の時間を短くする） | 運営者がマージ | ― | 公開まで数分 |
| 8 | 旧URLの転送を確かめる（8本の記事・トップ・go/中継ページ）。転送されなければ案内ページを置く | Claude Code | 30分 | ― |
| 9 | Search Console：新ドメインを「ドメイン」プロパティで追加（DNSのTXTで確認）→ サイトマップを送る。旧プロパティは残して推移を見る | 運営者（TXT）＋Claude Code | 15分 | 検索の評価が移るまで数週間 |
| 10 | GA4：データストリームのURLを新ドメインに | Claude Code（サイドブラウザ）／運営者 | 10分 | ― |
| 11 | A8：登録サイトのURLを変更。審査の有無・提携への影響を管理画面の案内で確認 | 運営者 | 10分 | 不明 |
| 12 | X・noteのプロフィールのURLを更新（docs/x-profile.md も） | 運営者 | 5分 | ― |
| 13 | 2〜4週間、旧・新の Search Console と GA4 を日報で比べる | Claude Code | ― | ― |

## 4. DNSに入れる値（GitHub Docs「Managing a custom domain」）
| 種類 | 名前 | 値 |
|---|---|---|
| A | @（ドメイン直下） | 185.199.108.153 |
| A | @ | 185.199.109.153 |
| A | @ | 185.199.110.153 |
| A | @ | 185.199.111.153 |
| AAAA | @ | 2606:50c0:8000::153 |
| AAAA | @ | 2606:50c0:8001::153 |
| AAAA | @ | 2606:50c0:8002::153 |
| AAAA | @ | 2606:50c0:8003::153 |
| CNAME | www | `phaedla0305-oss.github.io`（リポジトリ名は付けない） |
| TXT | `_github-pages-challenge-phaedla0305-oss` | GitHubの画面に表示される値（手順2） |

- ワイルドカード（`*`）のレコードは作らない（公式が強く非推奨）
- 公開のしかたは GitHub Actions（4-deploy.yml）なので、CNAMEファイルは不要（公式：「custom GitHub Actions workflow」では作られず、置いても無視される）
- 確認：PowerShell で `Resolve-DnsName <ドメイン>`

## 5. 注意
- ドメイン代は新しい支出（年額）。金額は購入画面で運営者が確認し、日報の累計に入れる
- 移行の前後で、記事・広告リンク・UTMの中身は変えない（URLの土台だけ変える）
- Xの過去の投稿のリンク（t.co → 旧URL）は、旧URLの転送か案内ページで生かす

## 進捗（2026-12-06 夜）
- **購入済み**：`zaitaku-toolbox.com`（お名前.com）。初年度1円（税込）、Whois情報公開代行0円。2年目以降は1,408円/年（カートの表示）。有料オプションは付けていない。カートの表示は「自動更新なし」→ 管理画面で自動更新をオンにする
- お名前.comは11月に「デスクトップクラウド」への不正アクセスで新規受付を停止し、11/13に再開（同社のお知らせ）。アカウントの二段階認証・ログイン通知をオンにする
- お名前.comから「ドメイン情報認証」のメールが届く。**2週間以内に認証**（運営者）
- **順番の変更**：3（Pagesにカスタムドメインを登録）は、DNSが引けるようになってから行う。登録した時点で旧URLが新ドメインへ転送されるため、DNSより先だと新ドメインが引けない間サイトが見られなくなる。乗っ取りの対策は2（アカウントでのドメイン確認）で行う
- コードの変更はPR（`feat/custom-domain`）で用意済み：`site.url` を新ドメインへ、robots.txt の生成、効果測定で旧URLの閲覧も記事の数に入れる（`site.legacy_urls`）、運用文書のURL。**HTTPSが有効になってからマージ**
- **GitHubのドメイン確認（手順2）**：12/6、アカウントの Pages 設定に `zaitaku-toolbox.com` を追加済み。DNSに入れるTXT：ホスト `_github-pages-challenge-phaedla0305-oss`（.zaitaku-toolbox.com）、値 `77acdbd443636f5088a945079bec50`。DNSに入れたあと「Verify」を押す（Settings → Pages → Verified domains）。値は公開DNSに載るもので秘密情報ではない
- お名前.comの登録は「保留にて受付」（12/6 22:01の受付通知メール）。処理結果は改めてメールで届く。自動更新とWhois情報公開代行は受付済み（同時刻の受付通知）

## 進捗（2026-12-07 午後）：公開完了
- **登録会社を Cloudflare に変更**（運営者判断）。お名前.com の注文は「課金待ち」のまま止まっていた。チャットボットが保守中で問い合わせられず、同社の情報流出の報道もあったため。お名前.com の注文は運営者がキャンセルする
- Cloudflare Registrar で購入（運営者、12/7）：**$11.17/年**、自動更新オン、期限 2027-12-07。上記の「1円・1,408円/年」の記載はお名前.com のもので、現在は無効
- DNS（Cloudflare、すべて **DNS only**＝プロキシなし。GitHub が証明書を発行するため）：A×4（185.199.108〜111.153）、AAAA×4（2606:50c0:8000〜8003::153）、CNAME `www` → `phaedla0305-oss.github.io`、TXT `_github-pages-challenge-phaedla0305-oss`。TXTは消さない
- 手順2（アカウントのドメイン確認）：Verified
- 手順3（リポジトリのカスタムドメイン登録）：`gh api` で登録。**直後に新ドメインが404**になり、旧URLもそこへ転送されたため数分見られなかった。「4. 公開」を手動で再実行して解消。次に同じ作業をするときは、登録の直後に公開ワークフローを流す
- 手順5（Enforce HTTPS）：証明書発行（approved）後に有効化。http→https、www→ドメイン直下の転送を確認
- 手順6・7：PR #59 を 12/7 14:58（日本時間）にマージ。canonical・sitemap・robots.txt が新ドメインになったことを確認
- 手順8：**旧URLは同じパスの新URLへ301転送される**（トップ・記事10本・go/中継ページ）。案内ページは不要。go/ は転送の1段だけを確認し、広告リンク先へは進んでいない
- 残り：手順9（Search Console）、10（GA4）、11（A8）、12（X・note のプロフィール）、13（比較）
- 手順9（Search Console、12/7）：**ドメインプロパティ `zaitaku-toolbox.com` を追加し、DNSのTXT（`google-site-verification=…`、Cloudflare の @）で所有権を確認**。Cloudflare へのアクセスを Google に許可する自動の方法は使っていない。サイトマップ `https://zaitaku-toolbox.com/sitemap.xml` を送信済み。旧URLのプロパティは残す。TXTは消さない
- 手順10（GA4、12/7）：ウェブストリーム「在宅ワーク道具箱」（測定ID は同じ）のURLを `https://zaitaku-toolbox.com` に変更。新ドメインのページにタグが入っていることを確認
- 残り：手順11（A8 の登録サイトURL、運営者）、12（X・note のプロフィール、運営者）、13（新旧の比較）
- 手順11（A8、12/7）：主サイト（サイトID 001「在宅ワーク道具箱」）のサイトURLを `https://zaitaku-toolbox.com/` に修正し、完了画面を確認。変えたのはURLだけ。公式FAQ（support.a8.net/a8/as/faq/2005/08/post_24.html）は「登録サイト情報のURLを変更していただければ、手続きは完了」、広告素材の貼り直しは不要（同 2013/09/post_129.html）。修正画面に審査・提携についての表示はなかった。**提携中の広告主への影響は公式に記載なし**：提携の解除・否認の通知が来ないかを12/9の点検で確認する。副サイト 002（X）はそのまま
- 残り：手順12（X・note のプロフィール、運営者）、13（新旧の比較）
- 手順12（X、12/7）：プロフィールの「ウェブサイト」欄を `https://zaitaku-toolbox.com/?utm_source=x&utm_medium=profile` に変更（UTMは従来どおり）。名前・自己紹介・場所は変えていない。公開プロフィールの表示と t.co の転送先が新URLになったことを確認。note は未変更（運営者）
- 手順12（note、12/7）：**変更不要**。公開プロフィール（ripe_serval3577）にサイトURLはなく（自己紹介はサイト名のみ、SNS連携はXだけ）、公開記事5本の本文にも旧URL・新URLとも入っていない（公開APIで確認）。12/16の見直しで note からリンクを置くことになったら、新URLで入れる
- 残り：手順13（2〜4週間、新旧の Search Console・GA4 を比べる）
