# タレント図鑑（VOLTMIND 社内ハッカソン チームC）

応募前の求職者に「どんな人がいて、入社後どう成長できるか」を見せる、公開版タレント図鑑と、その裏側の社内タレント管理の仕組みです。
メンバー：長富元気、川中礼央、山本千鶴（第三回 VOLTMIND 社内ハッカソン、2026-12-18）

## 最新の資料

- 要件の要点：[`docs/requirements.md`](docs/requirements.md)
  - 正は Claude プロジェクト「ハッカソン チームC」の「タレント図鑑 AWS構成案」
- モック（Claude デザイン）：https://claude.ai/artifact/HKvrrrEuqwHYnguKdPqxa7
- 公開先（AWS）：https://drg4nhvl0cfvo.cloudfront.net （公開画面 `/`、入力画面 `/admin/`）

## 動かし方

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
ADMIN_PASSWORD=好きなパスワード uvicorn app.main:app --reload --port 8000
```

公開画面は http://localhost:8000/ 、社内画面は http://localhost:8000/admin/ （ユーザー名 `teamc`）。AWS なしでも動きます（AI はルールで代わりに動く）。AWS への載せ方・仮に決めたことは [`docs/setup.md`](docs/setup.md) を見てください。

## フォルダ

| パス | 内容 |
| --- | --- |
| `app/` | サーバー（FastAPI）。`main.py` が画面と API、`logic.py` がルール、`ai.py` が Bedrock とルールによる代替 |
| `web/public/` | 公開画面（TOP・メンバー図鑑・成長タイムライン・近い先輩診断） |
| `web/admin/` | 社内画面（入力ハブ・AI候補の承認・強みマップ・公開設定） |
| `tests/` | ルールのテスト（`pytest -q`） |
| `docs/setup.md` | 動かし方・AWS への載せ方・仮に決めたこと |
| `docs/requirements.md` | 要件の要点（2026-12-18 14:50 時点） |
| `mock/` | モックの写し（2026-12-18 14:50 時点）。`*.dc.html` が画面、`canvas.json` がページ構成 |
| `mock/theme/york.css` | 採用サイト風テーマ（VOLTMIND の青・水色・ミント・紫） |
| `archive/2026-12-18-am/` | 午前の要件定義書とモック（9画面）。参考用 |

## モックの画面

| ページ | ファイル | 画面 |
| --- | --- | --- |
| 公開側 | `Main.dc.html`（`MainVolt` / `MainMind` / `MainRun` / `MainRobot` はTOPの別案） | TOP |
| 公開側 | `Members.dc.html` | メンバー図鑑 |
| 公開側 | `Timeline.dc.html` | 成長タイムライン |
| 公開側 | `Match.dc.html` | 近い先輩診断 |
| 公開側 | `Ranking.dc.html` | ランキング推移（非表示に決定） |
| 社内側 | `InHub.dc.html` / `InHubAll.dc.html` | 入力ハブ（上長画面／誰でも画面） |
| 社内側 | `InApprove.dc.html` | AI 候補の承認（載せる／載せない） |
| 社内側 | `InGap.dc.html` | 強みマップと採用提案 |
| 社内側 | `InPublish.dc.html` | 公開設定・マスキング |
| 採用サイト風テーマ案 | `YMain` / `YMembers` / `YTimeline` / `YMatch` | 公開側4画面にテーマを当てた複製。TOPのGROWTHはキャリアラダー |
| 採用サイト風テーマ案 | `ContentsA〜C` / `GrowthA〜C` | CONTENTS・GROWTH の見せ方の案 |

`.dc.html` は Claude のデザインキャンバス用の形式です。ブラウザで直接開いても完全には表示されません。見た目は上のモックのリンクで確認してください。

## 守ること

- 使うクラウドは AWS だけ（東京リージョン）。AI は Amazon Bedrock だけ
- AWS には SSO で入る。アクセスキーは発行もコミットもしない
- `.env`・認証情報・音声ファイルはコミットしない（`.gitignore` で除外済み）
- データはすべてダミー。本番の個人情報・機密データは入れない
- このリポジトリは Private のまま
