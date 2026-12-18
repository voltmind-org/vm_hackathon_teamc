"""AI の処理。USE_AWS=1 なら Bedrock の Claude を使い、使えないときや USE_AWS=0 のときはルールで代わりに動かす。

守ること（要件「3. 決まっていること」）
- 強みだけを拾う
- 話し方の熱量ではなく、具体的な行動と結果で判断する
- AI は人の言葉を作らない。根拠には元の発言だけを出す（文字起こしにそのまま含まれる文字列だけを通す）
"""
import json
import logging
import re
from functools import lru_cache

from . import config
from .config import CATEGORIES

log = logging.getLogger(__name__)


# ---------------------------------------------------------------- Claude（Bedrock）
@lru_cache
def _claude():
    from anthropic import AnthropicBedrock
    return AnthropicBedrock(aws_region=config.AWS_REGION)


def _ask_json(model: str, system: str, user: str, max_tokens: int = 4000):
    """Claude に JSON だけを返させて dict にする。失敗したら None（呼び出し側がルールで代わりに動く）。"""
    if not config.USE_AWS:
        return None
    import anthropic
    try:
        res = _claude().messages.create(
            model=model, max_tokens=max_tokens, system=system,
            messages=[{"role": "user", "content": user}],
        )
    except anthropic.RateLimitError:
        log.warning("Bedrock が混み合っています。ルールで代わりに処理します")
        return None
    except anthropic.APIStatusError as e:
        log.error("Bedrock がエラーを返しました: %s %s", e.status_code, e.message)
        return None
    except anthropic.APIConnectionError:
        log.exception("Bedrock につながりません")
        return None
    if res.stop_reason == "refusal":
        return None
    text = "".join(b.text for b in res.content if b.type == "text")
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except json.JSONDecodeError:
        log.warning("Claude の返答を JSON として読めませんでした")
        return None


# ---------------------------------------------------------------- 表記の直し（文字起こしの名前のゆれ）
_KANA_LETTER = {"エー": "A", "ビー": "B", "シー": "C", "ディー": "D", "イー": "E", "エフ": "F", "ジー": "G", "エイチ": "H",
                "アイ": "I", "ジェー": "J", "ケー": "K", "エル": "L", "エム": "M", "エヌ": "N", "オー": "O", "ピー": "P",
                "キュー": "Q", "アール": "R", "エス": "S"}
_FIX_WORDS = {"懸賞": "検証", "要見": "要件"}


def normalize_transcript(text: str):
    """名前と言い間違いの表記をそろえる。直した箇所の一覧も返す（画面に「AIが直した表記」として出す）。"""
    fixes = []
    pat = re.compile(r"(猫社員|ねこ社員|社員|社員)(" + "|".join(sorted(_KANA_LETTER, key=len, reverse=True)) + r"|[A-SＡ-Ｓa-s])")

    def rep(m):
        letter = m.group(2)
        letter = _KANA_LETTER.get(letter, letter.upper().translate(str.maketrans("ＡＢＣＤＥＦＧＨＩＪＫＬＭＮＯＰＱＲＳ", "ABCDEFGHIJKLMNOPQRS")))
        new = f"社員{letter}"
        if m.group(0) != new:
            fixes.append({"from": m.group(0), "to": new})
        return new

    text = pat.sub(rep, text)
    for a, b in _FIX_WORDS.items():
        if a in text:
            fixes.append({"from": a, "to": b})
            text = text.replace(a, b)
    return text, fixes


# ---------------------------------------------------------------- 強みの整理
_KEYWORDS = {
    "AI活用": ["AI", "生成AI", "プロンプト", "Claude", "モデル", "自動化"],
    "企画・要件定義": ["要件", "企画", "論点を表", "仕様", "要望"],
    "デザイン": ["デザイン", "見た目", "ビジュアル", "UI"],
    "フロント開発": ["画面", "フロント", "試作", "コンポーネント"],
    "バックエンド・インフラ": ["サーバー", "環境", "インフラ", "障害", "監視", "API", "直して"],
    "データ分析": ["データ", "数字", "分析", "集計", "グラフ"],
    "PM・推進力": ["進めて", "スケジュール", "工程", "粘", "最後まで", "回した", "回って"],
    "顧客折衝・提案": ["顧客", "お客", "提案", "本音", "交渉"],
    "ファシリテーション・論点整理": ["論点", "まとめ", "進行", "絞って", "整理", "脱線"],
    "発信・ライティング": ["記事", "資料", "書いて", "発信", "勉強会", "共有"],
}
_TAGS = {"AI活用": "AI活用", "企画・要件定義": "要件づくり", "デザイン": "見せ方", "フロント開発": "画面づくり",
         "バックエンド・インフラ": "環境づくり", "データ分析": "数字の根拠", "PM・推進力": "粘り強さ", "顧客折衝・提案": "顧客との対話",
         "ファシリテーション・論点整理": "論点整理", "発信・ライティング": "伝える力"}
_RESULT_WORDS = ["助か", "固ま", "決ま", "速く", "短く", "通", "防", "できた", "なった", "回っ", "使って"]
_NEGATIVE = ["ミス", "遅れ", "できない", "苦手", "怒", "問題があ", "困った人"]


def _sentences(text):
    return [s.strip() for s in re.split(r"(?<=[。！？\n])", text) if s.strip()]


def _detect_target(text, members, speaker_id):
    for m in members:
        if m["id"] != speaker_id and (m["display"] in text or f"{m['id']}さん" in text):
            return m["id"]
    return None


def _rule_organize(text, members, target_id, speaker_id):
    strengths = []
    for s in _sentences(text):
        if any(n in s for n in _NEGATIVE):
            continue  # 強みだけを拾う
        hits = {c: sum(k in s for k in kws) for c, kws in _KEYWORDS.items()}
        cat, n = max(hits.items(), key=lambda kv: kv[1])
        if n == 0 or any(x["category"] == cat for x in strengths):
            continue
        has_result = any(w in s for w in _RESULT_WORDS)
        conf = round(min(0.95, 0.45 + 0.15 * n + (0.2 if has_result else 0)), 2)
        quote = s.rstrip("。")
        tag = _TAGS.get(cat, cat)
        strengths.append({"category": cat, "tag": tag, "evidence": quote, "confidence": conf})
    strengths.sort(key=lambda x: -x["confidence"])
    questions = []
    if not any(w in text for w in _RESULT_WORDS):
        questions.append("そのあと、どんな結果になりましたか？誰が助かりましたか？")
    elif "使って" not in text:
        questions.append("そのやり方は、そのあとチームでどう使われましたか？")
    if "入社" not in text:
        questions.append("入社したころと比べて、伸びたと感じるところはありますか？")
    return {"target_id": target_id or _detect_target(text, members, speaker_id),
            "strengths": strengths[:3], "questions": questions[:2]}


_ORGANIZE_SYSTEM = f"""あなたは社内の「タレント図鑑」で、同僚が話した内容から強みの候補を整理する係です。
ルール:
- 強みだけを拾う。弱み・不満・評価は拾わない。
- 話し方の熱量や褒め言葉の多さではなく、具体的な行動と結果があるかで判断する。行動と結果が具体的なほど confidence を高くする。行動がなく褒め言葉だけなら拾わないか、confidence を 0.5 未満にする。
- evidence には文字起こしの中の文字列を一字一句そのまま抜き出す（言い換え・要約・つなぎ合わせは禁止）。
- category は次の10分類のどれか1つ: {"／".join(CATEGORIES)}
- tag は強みを表す短い自由タグ（10文字以内）。
- 強みは最大3つ。
- questions は、具体的な結果や入社後の伸びがわからないときに聞く追加質問。最大2問。足りていれば空配列。
- target_id は話されている人の ID。指定があればそれを使う。話し手本人は対象にしない。わからなければ null。
返答は次の形の JSON だけ:
{{"target_id": "A", "strengths": [{{"category": "...", "tag": "...", "evidence": "...", "confidence": 0.0}}], "questions": ["..."]}}"""


def organize(text, members, target_id=None, speaker_id=None):
    """文字起こしから強みの候補を作る。"""
    roster = "\n".join(f"{m['id']}: {m['display']}（{m['role']}）" for m in members)
    user = (f"メンバー一覧:\n{roster}\n\n話し手の ID: {speaker_id}\n対象の指定: {target_id or 'なし（AIにおまかせ）'}\n\n"
            f"文字起こし:\n{text}")
    data = _ask_json(config.MODEL_MAIN, _ORGANIZE_SYSTEM, user)
    source = "bedrock"
    if not data:
        data, source = _rule_organize(text, members, target_id, speaker_id), "rule"
    return _validate(data, text, members, target_id, speaker_id) | {"engine": source}


def _validate(data, text, members, target_id, speaker_id):
    ids = {m["id"] for m in members}
    tid = target_id or data.get("target_id")
    if tid not in ids or tid == speaker_id:
        tid = None
    out = []
    for s in data.get("strengths") or []:
        ev = str(s.get("evidence", "")).strip().strip("「」")
        if s.get("category") not in CATEGORIES or not ev or ev not in text:
            continue  # 元の発言にない言葉は通さない
        try:
            conf = max(0.0, min(1.0, float(s.get("confidence", 0))))
        except (TypeError, ValueError):
            conf = 0.0
        out.append({"category": s["category"], "tag": str(s.get("tag", ""))[:20], "evidence": ev, "confidence": round(conf, 2)})
    qs = [str(q) for q in (data.get("questions") or []) if str(q).strip()][:2]
    return {"target_id": tid, "strengths": out[:3], "questions": qs}


# ---------------------------------------------------------------- マスキング
_MASK_RULES = [
    (re.compile(r"(株式会社[^\sのでを、。]+|[^\sのでを、。「」]+株式会社)"), "〇〇業界の企業"),
    (re.compile(r"「[^」]*PJ」"), ""),
    (re.compile(r"[^\sのでをとに、。「」]{1,4}(部長|課長|社長|さん)"), "顧客の担当者"),
]


def _rule_mask(text):
    spans = []
    for pat, rep in _MASK_RULES:
        for m in pat.finditer(text):
            spans.append({"text": m.group(0), "to": rep})
    return spans


_MASK_SYSTEM = """社外に公開する文章から、顧客名・会社名・案件名・個人名を伏せる係です。
伏せる文字列（本文にそのまま含まれるもの）と、置きかえる言葉（例: 〇〇業界の企業／案件／顧客の担当者）を挙げてください。
社員の表示名「社員A」のような名前は伏せないでください。
返答は JSON だけ: {"spans": [{"text": "...", "to": "..."}]}"""


def mask(text: str, keep=()):
    """伏せた文章と、伏せた箇所の一覧を返す。"""
    data = _ask_json(config.MODEL_FAST, _MASK_SYSTEM, text, max_tokens=1500) if text else None
    spans = (data or {}).get("spans") if data else None
    if not isinstance(spans, list):
        spans = _rule_mask(text)
    spans = [s for s in spans if isinstance(s, dict) and s.get("text") and s["text"] in text and s["text"] not in keep]
    # 長いものから置きかえる
    out = text
    for s in sorted(spans, key=lambda s: -len(s["text"])):
        out = out.replace(s["text"], f"⟦{s['to'] if isinstance(s.get('to'), str) else '〇〇'}⟧")
    clean = out.replace("⟦", "").replace("⟧", "")
    return {"text": clean, "marked": out, "count": len({s["text"] for s in spans})}


# ---------------------------------------------------------------- 近い先輩診断
def _bigrams(s):
    s = re.sub(r"\s", "", s)
    return {s[i:i + 2] for i in range(len(s) - 1)}


def similarity_rule(query: str, doc: str) -> float:
    a, b = _bigrams(query), _bigrams(doc)
    return len(a & b) / (len(a) ** 0.5 * len(b) ** 0.5) if a and b else 0.0


def similarities(query: str, docs: list[str]) -> list[float]:
    if config.USE_AWS:
        try:
            from .aws import embed
            q = embed(query)
            return [sum(x * y for x, y in zip(q, embed(d))) for d in docs]
        except Exception:  # noqa: BLE001 - 埋め込みが使えなければルールで比べる
            log.exception("Titan Embed が使えません。ルールで比べます")
    return [similarity_rule(query, d) for d in docs]


_MATCH_SYSTEM = """採用サイトの「近い先輩診断」で、求職者に近い先輩を紹介する文を書く係です。
先輩のプロフィールにある事実だけを使い、なぜ近いかを1〜2文で書いてください。プロフィールにない経歴や出来事を作らないでください。
返答は JSON だけ: {"reasons": {"<先輩のコード>": "..."}}"""


def match_reasons(query: str, people: list[dict]) -> dict:
    profiles = "\n".join(f"{p['code']}: {p['intro']} 強み: {'、'.join(p['top'])}" for p in people)
    data = _ask_json(config.MODEL_FAST, _MATCH_SYSTEM, f"求職者の入力:\n{query}\n\n先輩:\n{profiles}", max_tokens=1500)
    reasons = (data or {}).get("reasons") or {}
    out = {}
    for p in people:
        r = reasons.get(p["code"]) if isinstance(reasons, dict) else None
        out[p["code"]] = r or f"{'・'.join(p['top'][:2])}が強み。{p['intro']}"
    return out


# ---------------------------------------------------------------- 強みマップの採用提案
_MAP_SYSTEM = """会社全体の強みの分布から、採用の方向性を提案する係です。人数の数字だけを根拠にしてください。
不足（強みを持つ人が少ない）と余剰（多い）を最大3つ、各1〜2文で。
返答は JSON だけ: {"proposals": [{"kind": "不足" または "余剰", "category": "...", "text": "..."}]}"""


def map_proposals(rows: list[dict], total: int) -> list[dict]:
    table = "\n".join(f"{r['category']}: {r['n']}人" for r in rows)
    data = _ask_json(config.MODEL_MAIN, _MAP_SYSTEM, f"メンバー {total} 名中、強みを持つ人数:\n{table}", max_tokens=1500)
    props = (data or {}).get("proposals")
    if isinstance(props, list) and props:
        return [p for p in props if isinstance(p, dict) and p.get("category") in CATEGORIES][:3]
    out = []
    for r in sorted(rows, key=lambda r: r["n"]):
        if r["state"] == "不足":
            out.append({"kind": "不足", "category": r["category"],
                        "text": f"強みを持つ人が{r['n']}名。この分野の経験者を次の採用で1名検討。"})
    for r in sorted(rows, key=lambda r: -r["n"]):
        if r["state"] == "余剰":
            out.append({"kind": "余剰", "category": r["category"],
                        "text": f"強みを持つ人が{r['n']}名と多い。次の採用ではこの経験を必須条件から外してよい。"})
    return out[:3]
