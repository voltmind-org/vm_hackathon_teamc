# 動かし方・AWS への載せ方

## 1. ローカルで動かす（AWS なし）

Python 3.10 以上が必要です。

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements-dev.txt
ADMIN_PASSWORD=好きなパスワード uvicorn app.main:app --reload --port 8000
```

- 公開画面：http://localhost:8000/
- 社内画面：http://localhost:8000/admin/ （ユーザー名 `teamc`、パスワードは上で決めたもの）
- AI はルールで代わりに動き、録音は「見本の音声で試す」で試せます
- データは `data/state.json` に保存されます。社内画面右上の「リセット」で最初に戻ります

サーバーを立てずに見た目だけ確かめるなら、`web/public/index.html` や `web/admin/index.html` をブラウザで直接開いてください（`API_BASE` が空なので MOCK データで動きます。右下に「MOCK データで表示中」と出ます）。

テスト：

```bash
pytest -q
```

## 2. AWS（川中さんの EC2）で動かす

構成は要件どおり CloudFront（HTTPS）→ EC2（FastAPI が画面と API を両方返す）です。

1. EC2 にこのリポジトリを置き、上と同じく `pip install -r requirements.txt`
2. 環境変数を設定（`.env.example` を参照。`.env` はコミットしない）
   - `ADMIN_PASSWORD`：社内画面のパスワード
   - `USE_AWS=1`
   - `AWS_REGION=ap-northeast-1`、`S3_BUCKET=vm-hackathon-teamc-talent-1218`
3. 起動：`uvicorn app.main:app --host 0.0.0.0 --port 8000`（CloudFront のオリジンが向いているポートに合わせる）

認証情報は EC2 のインスタンスロール（または SSO）から自動で取られます。アクセスキーは発行もコミットもしません。

### インスタンスロールに必要な権限

| サービス | 操作 | 対象 |
| --- | --- | --- |
| S3 | `s3:GetObject` `s3:PutObject` `s3:DeleteObject` | `vm-hackathon-teamc-talent-1218/raw/voice/*`、`transcripts/*`、`app-state/*` |
| Transcribe | `transcribe:StartTranscriptionJob` `transcribe:GetTranscriptionJob` `transcribe:DeleteTranscriptionJob` | `*` |
| Bedrock | `bedrock:InvokeModel` | `jp.anthropic.claude-sonnet-4-6`、`jp.anthropic.claude-haiku-4-5-20251001-v1:0`（推論プロファイルと、その先の各リージョンの基盤モデル）、`amazon.titan-embed-text-v2:0` |

`s3:DeleteObject` と `transcribe:DeleteTranscriptionJob` は、公開ページ（近い先輩診断）の「声で入力する」で使います。文字にしたらすぐ音声と結果を消すためです。権限がなくても入力はできますが、音声が S3 に残ります。

Transcribe が文字起こし結果を S3 の `transcripts/` に書けるよう、バケットポリシーで許可が要る場合があります。

### AI の使い分け

| 処理 | モデル | 使えないとき |
| --- | --- | --- |
| 強みの整理（入力ハブ）・採用の方向性（強みマップ） | Sonnet 4.6 | ルールで代わりに動く |
| マスキング・近い先輩の理由 | Haiku 4.5 | ルールで代わりに動く |
| 近い先輩の比較 | Titan Embed v2 | 文字の重なりで比べる |

Claude は Anthropic の Python SDK（`AnthropicBedrock`）で呼びます。SDK 2.0 以降は Bedrock が Claude 4.7 以上にしか受け付けない API バージョンを送るため、`requirements.txt` で `anthropic<2` に固定しています。

## 3. 画面とデータの約束

- 画面のデータは必ず `TB.api()`（`web/public/js/common.js`）を通して取る。`config.js` の `API_BASE` が空なら MOCK、URL が入っていれば fetch
  - サーバー経由で開くと `/config.js` は `/api`、`/admin/config.js` は `/admin/api` を返す（環境変数 `PUBLIC_API_BASE` / `ADMIN_API_BASE` で変更可。空にすると MOCK）
- 公開側の API（`/api/...`）は「公開設定」で承認されたスナップショットだけを返す。社内用 API（`/admin/api/...`）は Basic 認証の内側
- 公開側の MOCK データは `python -m app.export_mock` で作り直す

## 4. 仮に決めたこと（チームで確認してください）

- 強みスコアの算出：承認された候補1件につき、その分類に +3（上限100）。月3件を超えた候補は承認しても数に入れない
- 強みマップ：スコア60以上を「強みを持つ」、2名以下を不足、7名以上を余剰
- 「ログインで決まる」部分はデモ用に、社内画面右上の「ログイン中」で人を切り替えられるようにしている。上長として登録されている人（部下がいる人）には上長画面が出る
- AI の整理結果は「強み＋根拠（元の発言そのまま）」と追加質問（最大2問）だけにした。特徴・エピソードの要約は、AI が人の言葉を作ることになるため出していない
- キャラクターイラストは仮の SVG（`common.js` の `cat()`）。本番のイラストができたら差し替える
- カジュアル面談の申し込みフォームはダミー（送信しない）
