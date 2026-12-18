"""公開側の MOCK データ（web/public/js/mock-data.js）を作り直す。

使い方: python -m app.export_mock
公開済みスナップショットだけを書き出すので、社内用のデータは入らない。
"""
import json

from . import config, logic
from .seed import build_state


def main():
    state = build_state()
    logic.publish_all_initial(state)
    data = {"site": logic.site_numbers(state), "members": logic.public_members(state), "ladder": logic.ladder(state)}
    out = config.WEB_DIR / "public" / "js" / "mock-data.js"
    out.write_text("/* 自動生成：python -m app.export_mock */\nwindow.MOCK = "
                   + json.dumps(data, ensure_ascii=False, indent=1) + ";\n", encoding="utf-8")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
