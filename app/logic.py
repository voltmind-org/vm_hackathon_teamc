"""画面の裏側のルール。公開側に出すデータは publish_member() が作るスナップショットだけ。"""
import datetime as dt

from . import ai, config
from .config import CATEGORIES
from .seed import LADDER, tenure_months


def _top(scores, n=3):
    return [c for c, _ in sorted(scores.items(), key=lambda kv: -kv[1])[:n]]


# ---------------------------------------------------------------- 公開（マスキング済みスナップショット）
def publish_preview(state, member):
    others = [m["display"] for m in state["members"]]
    intro = ai.mask(member["intro"], keep=others)
    voices = []
    for v in member["voices"]:
        mv = ai.mask(v["text"], keep=others)
        voices.append({"text": mv["text"], "from_role": _member(state, v["from"])["role"] if _member(state, v["from"]) else "同僚"})
    return {"intro": intro, "voices": voices}


def publish_member(state, member, fields=None, preview=None):
    f = dict(member["publish"]["fields"]) if fields is None else {k: bool(v) for k, v in fields.items()}
    p = preview or publish_preview(state, member)
    snap = {
        "code": member["code"],
        "name": member["display"] if f.get("display", True) else f"メンバー{member['id']}",
        "initials": member["initials"] if f.get("initials") else "",
        "join": member["join"] if f.get("join") else "",
        "role": member["role"] if f.get("role") else "",
        "dept": member["dept"],
        "top": [{"label": c, "v": member["scores"][c]} for c in _top(member["scores"])] if f.get("scores") else [],
        "scores": dict(member["scores"]) if f.get("scores") else {},
        "intro": p["intro"]["text"] if f.get("intro") else "",
        "voices": p["voices"] if f.get("voices") else [],
        "timeline": {
            "start_scores": member["start_scores"],
            "milestones": member["milestones"],
            "months": tenure_months(member["join"]),
        } if f.get("timeline") and f.get("scores") else None,
    }
    member["publish"] = {"fields": f, "status": "published", "dirty": False, "snapshot": snap,
                         "published_at": dt.datetime.now().isoformat(timespec="seconds")}
    return snap


def publish_all_initial(state):
    for m in state["members"]:
        publish_member(state, m)


def public_members(state):
    return [m["publish"]["snapshot"] for m in state["members"] if m["publish"].get("status") == "published"]


def public_member(state, code):
    return next((s for s in public_members(state) if s["code"] == code), None)


def site_numbers(state):
    pubs = public_members(state)
    grown = [m for m in state["members"] if tenure_months(m["join"]) >= 12]
    ratio = (sum(sum(m["scores"].values()) / max(1, sum(m["start_scores"].values())) for m in grown) / len(grown)) if grown else 1
    return {"members": len(pubs), "strengths": len(CATEGORIES), "growth": round(ratio, 1),
            "new_field": 8, "note": "数値はすべてデモ用のダミーです"}


def ladder(state):
    out = {}
    for job, rungs in LADDER.items():
        out[job] = [r | {"who": (_member(state, r["who"]) or {}).get("initials", "")} for r in rungs]
    return out


# ---------------------------------------------------------------- 近い先輩診断
def match(state, want: str, exps: list[str], years: str):
    pubs = [p for p in public_members(state) if p["intro"]]
    query = f"{want} 経験: {'、'.join(exps)} 社会人経験: {years}"
    docs = [f"{p['role']} {p['intro']} 強み: {'、'.join(t['label'] for t in p['top'])} "
            + " ".join(x["text"] for x in (p.get("timeline") or {}).get("milestones", [])) for p in pubs]
    sims = ai.similarities(query, docs)
    ranked = sorted(zip(pubs, sims), key=lambda x: -x[1])[:3]
    lo, hi = min(s for _, s in ranked), max(s for _, s in ranked)
    people = [{"code": p["code"], "intro": p["intro"], "top": [t["label"] for t in p["top"]]} for p, _ in ranked]
    reasons = ai.match_reasons(query, people)
    result = []
    for i, (p, s) in enumerate(ranked):
        pct = 86 - i * 6 if hi == lo else round(60 + 28 * (s - lo) / (hi - lo))
        result.append({"code": p["code"], "name": p["name"], "join": p["join"], "role": p["role"],
                       "pct": pct, "why": reasons[p["code"]]})
    best = ranked[0][0]
    roadmap = [m for m in (best.get("timeline") or {}).get("milestones", []) if m["m"] in (3, 6, 12)]
    return {"people": result, "roadmap": {"name": best["name"], "steps": roadmap}}


# ---------------------------------------------------------------- 候補（入力ハブ → 承認）
def _member(state, mid):
    return next((m for m in state["members"] if m["id"] == mid), None)


def add_candidates(state, store, speaker_id, target_id, strengths, mode):
    speaker, target = _member(state, speaker_id), _member(state, target_id)
    if not speaker or not target:
        raise ValueError("話し手か対象のメンバーが見つかりません")
    if speaker_id == target_id:
        raise ValueError("自分については話せません")
    if mode == "manager" and target_id not in speaker["reports"]:
        raise ValueError("上長画面では、自分の部下についてだけ話せます")
    month = dt.date.today().strftime("%Y-%m")
    used = sum(1 for c in state["candidates"]
               if c["speaker_id"] == speaker_id and c["member_id"] == target_id and c["month"] == month and c["counted"])
    created = []
    for s in strengths:
        if s.get("category") not in CATEGORIES or not s.get("evidence"):
            continue
        counted = used < config.MONTHLY_CAP
        used += counted
        c = {"id": store.next_id("C"), "member_id": target_id, "speaker_id": speaker_id, "category": s["category"],
             "tag": s.get("tag", ""), "evidence": s["evidence"], "confidence": s.get("confidence", 0),
             "status": "pending", "counted": counted, "month": month,
             "created_at": dt.datetime.now().isoformat(timespec="seconds")}
        state["candidates"].append(c)
        created.append(c)
    return created


def decide(state, cid, decision):
    c = next((c for c in state["candidates"] if c["id"] == cid), None)
    if not c:
        raise KeyError(cid)
    if decision not in ("ok", "ng"):
        raise ValueError("載せる（ok）か載せない（ng）を選んでください")
    if c["status"] != "pending":
        raise ValueError("この候補はもう選び終わっています")
    c["status"] = decision
    m = _member(state, c["member_id"])
    if decision == "ok" and c["counted"]:
        m["scores"][c["category"]] = min(100, m["scores"][c["category"]] + config.APPROVE_POINT)
        m["voices"].append({"from": c["speaker_id"], "text": c["evidence"]})
        m["publish"]["dirty"] = True  # 中身が変わった。公開設定で確かめて公開し直すまで、公開側は前のまま
    return c


# ---------------------------------------------------------------- 強みマップ
def strength_map(state):
    total = len(state["members"])
    rows = []
    for c in CATEGORIES:
        holders = [m for m in state["members"] if m["scores"][c] >= config.STRONG_THRESHOLD]
        n = len(holders)
        st = "不足" if n <= 2 else ("余剰" if n >= 7 else "適正")
        by_dept = {}
        for m in holders:
            by_dept[m["dept"]] = by_dept.get(m["dept"], 0) + 1
        rows.append({"category": c, "n": n, "state": st, "by_dept": by_dept, "members": [m["display"] for m in holders]})
    return {"total": total, "threshold": config.STRONG_THRESHOLD, "rows": rows,
            "depts": sorted({m["dept"] for m in state["members"]}),
            "proposals": ai.map_proposals(rows, total)}
