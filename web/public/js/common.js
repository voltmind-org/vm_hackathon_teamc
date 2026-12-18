/* 公開側・社内側で共通の部品。
 * 画面のデータは必ず api() を通して取る。window.API_BASE が空なら MOCK（mock.js）、URL が入っていれば fetch。
 */
(function () {
  /* メンバーのイラスト画像の置き場所（公開側・社内側どちらから読んでも同じ場所を指す） */
  const IMG_BASE = new URL('../img/members/', document.currentScript ? document.currentScript.src : location.href).href;
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

  async function api(path, opts = {}) {
    const base = window.API_BASE || '';
    if (!base) {
      if (!window.MOCK_API) throw new Error('MOCK が読み込まれていません');
      return window.MOCK_API(path, opts);
    }
    const init = { method: opts.method || 'GET', headers: {}, credentials: 'same-origin' };
    if (opts.form) init.body = opts.form;
    else if (opts.body !== undefined) { init.body = JSON.stringify(opts.body); init.headers['Content-Type'] = 'application/json'; }
    const res = await fetch(base + path, init);
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.detail || `エラーが起きました（${res.status}）`);
    return data;
  }

  /* キャラクターイラスト（ネコ）。メンバーごとに色と模様を変える。顔写真は使わない */
  const PAL = [['#3EEBC2', '#0C235E'], ['#00B4FF', '#0C235E'], ['#2C57C8', '#fff'], ['#8F8CF4', '#fff'], ['#8FC8F5', '#0C235E'], ['#B7B3FF', '#0C235E']];
  function cat(code, cls = 'avatar') {
    const id = String(code || '').slice(-1);
    if (/^[A-R]$/.test(id)) {
      return `<img class="${cls}" src="${IMG_BASE}${id}.webp" alt="${esc(code)}のキャラクターイラスト" width="360" height="360">`;
    }
    const k = (code || 'X').charCodeAt(code.length - 1) || 0;
    const [bg, fg] = PAL[k % PAL.length];
    const fur = ['#FFE7C7', '#F4F4F4', '#D9B38C', '#9A9A9A', '#F7D27A', '#4A4A4A'][k % 6];
    const dark = fur === '#4A4A4A' || fur === '#9A9A9A';
    const eye = dark ? '#FFF6B8' : '#0C235E';
    const stripe = k % 3 === 0 ? `<path d="M88 62q12 6 24 0M84 74q16 6 32 0" stroke="${dark ? '#333' : '#C9905E'}" stroke-width="4" fill="none" stroke-linecap="round"/>` : '';
    const glasses = k % 4 === 1 ? `<g stroke="${fg === '#fff' ? '#0C235E' : fg}" stroke-width="3" fill="none"><circle cx="82" cy="104" r="11"/><circle cx="118" cy="104" r="11"/><path d="M93 104h14"/></g>` : '';
    return `<svg class="${cls}" viewBox="0 0 200 200" role="img" aria-label="${esc(code)}のキャラクターイラスト">
<rect width="200" height="200" rx="28" fill="${bg}"/>
<circle cx="100" cy="210" r="78" fill="${fur}"/>
<path d="M52 60 L66 20 L92 52 Z M148 60 L134 20 L108 52 Z" fill="${fur}"/>
<path d="M60 54 L68 32 L82 50 Z M140 54 L132 32 L118 50 Z" fill="#F7A8B8"/>
<ellipse cx="100" cy="104" rx="56" ry="50" fill="${fur}"/>${stripe}
<circle cx="82" cy="104" r="6" fill="${eye}"/><circle cx="118" cy="104" r="6" fill="${eye}"/>${glasses}
<path d="M95 120 L105 120 L100 126 Z" fill="#E77A8F"/>
<path d="M100 126 q-6 8 -14 4 M100 126 q6 8 14 4" stroke="${dark ? '#eee' : '#0C235E'}" stroke-width="2.5" fill="none" stroke-linecap="round"/>
<path d="M60 116 h-24 M60 124 h-22 M140 116 h24 M140 124 h22" stroke="${dark ? '#ddd' : '#9AA3B5'}" stroke-width="2" stroke-linecap="round"/>
</svg>`;
  }


  /* モック（公開側 P2〜P4）と同じ見せ方：5チーム・チームごとの主力5つ・Lv1〜5・掛け算の力 */
  const TEAMS = ['営業チーム', 'FDEチーム', '案件管理チーム', '広報・マーケティングチーム', '管理チーム（総務など）'];
  const TEAM_OF = { A: '営業チーム', B: '案件管理チーム', C: 'FDEチーム', D: 'FDEチーム', E: '広報・マーケティングチーム', F: '営業チーム', G: 'FDEチーム', H: 'FDEチーム', I: '広報・マーケティングチーム', J: 'FDEチーム', K: '案件管理チーム', L: '管理チーム（総務など）', M: 'FDEチーム', N: 'FDEチーム', O: 'FDEチーム', P: '営業チーム', Q: '案件管理チーム', R: 'FDEチーム' };
  const SKILLS = { '営業チーム': ['顧客の本音を引き出す', '提案を組み立てる', '案件を前に進める', 'AIを提案に活かす', '伝わる資料をつくる'], 'FDEチーム': ['ヒアリングから要件を固める', 'AIで仕組みをつくる', '動くものにして届ける', '顧客と直接やりとりする', '仲間を助ける・教える'], '案件管理チーム': ['案件全体を見渡す', 'リスクを先回りする', '人と予算を整える', '決める場をつくる', '数字で説明する'], '広報・マーケティングチーム': ['伝わる言葉にする', '数字から打ち手を出す', '社内の事例を掘り起こす', 'SNS・記事で届ける', 'AIで制作を速める'], '管理チーム（総務など）': ['社内の困りごとを拾う', '制度・ルールを整える', '数字と契約を正確に回す', '採用・入社を支える', 'AIで事務を効率化する'] };
  const EXTRA = { A: '要件定義力 Lv4・データ分析 Lv3', D: '発信・ライティング Lv2', E: 'データ分析 Lv3', G: 'フロント開発 Lv3', K: 'AI活用 Lv3', L: 'AI活用 Lv2', P: '要件定義力 Lv2', Q: 'AI活用 Lv3' };
  const LV_NAMES = ['先輩の横で見る', '一部を任される', '小さな案件を1人で', '進行役として回す', '教える側に回る'];
  const lv = (v) => Math.max(1, Math.min(5, Math.ceil((Number(v) || 0) / 20)));
  /* メンバー1人をモックの見せ方に変える。強みスコア（10分類）の上位から、チームの主力5つの Lv を出す */
  function view(m) {
    const id = String(m.code || '').slice(-1);
    const i = Math.max(0, 'ABCDEFGHIJKLMNOPQR'.indexOf(id));
    const team = TEAM_OF[id] || 'FDEチーム';
    const sk = SKILLS[team];
    const top = (m.top || []).slice(0, 3).map((s, j) => ({ label: sk[(i + j) % 5], v: lv(s.v), cat: s.label })).sort((a, b) => b.v - a.v);
    return { id, team, skills: sk, top, extra: EXTRA[id] || '' };
  }
  /* 主力5つの Lv を、10分類のスコア（入社時と表示中の月）から出す。上位5分類をチームの5つに順に当てる */
  function mainLevels(m, scores, base) {
    const v = view(m), i = Math.max(0, 'ABCDEFGHIJKLMNOPQR'.indexOf(v.id));
    const order = Object.keys(m.scores || scores).sort((a, b) => (m.scores[b] - m.scores[a]));
    return v.skills.map((_, k) => ({ label: v.skills[(i + k) % 5], cat: order[k], now: lv(scores[order[k]]), was: lv(base[order[k]]) })).sort((a, b) => b.now - a.now);
  }

  function toast(msg) {
    const t = document.createElement('div');
    t.className = 'toast'; t.setAttribute('role', 'status'); t.textContent = msg;
    document.body.appendChild(t); setTimeout(() => t.remove(), 2600);
  }

  function mockBadge() {
    if (!window.API_BASE) {
      const b = document.createElement('div');
      b.className = 'mockbadge'; b.textContent = 'MOCK データで表示中';
      document.body.appendChild(b);
    }
  }

  const q = (name) => new URLSearchParams(location.search).get(name);

  window.TB = { api, esc, cat, toast, mockBadge, q, view, mainLevels, lv, TEAMS, SKILLS, LV_NAMES };
  document.addEventListener('DOMContentLoaded', mockBadge);
})();
