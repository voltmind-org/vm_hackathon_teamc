/* 公開側のヘッダーとフッター。ランキング推移は出さない（12/18 決定） */
(function () {
  const here = location.pathname.split('/').pop() || 'index.html';
  const links = [['members.html', 'メンバー図鑑'], ['timeline.html', '成長タイムライン'], ['match.html', '近い先輩診断'], ['index.html#entry', 'カジュアル面談']];
  document.addEventListener('DOMContentLoaded', () => {
    const nav = document.getElementById('nav');
    if (nav) nav.outerHTML = `<header class="nav"><div class="wrap">
<a class="brand" href="index.html"><b>VOLTMIND</b><span>TALENT BOOK</span></a>
<nav aria-label="メイン"><ul>${links.map(([h, t]) => `<li><a href="${h}"${h === here ? ' aria-current="page"' : ''}${h.includes('#entry') ? ' class="cta"' : ''}>${t}</a></li>`).join('')}</ul></nav>
</div></header>`;
    const f = document.getElementById('foot');
    if (f) f.outerHTML = `<footer><div class="wrap grid g2"><div><p class="foot-ttl">応募の前に、<br>近い先輩に会いに行こう。</p><b>VOLTMIND</b><p>生成AI SI ／ 大阪・東京</p></div>
<div><p>人物はすべてキャラクターで表し、案件名・顧客名・氏名は伏せています。強みのスコアは人事評価には使いません。</p><p>人物・数値はデモ用のダミーです。© VOLTMIND Inc.</p></div></div><span class="foot-ghost" aria-hidden="true">VOLTMIND</span></footer>`;
  });
})();
