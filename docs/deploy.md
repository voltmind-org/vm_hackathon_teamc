# AWS への載せ替え手順（誰でもできる版）

本番：https://drg4nhvl0cfvo.cloudfront.net （公開画面 `/`、社内画面 `/admin/`）

## 必要なもの
- AWS に SSO で入れること（アカウント aws-hackathon-1218 ／ HackathonAdmin）。アクセスキーは使わない
- 社内画面のパスワード（チーム内で共有。コードやチャットには書かない）

## 手順（5分ほど）
1. 手元のリポジトリを最新にする：`git pull`
2. zip を作る：`bash scripts/make-zip.sh` → `talent-book.zip` ができる
3. AWS コンソールに SSO で入り、右上のアイコンから CloudShell を開く
4. CloudShell の「アクション → ファイルのアップロード」で `talent-book.zip` と `scripts/deploy.sh` を上げる
   - 前の `talent-book.zip` が残っていると上書きできないので、先に `mv talent-book.zip talent-book-old.zip` で名前を変える
5. `bash deploy.sh` を実行し、社内画面のパスワードを入力する
6. 最後に「公開画面 … -> 200」「社内画面 … -> 401」と出れば成功
   - 「Failed」「504」と出ても、アプリの起動待ちのことが多い。1分待って https://drg4nhvl0cfvo.cloudfront.net/ を開いて確かめる

## メンバーのデータを作り直したいとき
社内画面の右上「リセット」を押すと、`app/seed.py` の内容で最初の状態に戻る（それまでの承認・公開の結果は消える）。
