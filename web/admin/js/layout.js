/* 社内側のヘッダー。ログイン中の人（デモでは切り替え可）と、データを最初に戻すボタン */
(function () {
  const here = location.pathname.split('/').pop() || 'index.html';
  const links = [['index.html', '入力ハブ'], ['approve.html', 'AI候補の承認'], ['map.html', '強みマップ'], ['publish.html', '公開設定']];
  window.ADMIN = { me: null, members: [], ready: null };
  ADMIN.ready = new Promise((resolve) => {
    document.addEventListener('DOMContentLoaded', async () => {
      const { api, esc, toast } = TB;
      const nav = document.getElementById('nav');
      nav.outerHTML = `<header class="nav"><div class="wrap">
<a class="brand" href="index.html"><b>VOLTMIND</b><span>タレント管理（社内）</span></a>
<nav aria-label="社内メニュー"><ul>${links.map(([h, t]) => `<li><a href="${h}"${h === here ? ' aria-current="page"' : ''}>${t}</a></li>`).join('')}</ul></nav>
<label class="note" style="display:flex;gap:6px;align-items:center">ログイン中<select class="fld" id="persona" style="width:auto;padding:4px 10px"></select></label>
<button class="btn sm outline" id="reset" title="デモ用：データを最初の状態に戻す">リセット</button>
</div></header>
<div class="wrap"><p class="note" style="margin:8px 0 0">社内限定。強みだけを拾います。図鑑に載るのは、話された本人が承認したものだけです。<span id="aws"></span></p></div>`;
      document.getElementById('foot').outerHTML = '<footer><div class="wrap"><b>VOLTMIND</b><p>タレント図鑑 社内側（デモ）。人物・音声・振り返りはすべてダミーです。</p></div></footer>';
      try {
        const [me, members] = await Promise.all([api('/me'), api('/members')]);
        ADMIN.me = me; ADMIN.members = members;
        const sel = document.getElementById('persona');
        sel.innerHTML = members.map((m) => `<option value="${m.id}"${m.id === me.id ? ' selected' : ''}>${esc(m.display)}${m.is_manager ? '（上長）' : ''}</option>`).join('');
        sel.addEventListener('change', async () => { await api('/me', { method: 'POST', body: { id: sel.value } }); location.reload(); });
        document.getElementById('aws').textContent = me.aws ? '　AI：Amazon Bedrock ／ 文字起こし：Amazon Transcribe' : '　AI：ルールによる代替（USE_AWS=0）';
        document.getElementById('reset').addEventListener('click', async () => {
          if (!confirm('デモのデータを最初の状態に戻します。よろしいですか？')) return;
          await api('/reset', { method: 'POST', body: {} }); toast('最初の状態に戻しました'); setTimeout(() => location.reload(), 600);
        });
        resolve(ADMIN);
      } catch (e) { document.querySelector('main').innerHTML = `<div class="wrap"><p class="err">${esc(e.message)}</p></div>`; }
    });
  });
})();
