// Imara Docs: mobile navigation, copy buttons, on-this-page highlight and search.
(() => {
  const body = document.body;
  const menu = document.querySelector(".menu");
  const side = document.querySelector(".side");
  const setNav = (open) => {
    body.classList.toggle("nav-open", open);
    if (menu) {
      menu.setAttribute("aria-expanded", String(open));
      menu.setAttribute("aria-label", open ? "Close navigation" : "Open navigation");
    }
  };
  if (menu) menu.addEventListener("click", () => setNav(!body.classList.contains("nav-open")));
  document.addEventListener("click", (event) => {
    if (body.classList.contains("nav-open") && side && !side.contains(event.target) && !menu.contains(event.target)) setNav(false);
  });
  const current = side && side.querySelector('[aria-current="page"]');
  if (current) current.scrollIntoView({ block: "center" });

  for (const pre of document.querySelectorAll("article pre")) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "copy";
    button.textContent = "Copy";
    button.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(pre.querySelector("code")?.innerText ?? pre.innerText);
        button.textContent = "Copied";
      } catch {
        button.textContent = "Select and copy";
      }
      setTimeout(() => { button.textContent = "Copy"; }, 1600);
    });
    pre.appendChild(button);
  }

  const tocLinks = [...document.querySelectorAll(".toc a")];
  if (tocLinks.length && "IntersectionObserver" in window) {
    const byId = new Map(tocLinks.map((a) => [decodeURIComponent(a.hash.slice(1)), a]));
    const visible = new Set();
    const observer = new IntersectionObserver((entries) => {
      for (const entry of entries) {
        if (entry.isIntersecting) visible.add(entry.target.id);
        else visible.delete(entry.target.id);
      }
      const headings = [...byId.keys()].map((id) => document.getElementById(id)).filter(Boolean);
      const active = headings.find((h) => visible.has(h.id)) ?? headings.filter((h) => h.getBoundingClientRect().top < 120).pop();
      for (const a of tocLinks) a.classList.toggle("active", Boolean(active) && byId.get(active.id) === a);
    }, { rootMargin: "-70px 0px -65% 0px" });
    for (const id of byId.keys()) {
      const heading = document.getElementById(id);
      if (heading) observer.observe(heading);
    }
  }

  const dialog = document.querySelector(".search");
  const input = dialog && dialog.querySelector("input");
  const list = dialog && dialog.querySelector(".results");
  if (!dialog || !input || !list) return;
  let index = null;
  let selected = 0;
  let lastFocus = null;
  const escape = (text) => text.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const highlight = (text, terms) => {
    let out = escape(text);
    for (const term of terms) out = out.replace(new RegExp("(" + term.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + ")", "gi"), "<mark>$1</mark>");
    return out;
  };
  const snippet = (text, terms) => {
    const lower = text.toLowerCase();
    const at = Math.max(0, Math.min(...terms.map((t) => { const i = lower.indexOf(t); return i < 0 ? Infinity : i; })));
    const start = Number.isFinite(at) ? Math.max(0, at - 50) : 0;
    return (start > 0 ? "…" : "") + text.slice(start, start + 150) + (text.length > start + 150 ? "…" : "");
  };
  const load = async () => {
    if (index) return index;
    const response = await fetch("/docs/search.json");
    index = await response.json();
    return index;
  };
  const search = (query) => {
    const terms = query.toLowerCase().split(/\s+/).filter((t) => t.length > 0);
    if (!terms.length) return [];
    const hits = [];
    for (const page of index) {
      const title = page.t.toLowerCase(), text = page.x.toLowerCase(), desc = page.d.toLowerCase();
      if (!terms.every((t) => title.includes(t) || text.includes(t) || desc.includes(t) || page.h.some(([h]) => h.toLowerCase().includes(t)))) continue;
      let score = 0;
      for (const t of terms) {
        if (title.includes(t)) score += 10;
        if (desc.includes(t)) score += 3;
        score += Math.min(5, text.split(t).length - 1);
      }
      const heading = page.h.find(([h]) => terms.some((t) => h.toLowerCase().includes(t)));
      if (heading) score += 4;
      hits.push({ page, heading, score });
    }
    return hits.sort((a, b) => b.score - a.score).slice(0, 12).map(({ page, heading }) => ({
      href: page.u + (heading ? "#" + heading[1] : ""),
      title: page.t + (heading && heading[0] !== page.t ? " › " + heading[0] : ""),
      group: page.g,
      text: snippet(page.x, terms),
      terms,
    }));
  };
  const render = () => {
    const query = input.value.trim();
    if (!query) { list.innerHTML = '<li class="empty">Type to search every page. Try “liquidation”, “Adena” or “payments”.</li>'; return; }
    const results = search(query);
    selected = 0;
    list.innerHTML = results.length
      ? results.map((r, i) => '<li><a role="option" href="' + r.href + '" aria-selected="' + (i === 0) + '"><b>' + highlight(r.title, r.terms) + "</b><small>" + escape(r.group) + " · " + highlight(r.text, r.terms) + "</small></a></li>").join("")
      : '<li class="empty">No results for “' + escape(query) + "”.</li>";
  };
  const open = async () => {
    lastFocus = document.activeElement;
    dialog.hidden = false;
    input.focus();
    try { await load(); render(); } catch { list.innerHTML = '<li class="empty">Search is unavailable right now. Use the menu instead.</li>'; }
  };
  const close = () => {
    dialog.hidden = true;
    if (lastFocus && lastFocus.focus) lastFocus.focus();
  };
  for (const button of document.querySelectorAll(".search-open")) button.addEventListener("click", open);
  dialog.addEventListener("click", (event) => { if (event.target === dialog) close(); });
  input.addEventListener("input", () => { if (index) render(); });
  input.addEventListener("keydown", (event) => {
    const links = [...list.querySelectorAll("a")];
    if (event.key === "Escape") { event.preventDefault(); close(); }
    else if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      if (!links.length) return;
      selected = (selected + (event.key === "ArrowDown" ? 1 : -1) + links.length) % links.length;
      links.forEach((a, i) => a.setAttribute("aria-selected", String(i === selected)));
      links[selected].scrollIntoView({ block: "nearest" });
    } else if (event.key === "Enter" && links[selected]) {
      event.preventDefault();
      location.href = links[selected].href;
    }
  });
  list.addEventListener("click", (event) => { if (event.target.closest("a")) dialog.hidden = true; });
  document.addEventListener("keydown", (event) => {
    const typing = /^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement?.tagName ?? "");
    if ((event.key === "/" && !typing) || (event.key.toLowerCase() === "k" && (event.metaKey || event.ctrlKey))) {
      event.preventDefault();
      void open();
    }
  });
})();
