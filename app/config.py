"""設定はすべて環境変数から読む。パスワードや鍵はコードに書かない。"""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB_DIR = ROOT / "web"
DATA_DIR = Path(os.environ.get("DATA_DIR", ROOT / "data"))

ADMIN_USER = os.environ.get("ADMIN_USER", "teamc")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")

USE_AWS = os.environ.get("USE_AWS", "0") == "1"
AWS_REGION = os.environ.get("AWS_REGION", "ap-northeast-1")
S3_BUCKET = os.environ.get("S3_BUCKET", "vm-hackathon-teamc-talent-1218")

# Bedrock のモデル（要件の「5. 技術構成」どおり）
MODEL_MAIN = os.environ.get("BEDROCK_MODEL_MAIN", "jp.anthropic.claude-sonnet-4-6")
MODEL_FAST = os.environ.get("BEDROCK_MODEL_FAST", "jp.anthropic.claude-haiku-4-5-20251001-v1:0")
MODEL_EMBED = os.environ.get("BEDROCK_MODEL_EMBED", "amazon.titan-embed-text-v2:0")

# 画面に渡す API の場所。空にすると画面は MOCK データで動く
PUBLIC_API_BASE = os.environ.get("PUBLIC_API_BASE", "/api")
ADMIN_API_BASE = os.environ.get("ADMIN_API_BASE", "/admin/api")

# 偏りへの対策：同じ話し手から同じ人へは月3件まで数える
MONTHLY_CAP = 3
# 承認された候補1件で強みスコアをいくつ上げるか（スコアの算出方法は未決のため仮）
APPROVE_POINT = 3
# 強みマップで「強みを持つ」とみなすスコア
STRONG_THRESHOLD = 60

CATEGORIES = [
    "AI活用",
    "企画・要件定義",
    "デザイン",
    "フロント開発",
    "バックエンド・インフラ",
    "データ分析",
    "PM・推進力",
    "顧客折衝・提案",
    "ファシリテーション・論点整理",
    "発信・ライティング",
]
