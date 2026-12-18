"""タレント図鑑のサーバー。公開画面は /、社内画面は /admin/（Basic 認証）。

公開側の API（/api/...）は公開済みスナップショットだけを返し、社内用のデータや API は含めない。
"""
import base64
import logging
import secrets

from fastapi import Body, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import JSONResponse, PlainTextResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles

from . import ai, config, logic
from .store import Store

logging.basicConfig(level=logging.INFO)
app = FastAPI(title="タレント図鑑", docs_url=None, redoc_url=None, openapi_url=None)
store = Store()

DEMO_TRANSCRIPT = ("社員エーは、要望がばらばらだった最初の2回の打ち合わせのあと、論点を表にまとめて次回までに共有してくれました。"
                   "それで要件が一気に固まりました。最後の懸賞まで粘ってくれて、チームがとても助かりました。")


# ================================================================= 社内画面の Basic 認証
@app.middleware("http")
async def admin_auth(request: Request, call_next):
    if request.url.path.startswith("/admin"):
        if not config.ADMIN_PASSWORD:
            return PlainTextResponse("社内画面を開くには環境変数 ADMIN_PASSWORD を設定してください。", status_code=503)
        ok = False
        header = request.headers.get("authorization", "")
        if header.lower().startswith("basic "):
            try:
                user, _, pw = base64.b64decode(header[6:]).decode().partition(":")
                ok = secrets.compare_digest(user, config.ADMIN_USER) and secrets.compare_digest(pw, config.ADMIN_PASSWORD)
            except (ValueError, UnicodeDecodeError):
                ok = False
        if not ok:
            return Response(status_code=401, headers={"WWW-Authenticate": 'Basic realm="talent-book-admin"'})
    return await call_next(request)


def _js_config(base):
    return Response(f'window.API_BASE = {base!r};\n'.replace("'", '"'), media_type="application/javascript",
                    headers={"Cache-Control": "no-store"})


# ================================================================= 公開側 API
@app.get("/config.js")
def public_config():
    return _js_config(config.PUBLIC_API_BASE)


@app.get("/api/site")
def api_site():
    return logic.site_numbers(store.state)


@app.get("/api/members")
def api_members():
    return logic.public_members(store.state)


@app.get("/api/members/{code}")
def api_member(code: str):
    m = logic.public_member(store.state, code)
    if not m:
        raise HTTPException(404, "公開されているメンバーが見つかりません")
    return m


@app.get("/api/ladder")
def api_ladder():
    return logic.ladder(store.state)


@app.post("/api/match")
def api_match(payload: dict = Body(...)):
    want = str(payload.get("want", ""))[:500]
    if not want.strip():
        raise HTTPException(400, "やりたいことを入れてください")
    exps = [str(x)[:30] for x in (payload.get("exps") or [])][:10]
    # 入力内容は保存しない
    return logic.match(store.state, want, exps, str(payload.get("years", ""))[:20])


# 近い先輩診断の音声入力。文字にしたら音声も文字起こしも消す（入力内容は保存しない）
PUBLIC_VOICE_DEMO = {
    "before": "営業事務を3年やっていました。お客さんからの問い合わせ対応と、見積もりや提案資料の作成が中心です。AIはまだ触ったことがありません。",
    "want": "お客さんと話しながら、企画や要件を形にする仕事がしたいです。AIを使って提案できるようになりたいです。",
}
_PUB_PREFIX = "vm-pub"


@app.post("/api/voice")
async def public_voice(audio: UploadFile | None = File(None), field: str = Form("want"), demo: str = Form("0")):
    if demo == "1" or not config.USE_AWS or audio is None:
        return {"id": "demo", "status": "COMPLETED", "transcript": PUBLIC_VOICE_DEMO.get(field, PUBLIC_VOICE_DEMO["want"]), "demo": True}
    data = await audio.read()
    if len(data) > 5 * 1024 * 1024:
        raise HTTPException(413, "録音が長すぎます（最大1分）")
    from .aws import start_transcribe
    ext = (audio.filename or "voice.webm").rsplit(".", 1)[-1].lower()
    return {"id": start_transcribe(data, ext, prefix=_PUB_PREFIX), "status": "IN_PROGRESS"}


@app.get("/api/voice/{job}")
def public_voice_status(job: str):
    if not config.USE_AWS or not job.startswith(_PUB_PREFIX + "-") or len(job) > 40:
        raise HTTPException(404, "文字起こしのジョブがありません")
    from .aws import delete_voice, get_transcribe
    try:
        status, text = get_transcribe(job)
    except Exception as e:  # noqa: BLE001 - 存在しないジョブなど
        raise HTTPException(404, "文字起こしのジョブがありません") from e
    if status in ("COMPLETED", "FAILED"):
        delete_voice(job)
    return {"id": job, "status": status, "transcript": text[:1000]}


# ================================================================= 社内側 API
@app.get("/admin/config.js")
def admin_config():
    return _js_config(config.ADMIN_API_BASE)


def _me(request: Request):
    mid = request.cookies.get("vm_persona") or "B"
    m = store.member(mid) or store.member("B")
    return m


def _brief(m):
    return {"id": m["id"], "display": m["display"], "real_name": m["real_name"], "role": m["role"], "dept": m["dept"],
            "is_manager": bool(m["reports"]), "reports": m["reports"], "publish_status": m["publish"].get("status"),
            "dirty": bool(m["publish"].get("dirty"))}


@app.get("/admin/api/me")
def admin_me(request: Request):
    return _brief(_me(request)) | {"aws": config.USE_AWS}


@app.post("/admin/api/me")
def admin_set_me(payload: dict = Body(...)):
    m = store.member(str(payload.get("id", "")))
    if not m:
        raise HTTPException(404, "メンバーが見つかりません")
    res = JSONResponse(_brief(m) | {"aws": config.USE_AWS})
    res.set_cookie("vm_persona", m["id"], httponly=True, samesite="lax", path="/admin")
    return res


@app.get("/admin/api/members")
def admin_members():
    return [_brief(m) for m in store.state["members"]]


@app.post("/admin/api/voice")
async def admin_voice(audio: UploadFile | None = File(None), demo: str = Form("0")):
    """録音を受け取って文字起こしを始める。USE_AWS=0 やデモのときは見本の文字起こしを返す。"""
    if demo == "1" or not config.USE_AWS or audio is None:
        text, fixes = ai.normalize_transcript(DEMO_TRANSCRIPT)
        return {"id": "demo", "status": "COMPLETED", "transcript": text, "fixes": fixes, "demo": True}
    data = await audio.read()
    if len(data) > 15 * 1024 * 1024:
        raise HTTPException(413, "録音が長すぎます（最大2分）")
    from .aws import start_transcribe
    ext = (audio.filename or "voice.webm").rsplit(".", 1)[-1].lower()
    job = start_transcribe(data, ext)
    return {"id": job, "status": "IN_PROGRESS"}


@app.get("/admin/api/voice/{job}")
def admin_voice_status(job: str):
    if not config.USE_AWS:
        raise HTTPException(404, "文字起こしのジョブがありません")
    from .aws import get_transcribe
    status, text = get_transcribe(job)
    fixes = []
    if text:
        text, fixes = ai.normalize_transcript(text)
    return {"id": job, "status": status, "transcript": text, "fixes": fixes}


@app.post("/admin/api/organize")
def admin_organize(request: Request, payload: dict = Body(...)):
    text = str(payload.get("transcript", "")).strip()
    if not text:
        raise HTTPException(400, "文字起こしが空です")
    me = _me(request)
    target = payload.get("target_id") or None
    if target == me["id"]:
        raise HTTPException(400, "自分については話せません")
    return ai.organize(text[:4000], store.state["members"], target, me["id"])


@app.post("/admin/api/candidates")
def admin_add_candidates(request: Request, payload: dict = Body(...)):
    me = _me(request)
    with store.lock:
        try:
            created = logic.add_candidates(store.state, store, me["id"], str(payload.get("target_id", "")),
                                           payload.get("strengths") or [], str(payload.get("mode", "peer")))
        except ValueError as e:
            raise HTTPException(400, str(e)) from e
        store.save()
    return {"created": created}


def _candidate_view(c):
    m, s = store.member(c["member_id"]), store.member(c["speaker_id"])
    return c | {"member": m["display"], "speaker": s["display"]}


@app.get("/admin/api/candidates")
def admin_candidates(request: Request, mine: int = 0):
    me = _me(request)
    rows = [c for c in store.state["candidates"] if not mine or c["member_id"] == me["id"]]
    return [_candidate_view(c) for c in reversed(rows)]


@app.post("/admin/api/candidates/{cid}/decide")
def admin_decide(request: Request, cid: str, payload: dict = Body(...)):
    me = _me(request)
    with store.lock:
        c = next((c for c in store.state["candidates"] if c["id"] == cid), None)
        if not c:
            raise HTTPException(404, "候補が見つかりません")
        # 本番では話された本人だけが選べる。デモでは全員分を選べるようにしている（payload.demo）
        if c["member_id"] != me["id"] and not payload.get("demo"):
            raise HTTPException(403, "話された本人だけが選べます")
        try:
            logic.decide(store.state, cid, str(payload.get("decision")))
        except ValueError as e:
            raise HTTPException(400, str(e)) from e
        store.save()
    return _candidate_view(c)


@app.get("/admin/api/map")
def admin_map():
    return logic.strength_map(store.state)


@app.get("/admin/api/publish/{mid}")
def admin_publish_get(mid: str):
    m = store.member(mid)
    if not m:
        raise HTTPException(404, "メンバーが見つかりません")
    p = logic.publish_preview(store.state, m)
    return {"member": _brief(m) | {"intro": m["intro"], "join": m["join"], "initials": m["initials"]},
            "fields": m["publish"]["fields"], "preview": p, "status": m["publish"].get("status"),
            "dirty": bool(m["publish"].get("dirty")), "published_at": m["publish"].get("published_at")}


@app.post("/admin/api/publish/{mid}")
def admin_publish(mid: str, payload: dict = Body(...)):
    m = store.member(mid)
    if not m:
        raise HTTPException(404, "メンバーが見つかりません")
    with store.lock:
        snap = logic.publish_member(store.state, m, payload.get("fields") or m["publish"]["fields"])
        store.save()
    return {"snapshot": snap, "published_at": m["publish"]["published_at"]}


@app.post("/admin/api/reset")
def admin_reset():
    """デモ用：データを最初の状態に戻す。"""
    store.reset()
    return {"ok": True}


# ================================================================= 画面
@app.get("/admin")
def admin_root():
    return RedirectResponse("/admin/")


# 社内画面は公開側の CSS・共通 JS を ../public/ から読む（ファイルを直接開いたときも同じパスで読める）
app.mount("/public", StaticFiles(directory=config.WEB_DIR / "public"), name="public-assets")
app.mount("/admin", StaticFiles(directory=config.WEB_DIR / "admin", html=True), name="admin")
app.mount("/", StaticFiles(directory=config.WEB_DIR / "public", html=True), name="public")
