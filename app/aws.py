"""S3・Transcribe・Titan Embed の呼び出し。USE_AWS=1 のときだけ使う。

認証は SSO（aws sso login）や EC2 のロールで取れる標準の資格情報を使う。アクセスキーはコードにも .env にも書かない。
"""
import json
import logging
import uuid
from functools import lru_cache

import boto3

from . import config

log = logging.getLogger(__name__)


@lru_cache
def _client(name):
    return boto3.client(name, region_name=config.AWS_REGION)


def s3_get_json(key):
    s3 = _client("s3")
    try:
        obj = s3.get_object(Bucket=config.S3_BUCKET, Key=key)
    except s3.exceptions.NoSuchKey:
        return None
    return json.loads(obj["Body"].read())


def s3_put_json(key, data):
    _client("s3").put_object(Bucket=config.S3_BUCKET, Key=key, ContentType="application/json",
                             Body=json.dumps(data, ensure_ascii=False).encode())


_FORMATS = {"webm": "webm", "ogg": "ogg", "mp4": "mp4", "m4a": "mp4", "wav": "wav", "mp3": "mp3", "flac": "flac"}


def start_transcribe(audio: bytes, ext: str, prefix: str = "vm-teamc") -> str:
    """音声を S3 の raw/voice/ に置き、文字起こしを始める。ジョブ名を返す。"""
    ext = ext if ext in _FORMATS else "webm"
    job = f"{prefix}-{uuid.uuid4().hex[:12]}"
    key = f"raw/voice/{job}.{ext}"
    _client("s3").put_object(Bucket=config.S3_BUCKET, Key=key, Body=audio)
    _client("transcribe").start_transcription_job(
        TranscriptionJobName=job,
        LanguageCode="ja-JP",
        MediaFormat=_FORMATS[ext],
        Media={"MediaFileUri": f"s3://{config.S3_BUCKET}/{key}"},
        OutputBucketName=config.S3_BUCKET,
        OutputKey=f"transcripts/{job}.json",
    )
    return job


def get_transcribe(job: str):
    """(状態, 文字起こし) を返す。状態は IN_PROGRESS / COMPLETED / FAILED。"""
    res = _client("transcribe").get_transcription_job(TranscriptionJobName=job)["TranscriptionJob"]
    status = res["TranscriptionJobStatus"]
    if status != "COMPLETED":
        return status, ""
    data = s3_get_json(f"transcripts/{job}.json") or {}
    texts = data.get("results", {}).get("transcripts", [])
    return status, "".join(t.get("transcript", "") for t in texts).replace(" ", "")


def delete_voice(job: str):
    """公開側の音声と文字起こしを消す（入力内容は保存しない約束）。消せなくても処理は止めない。"""
    s3 = _client("s3")
    keys = [f"transcripts/{job}.json"] + [f"raw/voice/{job}.{e}" for e in set(_FORMATS.values())]
    try:
        s3.delete_objects(Bucket=config.S3_BUCKET, Delete={"Objects": [{"Key": k} for k in keys], "Quiet": True})
    except Exception:  # noqa: BLE001
        log.exception("公開側の音声を S3 から消せませんでした（%s）。権限 s3:DeleteObject を確認してください", job)
    try:
        _client("transcribe").delete_transcription_job(TranscriptionJobName=job)
    except Exception:  # noqa: BLE001
        log.warning("文字起こしジョブを消せませんでした（%s）", job)


def embed(text: str) -> list[float]:
    body = json.dumps({"inputText": text[:8000], "dimensions": 512, "normalize": True})
    res = _client("bedrock-runtime").invoke_model(modelId=config.MODEL_EMBED, body=body,
                                                  contentType="application/json", accept="application/json")
    return json.loads(res["body"].read())["embedding"]
