/* Dark Interval mailing-list sign-up. Posts to the Apps Script web app behind the
   "Dark Interval mailing list" Google Sheet (code in mailing-list/Code.gs).
   Usage: <div class="dsu" data-src="home"></div><script src="/signup.js" defer></script>
   It also adds a small box to the footer (.fbrand) of any page that loads it. */
(function () {
  const URL_ = "https://script.google.com/macros/s/AKfycbwek0kWfX8qJpFdjcuS_wV_bqVjCXDN24aZ5x1AXduL2Ts6ElVACi5TGObPveAdEyaK/exec";   // the web app URL ending in /exec
  const t0 = Date.now();

  const css = `.dsu{margin:14px 0 0;max-width:560px}
.dsu .dsu-h{font:600 15px "Space Grotesk",Inter,sans-serif;color:var(--ink,#e8edf3);margin:0 0 4px}
.dsu .dsu-p{font-size:14px;color:var(--mute,#8b96a5);margin:0 0 10px;line-height:1.45}
.dsu form{display:flex;gap:8px;flex-wrap:wrap}
.dsu input[type=email]{flex:1 1 220px;min-width:0;font:inherit;font-size:15px;color:var(--ink,#e8edf3);background:var(--panel,#0e131a);border:1px solid var(--rule,#1d2633);border-radius:6px;padding:9px 12px}
.dsu input[type=email]:focus{outline:2px solid var(--cy,#00e5ff);outline-offset:1px}
.dsu .hp{position:absolute;left:-9999px;width:1px;height:1px;overflow:hidden}
.dsu button{font:600 14px Inter,sans-serif;padding:9px 16px;border-radius:6px;border:1px solid var(--cy,#00e5ff);background:var(--cy,#00e5ff);color:var(--bg,#07090d);cursor:pointer}
.dsu button:disabled{opacity:.5;cursor:default}
.dsu .msg{font-size:14px;color:var(--mute,#8b96a5);min-height:1.2em;margin:8px 0 0}
.fbrand .dsu{margin-top:16px}.fbrand .dsu .dsu-h{font-size:13px;letter-spacing:.08em;text-transform:uppercase;color:var(--mute,#8b96a5)}`;
  const st = document.createElement("style"); st.textContent = css; document.head.appendChild(st);

  function build(el) {
    const small = el.closest(".fbrand");
    el.innerHTML = `<p class="dsu-h">${small ? "Updates by email" : "Follow the project by email"}</p>
<p class="dsu-p">${small ? "New chapters and Monitor changes. Not often." : "New chapters, changes to the Monitor, and the occasional question I could use help with. Not often, and you can unsubscribe any time."}</p>
<form novalidate>
<input type="email" name="email" placeholder="Your email address" autocomplete="email" required aria-label="Email address">
<input class="hp" name="website" tabindex="-1" autocomplete="off" aria-hidden="true">
<button type="submit">Sign up</button>
</form><p class="msg" role="status"></p>`;
    const f = el.querySelector("form"), msg = el.querySelector(".msg"), btn = f.querySelector("button");
    f.addEventListener("submit", e => {
      e.preventDefault();
      const email = f.email.value.trim();
      if (!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(email)) { msg.textContent = "That email address doesn't look right."; return; }
      if (!URL_) { msg.textContent = "Sign-ups open soon."; return; }
      btn.disabled = true; msg.textContent = "Signing you up…";
      const body = JSON.stringify({ email, website: f.website.value, t: Date.now() - t0, src: el.dataset.src || (small ? "footer" : "page") });
      fetch(URL_, { method: "POST", mode: "no-cors", headers: { "Content-Type": "text/plain" }, body })
        .then(() => { f.remove(); msg.textContent = "Thanks, you're on the list. A welcome email is on its way (check your spam folder if it doesn't arrive)."; })
        .catch(() => { btn.disabled = false; msg.textContent = "That didn't go through. Please try again in a moment."; });
    });
  }

  function init() {
    const fb = document.querySelector(".fbrand");
    if (fb && !fb.querySelector(".dsu")) { const d = document.createElement("div"); d.className = "dsu"; d.dataset.src = "footer"; fb.appendChild(d); }
    document.querySelectorAll(".dsu").forEach(build);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();
