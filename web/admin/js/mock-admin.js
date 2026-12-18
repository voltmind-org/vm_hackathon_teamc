/* 社内側の MOCK。window.API_BASE が空のとき（ファイルを直接開いたとき）に使う。データはブラウザの中だけで変わる */
(function () {
  const CATS = ['AI活用', '企画・要件定義', 'デザイン', 'フロント開発', 'バックエンド・インフラ', 'データ分析', 'PM・推進力', '顧客折衝・提案', 'ファシリテーション・論点整理', '発信・ライティング'];
  const pub = (window.MOCK || { members: [] }).members;
  const REPORTS = { B: ['A', 'D', 'G', 'H'], K: ['E', 'L', 'P'], J: ['C', 'N', 'R'], Q: ['I', 'M', 'O', 'F'] };
  const members = pub.map((p) => { const id = p.code.slice(5); return { id, display: p.name, real_name: '（MOCK）', role: p.role, dept: p.dept, is_manager: !!REPORTS[id], reports: REPORTS[id] || [], publish_status: 'published', dirty: false }; });
  let me = 'B', seq = 200;
  const cands = [
    ['C-01', 'A', 'B', '企画・要件定義', '論点整理', '論点を表にまとめて次回までに共有してくれました', 0.91, true],
    ['C-02', 'D', 'G', 'バックエンド・インフラ', '障害対応', '検証環境が落ちたとき、夜のうちに直してくれていた', 0.88, true],
    ['C-03', 'A', 'G', 'ファシリテーション・論点整理', '会議の進行', '打ち合わせが脱線しかけたとき、決めることを3つに絞って戻してくれた', 0.84, true],
    ['C-04', 'B', 'E', 'PM・推進力', '推進力', 'Bさんが進めてくれたから、今月も案件が回った', 0.52, false],
  ].map(([id, m, s, category, tag, evidence, confidence, counted]) => ({ id, member_id: m, speaker_id: s, category, tag, evidence, confidence, counted, status: 'pending' }));
  const disp = (id) => (members.find((m) => m.id === id) || {}).display;
  const view = (c) => Object.assign({}, c, { member: disp(c.member_id), speaker: disp(c.speaker_id) });
  const T = 'ネコ社員Aは、要望がばらばらだった最初の2回の打ち合わせのあと、論点を表にまとめて次回までに共有してくれました。それで要件が一気に固まりました。最後の検証まで粘ってくれて、チームがとても助かりました。';
  window.MOCK_API = async function (path, opts = {}) {
    await new Promise((r) => setTimeout(r, 200));
    const b = opts.body || {}, m = members.find((x) => x.id === me);
    if (path === '/me') { if (opts.method === 'POST') me = b.id; return Object.assign({}, members.find((x) => x.id === me), { aws: false }); }
    if (path === '/members') return members;
    if (path === '/reset') return { ok: true };
    if (path === '/voice') return { id: 'demo', status: 'COMPLETED', transcript: T, fixes: [{ from: '猫社員エー', to: 'ネコ社員A' }, { from: '懸賞', to: '検証' }], demo: true };
    if (path === '/organize') {
      const t = b.transcript || '';
      const s = [];
      if (t.includes('論点を表にまとめて次回までに共有してくれました')) s.push({ category: '企画・要件定義', tag: '論点整理', evidence: '論点を表にまとめて次回までに共有してくれました', confidence: 0.91 });
      if (t.includes('最後の検証まで粘ってくれて')) s.push({ category: 'PM・推進力', tag: '粘り強さ', evidence: '最後の検証まで粘ってくれて', confidence: 0.78 });
      if (t.includes('ひな形')) s.push({ category: 'ファシリテーション・論点整理', tag: '仕組み化', evidence: '次の案件でもひな形として使っています', confidence: 0.8 });
      const q = [];
      if (!t.includes('ひな形')) q.push('その表は、そのあとチームでどう使われましたか？');
      if (!t.includes('入社時')) q.push('入社したころと比べて、伸びたと感じるところはありますか？');
      return { target_id: b.target_id || (t.includes('ネコ社員A') ? 'A' : null), strengths: s, questions: q, engine: 'mock' };
    }
    if (path === '/candidates' && opts.method === 'POST') {
      if (b.target_id === me) throw new Error('自分については話せません');
      if (b.mode === 'manager' && !m.reports.includes(b.target_id)) throw new Error('上長画面では、自分の部下についてだけ話せます');
      let used = cands.filter((c) => c.speaker_id === me && c.member_id === b.target_id && c.counted).length;
      const created = (b.strengths || []).map((s) => { const counted = used < 3; used += counted ? 1 : 0; const c = Object.assign({ id: 'C-' + (++seq), member_id: b.target_id, speaker_id: me, status: 'pending', counted }, s); cands.push(c); return c; });
      return { created };
    }
    if (path.startsWith('/candidates')) {
      if (path.endsWith('/decide')) { const c = cands.find((x) => x.id === path.split('/')[2]); if (c.status !== 'pending') throw new Error('この候補はもう選び終わっています'); c.status = b.decision; return view(c); }
      const mine = path.includes('mine=1');
      return cands.filter((c) => !mine || c.member_id === me).slice().reverse().map(view);
    }
    if (path === '/map') {
      const rows = CATS.map((c) => { const hs = pub.filter((p) => (p.scores[c] || 0) >= 60); const by = {}; hs.forEach((p) => { by[p.dept] = (by[p.dept] || 0) + 1; });
        const n = hs.length; return { category: c, n, state: n <= 2 ? '不足' : n >= 7 ? '余剰' : '適正', by_dept: by, members: hs.map((p) => p.name) }; });
      const props = rows.filter((r) => r.state !== '適正').map((r) => ({ kind: r.state, category: r.category, text: r.state === '不足' ? `強みを持つ人が${r.n}名。この分野の経験者を次の採用で1名検討。` : `強みを持つ人が${r.n}名と多い。次の採用ではこの経験を必須条件から外してよい。` }));
      return { total: pub.length, threshold: 60, rows, depts: ['PM', 'エンジニア', '営業', '管理部'], proposals: props.slice(0, 3) };
    }
    if (path.startsWith('/publish/')) {
      const id = path.split('/')[2], p = pub.find((x) => x.code === 'NEKO_' + id), mm = members.find((x) => x.id === id);
      if (opts.method === 'POST') return { snapshot: p, published_at: new Date().toISOString().slice(0, 19) };
      return { member: Object.assign({}, mm, { intro: '（MOCK では社内の原文は持っていません）' + p.intro, join: p.join, initials: p.initials }),
        fields: { display: true, initials: true, join: true, role: true, scores: true, timeline: true, intro: true, voices: true },
        preview: { intro: { text: p.intro, marked: p.intro, count: 0 }, voices: p.voices }, status: 'published', dirty: false, published_at: '' };
    }
    throw new Error('MOCK にない API です: ' + path);
  };
})();
