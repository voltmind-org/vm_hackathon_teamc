# タレント図鑑（VOLTMIND 社内ハッカソン チームC）

メンバーの強みを見える化する社内サイト「タレント図鑑」のリポジトリです。
今はチームCの会議で作った要件定義書とモックの写しを置いています（2026-12-18 時点）。

## 元の資料

- 会議（Claude Meetings）: https://claude.ai/meetings/Lrk9CSoEYgfzAwqJ6A2PQF
- 要件定義書: https://claude.ai/artifact/MiMkp2agDyi6zMgGaBTnnT
- モック: https://claude.ai/artifact/K3fSpDenwGqcUNotd6eVsE

このリポジトリのファイルは上の資料の 2026-12-18 時点の写しです。最新は元の資料を見てください。

## 中身

| パス | 内容 |
| --- | --- |
| `docs/requirements.md` | 要件定義書を Markdown にしたもの |
| `mock/*.dc.html` | モック 9 画面 |
| `mock/canvas.json` | モックの画面構成（ページ・並び順） |

## モックの画面一覧

| ファイル | 画面 |
| --- | --- |
| `mock/Landing.dc.html` | 入口（①／② の切替） |
| `mock/Main.dc.html` | ①-1 会社イメージ |
| `mock/Members.dc.html` | ①-2 メンバー図鑑 |
| `mock/Detail.dc.html` | ①-3 成長タイムライン |
| `mock/Ranking.dc.html` | ①-4 ランキング推移 |
| `mock/Match.dc.html` | ①-5 面談支援 |
| `mock/Gap.dc.html` | ②-1 強み・不足マップ |
| `mock/Assign.dc.html` | ②-2 アサイン相性 |
| `mock/PeerTag.dc.html` | ②-3 ピアタグ承認 |

① は採用面談用ショーケース（社外向け・マスキング済み）、② は社内タレントマネジメント（社内限定）です。

## 注意

- `.dc.html` は Claude のデザイン形式のファイルで、`support.js` を読み込む前提です。`support.js` はこのリポジトリに含まれていないため、ブラウザで直接開いても正しく表示されません。見た目は上のモックのリンクで確認してください。
- 画面に出てくる人名・案件名はすべてサンプルです。
