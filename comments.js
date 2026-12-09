/* Dark Interval comments: Supabase-backed, no login, posts appear at once.
   Usage: <div class="dic" data-thread="intro"></div><script src="/comments.js" defer></script>
   Change the thread later with DIC.load(el, "newthread"). */
(function () {
  const URL_ = "https://vkeefgdtjgikkxzupbsg.supabase.co/rest/v1/comments";
  const KEY = "sb_publishable_TR2bJv2RkaNLo4b6d_UqCg_USgBU8fd";
  const H = { apikey: KEY, Authorization: "Bearer " + KEY };
  const esc = s => String(s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const when = d => new Date(d).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" });

  const css = `.dic{margin-top:14px}.dic form{display:grid;gap:8px;max-width:640px}
.dic input,.dic textarea{font:inherit;font-size:15px;color:var(--ink,#e8edf3);background:var(--panel,#0e131a);border:1px solid var(--rule,#1d2633);border-radius:6px;padding:10px 12px}
.dic textarea{min-height:96px;resize:vertical}.dic input:focus,.dic textarea:focus{outline:2px solid var(--cy,#00e5ff);outline-offset:1px}
.dic .hp{position:absolute;left:-9999px;width:1px;height:1px;overflow:hidden}
.dic button{justify-self:start;font:600 14px inherit;padding:9px 16px;border-radius:6px;border:1px solid var(--cy,#00e5ff);background:transparent;color:var(--cy,#00e5ff);cursor:pointer}
.dic button:disabled{opacity:.5;cursor:default}.dic .msg{font-size:14px;color:var(--mute,#8b96a5);min-height:1.2em;margin:0}
.dic ol{list-style:none;padding:0;margin:22px 0 0;max-width:720px}.dic li{border-top:1px solid var(--rule,#1d2633);padding:14px 0}
.dic .who{font-size:14px;color:var(--mute,#8b96a5);margin:0 0 4px}.dic .who b{color:var(--ink,#e8edf3)}
.dic .body{margin:0;white-space:pre-wrap;overflow-wrap:anywhere;color:var(--ink,#e8edf3);font-size:16px;line-height:1.55}
.dic .none{color:var(--mute,#8b96a5);font-size:15px;border:0}`;
  const st = document.createElement("style"); st.textContent = css; document.head.appendChild(st);

  async function list(el, thread) {
    const ol = el.querySelector("ol");
    try {
      const r = await fetch(`${URL_}?select=name,body,created_at&page=eq.${encodeURIComponent(thread)}&order=created_at.desc&limit=200`, { headers: H });
      if (!r.ok) throw 0;
      const rows = await r.json();
      if (el.dataset.thread !== thread) return;
      ol.innerHTML = rows.length
        ? rows.map(c => `<li><p class="who"><b>${esc(c.name)}</b> · ${when(c.created_at)}</p><p class="body">${esc(c.body)}</p></li>`).join("")
        : `<li class="none">No comments yet. Be the first.</li>`;
    } catch (e) { ol.innerHTML = `<li class="none">Comments couldn't load just now.</li>`; }
  }

  function build(el) {
    const saved = localStorage.getItem("dic-name") || "";
    el.innerHTML = `<form novalidate>
<input name="name" maxlength="80" placeholder="Your name (or a nickname)" autocomplete="nickname" value="${esc(saved)}" aria-label="Name">
<textarea name="body" maxlength="3000" placeholder="Add a comment, question or source" aria-label="Comment"></textarea>
<div class="hp" aria-hidden="true"><label>Website <input name="website" tabindex="-1" autocomplete="off"></label></div>
<button type="submit">Post comment</button><p class="msg" role="status"></p></form><ol></ol>`;
    const f = el.querySelector("form"), msg = f.querySelector(".msg"), btn = f.querySelector("button");
    let last = 0;
    f.addEventListener("submit", async ev => {
      ev.preventDefault();
      const name = f.name.value.trim(), body = f.body.value.trim();
      if (f.website.value) return;                      // bots fill the hidden field
      if (!name) { msg.textContent = "Please add a name or nickname."; f.name.focus(); return; }
      if (body.length < 2) { msg.textContent = "Please write a comment first."; f.body.focus(); return; }
      if (Date.now() - last < 20000) { msg.textContent = "Please wait a few seconds before posting again."; return; }
      btn.disabled = true; msg.textContent = "Posting…";
      try {
        const r = await fetch(URL_, { method: "POST", headers: { ...H, "Content-Type": "application/json", Prefer: "return=minimal" },
          body: JSON.stringify({ page: el.dataset.thread, name, body }) });
        if (!r.ok) throw 0;
        last = Date.now(); localStorage.setItem("dic-name", name);
        f.body.value = ""; msg.textContent = "Thanks, your comment is up.";
        list(el, el.dataset.thread);
      } catch (e) { msg.textContent = "Sorry, that didn't go through. Please try again."; }
      btn.disabled = false;
    });
  }

  function load(el, thread) {
    if (!el.querySelector("form")) build(el);
    el.dataset.thread = thread;
    el.querySelector(".msg").textContent = "";
    list(el, thread);
  }
  window.DIC = { load };
  document.querySelectorAll(".dic[data-thread]").forEach(el => load(el, el.dataset.thread));
})();
