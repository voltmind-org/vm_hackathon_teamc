/* 公開側・社内側で共通の部品。
 * 画面のデータは必ず api() を通して取る。window.API_BASE が空なら MOCK（mock.js）、URL が入っていれば fetch。
 */
(function () {
  /* メンバーのイラスト画像の置き場所（公開側・社内側どちらから読んでも同じ場所を指す） */
  const IMG_BASE = new URL('../img/members/', document.currentScript ? document.currentScript.src : location.href).href;
  /* TOP とメンバー図鑑は、開いてから3回リロードすると、クレヨン風のイラストに切り替わる。次のリロードで元に戻り、また3回目で切り替わる */
  const PAGE = (location.pathname.match(/(^|\/)(index\.html)?$/) && 'top') || (/members\.html$/.test(location.pathname) && 'members') || '';
  const ON_TOP = !!PAGE; /* TOP とメンバー図鑑で、ページごとにリロード回数を数える */
  let CRAYON = false;
  if (ON_TOP) {
    try {
      const nav = (performance.getEntriesByType('navigation')[0] || {}).type;
      let n = nav === 'reload' ? Number(sessionStorage.getItem('tb_reloads_' + PAGE) || 0) + 1 : 0;
      if (n >= 3) { CRAYON = true; n = 0; }
      sessionStorage.setItem('tb_reloads_' + PAGE, String(n));
    } catch (e) { CRAYON = false; }
  }
  const IMG_DIR = CRAYON ? new URL('../members-crayon/', IMG_BASE).href : IMG_BASE;
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

  /* 公開側では、名前の代わりに苗字と名前のイニシャル（例：M.S）を出す */
  const PUBLIC_SIDE = !location.pathname.includes('/admin/');
  const useInitials = (x) => { if (x && typeof x === 'object' && x.initials) x.name = x.initials; return x; };
  async function api(path, opts = {}) {
    const data = await apiRaw(path, opts);
    if (PUBLIC_SIDE && path.startsWith('/members')) return Array.isArray(data) ? data.map(useInitials) : useInitials(data);
    return data;
  }
  async function apiRaw(path, opts = {}) {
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

  /* メンバーのイラスト。画像がない人は頭文字の丸で表す */
  function avatar(code, cls = 'avatar') {
    const id = String(code || '').slice(-1);
    if (/^[A-S]$/.test(id)) {
      return `<img class="${cls}" src="${IMG_DIR}${id}.webp"${CRAYON ? ` onerror="this.onerror=null;this.src='${IMG_BASE}${id}.webp'"` : ''} alt="" width="360" height="360">`;
    }
    return `<svg class="${cls}" viewBox="0 0 200 200" aria-hidden="true"><rect width="200" height="200" rx="100" fill="#00B4FF"/><text x="100" y="124" text-anchor="middle" font-size="72" font-weight="900" fill="#fff" font-family="Roboto,sans-serif">${esc(id || '?')}</text></svg>`;
  }


  /* モック（公開側 P2〜P4）と同じ見せ方：5チーム・チームごとの主力5つ・Lv1〜5・ほかに身についた力 */
  const TEAMS = ['FDEチーム', '営業チーム', '案件管理チーム', '広報・マーケティングチーム', '管理チーム（総務など）'];
  const TEAM_OF = { A: '営業チーム', B: '案件管理チーム', C: 'FDEチーム', D: 'FDEチーム', E: '広報・マーケティングチーム', F: '営業チーム', G: 'FDEチーム', H: 'FDEチーム', I: '広報・マーケティングチーム', J: 'FDEチーム', K: '案件管理チーム', L: '管理チーム（総務など）', M: 'FDEチーム', N: 'FDEチーム', O: 'FDEチーム', P: '営業チーム', Q: '案件管理チーム', R: 'FDEチーム', S: '営業チーム' };
  const SKILLS = { '営業チーム': ['顧客の本音を引き出す', '提案を組み立てる', '案件を前に進める', 'AIを提案に活かす', '伝わる資料をつくる'], 'FDEチーム': ['ヒアリングから要件を固める', 'AIで仕組みをつくる', '動くものにして届ける', '顧客と直接やりとりする', '仲間を助ける・教える'], '案件管理チーム': ['案件全体を見渡す', 'リスクを先回りする', '人と予算を整える', '決める場をつくる', '数字で説明する'], '広報・マーケティングチーム': ['伝わる言葉にする', '数字から打ち手を出す', '社内の事例を掘り起こす', 'SNS・記事で届ける', 'AIで制作を速める'], '管理チーム（総務など）': ['社内の困りごとを拾う', '制度・ルールを整える', '数字と契約を正確に回す', '採用・入社を支える', 'AIで事務を効率化する'] };
  const EXTRA = { A: '要件定義力 Lv4・データ分析 Lv3', D: '発信・ライティング Lv2', E: 'データ分析 Lv3', G: 'フロント開発 Lv3', K: 'AI活用 Lv3', L: 'AI活用 Lv2', P: '要件定義力 Lv2', Q: 'AI活用 Lv3' };
  const LV_NAMES = ['先輩の横で見る', '一部を任される', '小さな案件を1人で', '進行役として回す', '教える側に回る'];
  const lv = (v) => Math.max(1, Math.min(5, Math.ceil((Number(v) || 0) / 20)));
  /* メンバー1人をモックの見せ方に変える。強みスコア（10分類）の上位から、チームの主力5つの Lv を出す */
  function view(m) {
    const id = String(m.code || '').slice(-1);
    const i = Math.max(0, 'ABCDEFGHIJKLMNOPQRS'.indexOf(id));
    const team = TEAM_OF[id] || 'FDEチーム';
    const sk = SKILLS[team];
    const top = (m.top || []).slice(0, 3).map((s, j) => ({ label: sk[(i + j) % 5], v: lv(s.v), cat: s.label })).sort((a, b) => b.v - a.v);
    return { id, team, skills: sk, top, extra: EXTRA[id] || '' };
  }
  /* 主力5つの Lv を、10分類のスコア（入社時と表示中の月）から出す。上位5分類をチームの5つに順に当てる */
  function mainLevels(m, scores, base) {
    const v = view(m), i = Math.max(0, 'ABCDEFGHIJKLMNOPQRS'.indexOf(v.id));
    const order = Object.keys(m.scores || scores).sort((a, b) => (m.scores[b] - m.scores[a]));
    return v.skills.map((_, k) => ({ label: v.skills[(i + k) % 5], cat: order[k], now: lv(scores[order[k]]), was: lv(base[order[k]]) })).sort((a, b) => b.now - a.now);
  }

  /* ほかに身についた力：主力5つ以外の分類で、入社時より Lv が上がり Lv2 以上になったもの */
  function extras(m, scores, base) {
    scores = scores || m.scores || {}; base = base || ((m.timeline || {}).start_scores) || {};
    const used = new Set(mainLevels(m, scores, base).map((x) => x.cat));
    return Object.keys(scores).filter((c) => !used.has(c)).map((c) => ({ c, now: lv(scores[c]), was: lv(base[c]) }))
      .filter((x) => x.now >= 2 && x.now > x.was).sort((a, b) => b.now - a.now);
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

  window.TB = { api, esc, avatar, toast, mockBadge, q, view, mainLevels, extras, phrase, phraseAll, lv, TEAMS, SKILLS, LV_NAMES };
  /* 日本語の説明文を、言葉の途中で折り返さないよう文節ごとにまとめる（どのブラウザでも同じ見え方にする） */
  const PARTICLE = /^(は|が|を|に|で|と|の|も|へ|や|か|から|まで|より|って|ので|けど|ね|よ|な|だけ|など|ごと|には|では|とは|との|への|からの|での|にも|でも|ても|して|した|します|です|ます|ません|でした|ました|しています|ています|ている|ない|たい|れる|られる)$/;
  const CLOSE = /^[、。，．・！？!?）)」』】〕：:／/…ー〜]+$/;
  function phrase(el) {
    if (!el || el.dataset.phrased || !window.Intl || !Intl.Segmenter) return;
    const seg = new Intl.Segmenter('ja', { granularity: 'word' });
    [...el.childNodes].forEach((n) => {
      if (n.nodeType !== 3 || !n.textContent.trim()) return;
      const words = [...seg.segment(n.textContent)].map((s) => s.segment);
      const chunks = []; let cur = '', endOpen = false;
      words.forEach((w) => {
        if (/^\s+$/.test(w)) { if (cur) chunks.push(cur); chunks.push(w); cur = ''; endOpen = false; return; }
        const kanjiTail = /^[一-龯][ぁ-ゖ]*$/.test(w) && /[一-龯0-9０-９]$/.test(cur);
        const okuri = /^[ぁ-ゖ]/.test(w) && !/^[おご]/.test(w) && /[ぁ-ゖ]$/.test(cur) && (w.length <= 3 || cur.length + w.length <= 8);
        const compound = (/^[一-龯]+[ぁ-ゖ]*$/.test(w) && /[一-龯][きぎしじちりいみび]$/.test(cur)) || (/^[ぁ-ゖ]{1,3}$/.test(w) && /[一-龯]$/.test(cur));
        const attach = cur && (compound || CLOSE.test(w) || PARTICLE.test(w) || endOpen || /^[ぁ-ゖ]$/.test(w) || kanjiTail || okuri || /^[0-9０-９]+$/.test(cur));
        if (attach || !cur) cur += w;
        else { chunks.push(cur); cur = w; }
        endOpen = /[（(「『【〔]$/.test(w);
      });
      if (cur) chunks.push(cur);
      const f = document.createElement('span');
      chunks.forEach((c) => { if (/^\s+$/.test(c)) { f.appendChild(document.createTextNode(c)); return; } const s = document.createElement('span'); s.className = 'ph'; s.textContent = c; f.appendChild(s); });
      el.replaceChild(f, n);
    });
    el.dataset.phrased = '1';
  }
  function phraseAll(root) { (root || document).querySelectorAll('.lead, p.note, .head h2, h1, .entry h2, .entry > p, footer .foot-ttl').forEach(phrase); }
  document.addEventListener('DOMContentLoaded', () => { mockBadge(); phraseAll(); });
})();
