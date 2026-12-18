"""要件の「決まっていること」を守れているかを確かめるテスト（USE_AWS=0 で動く）。"""
import importlib

import pytest
from fastapi.testclient import TestClient

AUTH = ("teamc", "pw")


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    monkeypatch.setenv("ADMIN_PASSWORD", "pw")
    monkeypatch.setenv("USE_AWS", "0")
    from app import config, main
    importlib.reload(config)
    importlib.reload(main)
    return TestClient(main.app)


def test_admin_needs_basic_auth(client):
    assert client.get("/admin/").status_code == 401
    assert client.get("/admin/api/members").status_code == 401
    assert client.get("/admin/api/members", auth=AUTH).status_code == 200


def test_public_has_no_internal_data(client):
    body = client.get("/api/members").text
    for secret in ["山田 花子", "株式会社サンプル物流", "配送最適化PJ", "佐藤部長", "real_name", "speaker_id"]:
        assert secret not in body
    assert len(client.get("/api/members").json()) == 19


def test_public_has_no_admin_api(client):
    assert client.get("/api/candidates").status_code in (404, 405)


def test_cannot_talk_about_yourself(client):
    client.post("/admin/api/me", json={"id": "B"}, auth=AUTH)
    r = client.post("/admin/api/candidates", auth=AUTH, json={"target_id": "B", "mode": "peer",
                    "strengths": [{"category": "AI活用", "evidence": "x", "confidence": .9}]})
    assert r.status_code == 400


def test_manager_screen_only_reports(client):
    r = client.post("/admin/api/candidates", auth=AUTH, cookies={"vm_persona": "B"}, json={
        "target_id": "O", "mode": "manager", "strengths": [{"category": "AI活用", "evidence": "x"}]})
    assert r.status_code == 400


def test_monthly_cap_three(client):
    s = [{"category": "AI活用", "tag": "t", "evidence": f"e{i}", "confidence": .9} for i in range(5)]
    r = client.post("/admin/api/candidates", auth=AUTH, cookies={"vm_persona": "G"},
                    json={"target_id": "N", "mode": "peer", "strengths": s}).json()
    assert [c["counted"] for c in r["created"]] == [True, True, True, False, False]


def test_evidence_must_be_original_words(client):
    from app import ai
    members = client.get("/admin/api/members", auth=AUTH).json()
    full = [{"id": m["id"], "display": m["display"], "role": m["role"]} for m in members]
    text = "社員Aは論点を表にまとめて共有してくれました。それで要件が固まりました。"
    data = {"target_id": "A", "strengths": [
        {"category": "企画・要件定義", "tag": "a", "evidence": "論点を表にまとめて共有してくれました", "confidence": .9},
        {"category": "企画・要件定義", "tag": "b", "evidence": "とても優秀で頼りになる", "confidence": .9},
        {"category": "存在しない分類", "tag": "c", "evidence": "要件が固まりました", "confidence": .9}]}
    out = ai._validate(data, text, full, None, "B")
    assert [s["evidence"] for s in out["strengths"]] == ["論点を表にまとめて共有してくれました"]


def test_only_strengths(client):
    r = client.post("/admin/api/organize", auth=AUTH, json={
        "transcript": "社員Aは資料のミスが多い。でも論点を表にまとめてくれて要件が固まりました。", "target_id": "A"}).json()
    assert all("ミス" not in s["evidence"] for s in r["strengths"])


def test_approve_flow_and_publish(client):
    c = client.get("/admin/api/candidates", auth=AUTH).json()
    c01 = next(x for x in c if x["id"] == "C-01")
    # 本人以外は選べない
    assert client.post("/admin/api/candidates/C-01/decide", auth=AUTH, cookies={"vm_persona": "B"},
                       json={"decision": "ok"}).status_code == 403
    before = client.get("/api/members/VM_A").json()["scores"][c01["category"]]
    r = client.post("/admin/api/candidates/C-01/decide", auth=AUTH, cookies={"vm_persona": "A"}, json={"decision": "ok"})
    assert r.json()["status"] == "ok"
    # 公開し直すまで公開側は前のまま
    assert client.get("/api/members/VM_A").json()["scores"][c01["category"]] == before
    client.post("/admin/api/publish/A", auth=AUTH, json={"fields": {"display": True, "scores": True, "intro": False}})
    pub = client.get("/api/members/VM_A").json()
    assert pub["scores"][c01["category"]] == before + 3
    assert pub["intro"] == "" and pub["timeline"] is None


def test_uncounted_candidate_does_not_raise_score(client):
    before = client.get("/admin/api/publish/B", auth=AUTH).json()
    client.post("/admin/api/candidates/C-04/decide", auth=AUTH, cookies={"vm_persona": "B"}, json={"decision": "ok"})
    after = client.get("/admin/api/publish/B", auth=AUTH).json()
    assert after["dirty"] is False and before["dirty"] is False


def test_match_and_site(client):
    r = client.post("/api/match", json={"want": "顧客と話しながら要件を形にしたい", "exps": ["資料作成"]}).json()
    assert len(r["people"]) == 3 and r["roadmap"]["name"]
    assert client.get("/api/site").json()["members"] == 19


def test_public_voice_demo_without_aws(client):
    r = client.post("/api/voice", data={"field": "before"}).json()
    assert r["status"] == "COMPLETED" and "営業事務" in r["transcript"]
    # AWS を使わないときは、ジョブを問い合わせる口は開かない
    assert client.get("/api/voice/vm-pub-abc").status_code == 404


def test_ladder_matches_member_book_teams(client):
    ladder = client.get("/api/ladder").json()
    assert list(ladder) == ["営業チーム", "FDEチーム", "案件管理チーム", "広報・マーケティングチーム", "管理チーム（総務など）"]
    for rungs in ladder.values():
        assert [r["from"] for r in rungs] == [0, 3, 6, 12, 18]
        assert all(r["title"] and r["skills"] for r in rungs)
