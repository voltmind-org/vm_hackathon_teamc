#!/bin/bash
# タレント図鑑を EC2 に載せる（AWS CloudShell で実行。SSO でログインした状態で使う。アクセスキーは不要）
# 使い方：CloudShell の「アクションズ → ファイルのアップロード」で talent-book.zip と deploy.sh を上げ、
#         bash deploy.sh を実行する
set -euo pipefail
REGION=ap-northeast-1
BUCKET=vm-hackathon-teamc-talent-1218
INSTANCE=i-011c4fb64d7508e46
ZIP=talent-book.zip
URL=https://drg4nhvl0cfvo.cloudfront.net

[ -f "$ZIP" ] || { echo "$ZIP が見つかりません。同じフォルダにアップロードしてください"; exit 1; }
read -r -s -p "社内画面（/admin/）のパスワードを決めて入力: " PW; echo
[ -n "$PW" ] || { echo "パスワードが空です"; exit 1; }

echo "1/3 S3 にアップロード"
aws s3 cp "$ZIP" "s3://$BUCKET/deploy/$ZIP" --region "$REGION"

echo "2/3 EC2 で取り込みと再起動"
PWB64=$(printf %s "$PW" | base64 -w0)
REMOTE=$(cat <<REMOTE_EOF
set -e
dnf install -y -q python3.11 python3.11-pip unzip >/dev/null
mkdir -p /opt/talent-book/data && cd /opt/talent-book
aws s3 cp s3://$BUCKET/deploy/$ZIP /tmp/$ZIP --region $REGION --only-show-errors
rm -rf app web && unzip -oq /tmp/$ZIP -d /opt/talent-book
[ -d .venv ] || python3.11 -m venv .venv
.venv/bin/pip install -q -r requirements.txt
umask 077
{ echo "ADMIN_USER=teamc"; echo "ADMIN_PASSWORD=\$(echo $PWB64 | base64 -d)"; echo "USE_AWS=1"; echo "AWS_REGION=$REGION"; echo "S3_BUCKET=$BUCKET"; echo "DATA_DIR=/opt/talent-book/data"; } > /opt/talent-book/.env
cat > /etc/systemd/system/talent-book.service <<UNIT
[Unit]
Description=Talent Book (team C)
After=network-online.target
[Service]
WorkingDirectory=/opt/talent-book
EnvironmentFile=/opt/talent-book/.env
ExecStart=/opt/talent-book/.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
Restart=always
[Install]
WantedBy=multi-user.target
UNIT
for u in \$(grep -l -- "8000" /etc/systemd/system/*.service 2>/dev/null | xargs -r -n1 basename); do [ "\$u" = talent-book.service ] || systemctl disable --now "\$u" || true; done
fuser -k 8000/tcp 2>/dev/null || true
systemctl daemon-reload
systemctl enable --now talent-book.service
systemctl restart talent-book.service
sleep 15
curl -s -o /dev/null -w "local / -> %{http_code}\n" http://127.0.0.1:8000/
REMOTE_EOF
)
CMD_B64=$(printf %s "$REMOTE" | base64 -w0)
CID=$(aws ssm send-command --region "$REGION" --instance-ids "$INSTANCE" \
  --document-name AWS-RunShellScript --comment "talent-book deploy" \
  --parameters "commands=[\"echo $CMD_B64 | base64 -d > /tmp/deploy-remote.sh && bash /tmp/deploy-remote.sh\"]" \
  --query Command.CommandId --output text)
echo "  コマンドID: $CID（最大3分ほど待ちます）"
aws ssm wait command-executed --region "$REGION" --command-id "$CID" --instance-id "$INSTANCE" || true
aws ssm get-command-invocation --region "$REGION" --command-id "$CID" --instance-id "$INSTANCE" \
  --query '[Status,StandardOutputContent,StandardErrorContent]' --output text

echo "3/3 CloudFront 経由で確認"
curl -s -o /dev/null -w "公開画面 $URL/ -> %{http_code}\n" "$URL/"
curl -s -o /dev/null -w "社内画面 $URL/admin/（パスワードなし。401 なら正しく守られている） -> %{http_code}\n" "$URL/admin/"
echo "完了。社内画面はユーザー名 teamc と、さきほどのパスワードで開けます。"
