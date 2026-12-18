/* 公開側の MOCK。window.API_BASE が空のとき api() がここを呼ぶ。サーバーの /api/... と同じ形で返す */
(function () {
  const bigrams = (s) => { s = s.replace(/\s/g, ''); const o = new Set(); for (let i = 0; i < s.length - 1; i++) o.add(s.slice(i, i + 2)); return o; };
  const sim = (a, b) => { const x = bigrams(a), y = bigrams(b); let n = 0; x.forEach((g) => { if (y.has(g)) n++; }); return x.size && y.size ? n / Math.sqrt(x.size * y.size) : 0; };
  window.MOCK_API = async function (path, opts = {}) {
    const M = window.MOCK;
    await new Promise((r) => setTimeout(r, 150));
    if (path === '/site') return M.site;
    if (path === '/members') return M.members;
    if (path === '/ladder') return M.ladder;
    if (path === '/voice') {
      const DEMO = { before: '営業事務を3年やっていました。お客さんからの問い合わせ対応と、見積もりや提案資料の作成が中心です。AIはまだ触ったことがありません。',
        want: 'お客さんと話しながら、企画や要件を形にする仕事がしたいです。AIを使って提案できるようになりたいです。' };
      const f = opts.form && opts.form.get ? opts.form.get('field') : 'want';
      return { id: 'demo', status: 'COMPLETED', transcript: DEMO[f] || DEMO.want, demo: true };
    }
    if (path.startsWith('/members/')) {
      const m = M.members.find((x) => x.code === path.split('/')[2]);
      if (!m) throw new Error('公開されているメンバーが見つかりません');
      return m;
    }
    if (path === '/match') {
      const b = opts.body || {};
      const query = `${b.want || ''} 経験: ${(b.exps || []).join('、')} 社会人経験: ${b.years || ''}`;
      const ranked = M.members.filter((p) => p.intro).map((p) => {
        const doc = `${p.role} ${p.intro} 強み: ${p.top.map((t) => t.label).join('、')} ${((p.timeline || {}).milestones || []).map((x) => x.text).join(' ')}`;
        return [p, sim(query, doc)];
      }).sort((a, b) => b[1] - a[1]).slice(0, 3);
      const lo = Math.min(...ranked.map((r) => r[1])), hi = Math.max(...ranked.map((r) => r[1]));
      const people = ranked.map(([p, s], i) => ({ code: p.code, name: p.name, join: p.join, role: p.role,
        pct: hi === lo ? 86 - i * 6 : Math.round(60 + 28 * (s - lo) / (hi - lo)),
        why: `${p.top.slice(0, 2).map((t) => t.label).join('・')}が強み。${p.intro}` }));
      const best = ranked[0][0];
      return { people, roadmap: { name: best.name, steps: ((best.timeline || {}).milestones || []).filter((x) => [3, 6, 12].includes(x.m)) } };
    }
    throw new Error('MOCK にない API です: ' + path);
  };
})();
