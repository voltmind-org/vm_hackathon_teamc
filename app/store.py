"""データの保存先。ローカルは data/state.json、USE_AWS=1 なら S3 にも同じものを置く。"""
import copy
import json
import logging
import threading

from . import config
from .seed import build_state

log = logging.getLogger(__name__)
_S3_KEY = "app-state/state.json"


class Store:
    def __init__(self, path=None):
        self.path = path or (config.DATA_DIR / "state.json")
        self.lock = threading.RLock()
        self.state = self._load()

    def _load(self):
        if config.USE_AWS:
            try:
                from .aws import s3_get_json
                data = s3_get_json(_S3_KEY)
                if data:
                    return data
            except Exception:  # noqa: BLE001 - S3 が使えなくてもローカルで動かす
                log.exception("S3 から状態を読めませんでした。ローカルを使います")
        if self.path.exists():
            return json.loads(self.path.read_text(encoding="utf-8"))
        from .logic import publish_all_initial
        state = build_state()
        publish_all_initial(state)
        return state

    def save(self):
        with self.lock:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps(self.state, ensure_ascii=False, indent=1), encoding="utf-8")
            if config.USE_AWS:
                try:
                    from .aws import s3_put_json
                    s3_put_json(_S3_KEY, self.state)
                except Exception:  # noqa: BLE001
                    log.exception("S3 への保存に失敗しました（ローカルには保存済み）")

    def reset(self):
        from .logic import publish_all_initial
        with self.lock:
            self.state = build_state()
            publish_all_initial(self.state)
            self.save()

    def next_id(self, prefix):
        with self.lock:
            self.state["seq"] += 1
            return f"{prefix}-{self.state['seq']}"

    def member(self, mid):
        return next((m for m in self.state["members"] if m["id"] == mid), None)

    def snapshot(self):
        with self.lock:
            return copy.deepcopy(self.state)
