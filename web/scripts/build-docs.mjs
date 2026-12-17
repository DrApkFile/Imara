#!/usr/bin/env node
// Builds the static docs site at web/public/docs from web/docs-src.
// No dependencies: pages are HTML fragments wrapped in one shared layout.
//   node scripts/build-docs.mjs          write web/public/docs
//   node scripts/build-docs.mjs --check  fail if web/public/docs is out of date
import { readFileSync, writeFileSync, mkdirSync, existsSync, readdirSync, rmSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const web = join(dirname(fileURLToPath(import.meta.url)), "..");
const source = join(web, "docs-src");
const output = join(web, "public", "docs");
const repo = "https://github.com/DrApkFile/Imara";

export const escapeHTML = (text) =>
  text.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
const decode = (text) =>
  text.replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"').replace(/&#39;/g, "'")
    .replace(/&nbsp;/g, " ").replace(/&rarr;/g, "→").replace(/&times;/g, "×").replace(/&amp;/g, "&");
export const plain = (html) => decode(html.replace(/<[^>]+>/g, " ")).replace(/\s+/g, " ").trim();
export const slugify = (text) =>
  plain(text).toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "") || "section";
export const urlFor = (slug) => (slug === "index" ? "/docs/" : "/docs/" + slug + "/");

export function loadSite() {
  const nav = JSON.parse(readFileSync(join(source, "nav.json"), "utf8"));
  const pages = [];
  for (const { group, pages: entries } of nav)
    for (const [slug, title] of entries) {
      const raw = readFileSync(join(source, "pages", slug + ".html"), "utf8");
      const meta = raw.match(/^<!--\s*(\{[\s\S]*?\})\s*-->\s*/);
      if (!meta) throw Error(slug + ": missing metadata comment");
      const { description } = JSON.parse(meta[1]);
      pages.push({ slug, title, group, description, body: raw.slice(meta[0].length) });
    }
  return { nav, pages };
}

// Give every h2/h3 a stable id and collect the outline.
export function outline(body) {
  const used = new Set();
  const headings = [];
  const html = body.replace(/<h([23])(\s[^>]*)?>([\s\S]*?)<\/h\1>/g, (_, level, attrs = "", inner) => {
    const given = attrs.match(/\sid="([^"]+)"/);
    let id = given ? given[1] : slugify(inner);
    if (!given) {
      const base = id;
      for (let n = 2; used.has(id); n++) id = base + "-" + n;
    }
    used.add(id);
    headings.push({ level: Number(level), id, text: plain(inner) });
    const rest = given ? attrs : attrs + ' id="' + id + '"';
    return "<h" + level + rest + ">" + inner + '<a class="anchor" href="#' + id + '" aria-label="Link to this section">#</a></h' + level + ">";
  });
  return { html, headings };
}

function sidebar(nav, current) {
  return nav.map(({ group, pages }) =>
    '<div class="side-group"><p>' + escapeHTML(group) + "</p><ul>" +
    pages.map(([slug, title]) =>
      '<li><a href="' + urlFor(slug) + '"' + (slug === current ? ' aria-current="page"' : "") + ">" + escapeHTML(title) + "</a></li>",
    ).join("") + "</ul></div>",
  ).join("");
}

function layout(site, page, index) {
  const { html: outlined, headings } = outline(page.body);
  const html = outlined.replace(/<table>/g, '<div class="table-wrap"><table>').replace(/<\/table>/g, "</table></div>");
  const prev = site.pages[index - 1], next = site.pages[index + 1];
  const toc = headings.length
    ? '<nav class="toc" aria-label="On this page"><p>On this page</p><ul>' +
      headings.map((h) => '<li class="l' + h.level + '"><a href="#' + h.id + '">' + escapeHTML(h.text) + "</a></li>").join("") +
      "</ul></nav>"
    : "";
  const title = page.slug === "index" ? "Imara Docs" : page.title + " · Imara Docs";
  return `<!doctype html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1.0">
<meta name="theme-color" content="#163e37">
<title>${escapeHTML(title)}</title>
<meta name="description" content="${escapeHTML(page.description)}">
<meta property="og:title" content="${escapeHTML(title)}">
<meta property="og:description" content="${escapeHTML(page.description)}">
<link rel="icon" type="image/svg+xml" href="/imara.svg">
<link rel="canonical" href="https://useimara.xyz${urlFor(page.slug)}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@600;700;800&display=swap">
<link rel="stylesheet" href="/docs/docs.css">
</head>
<body>
<a class="skip-link" href="#content">Skip to content</a>
<header class="top">
  <button class="menu" type="button" aria-label="Open navigation" aria-expanded="false" aria-controls="side">
    <span></span><span></span><span></span>
  </button>
  <a class="brand" href="/docs/" aria-label="Imara Docs home">
    <span class="brand-mark"><i></i><i></i><i></i></span>
    <span>imara<span class="dot">.</span></span>
    <span class="brand-docs">Docs</span>
  </a>
  <button class="search-open" type="button" aria-label="Search the docs">
    <svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true"><circle cx="11" cy="11" r="7" fill="none" stroke="currentColor" stroke-width="2"/><path d="m20 20-3.5-3.5" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>
    <span>Search docs</span><kbd>/</kbd>
  </button>
  <nav class="top-links" aria-label="Site">
    <a href="/borrow?instance=live">Open app</a>
    <a href="${repo}" rel="noreferrer">GitHub</a>
  </nav>
</header>
<div class="shell">
  <aside class="side" id="side" aria-label="Documentation">${sidebar(site.nav, page.slug)}</aside>
  <main id="content" tabindex="-1">
    <article>
      <p class="eyebrow">${escapeHTML(page.group)}</p>
      <h1>${escapeHTML(page.slug === "index" ? "Imara documentation" : page.title)}</h1>
      <p class="lede">${escapeHTML(page.description)}</p>
${html.trim()}
      <footer class="page-foot">
        <div class="pager">
          ${prev ? '<a class="prev" href="' + urlFor(prev.slug) + '"><small>Previous</small>' + escapeHTML(prev.title) + "</a>" : "<span></span>"}
          ${next ? '<a class="next" href="' + urlFor(next.slug) + '"><small>Next</small>' + escapeHTML(next.title) + "</a>" : "<span></span>"}
        </div>
        <p class="foot-meta"><a href="${repo}/blob/main/web/docs-src/pages/${page.slug}.html" rel="noreferrer">Edit this page on GitHub</a> · Facts on these pages come from the realm source in <a href="${repo}/tree/main/gno" rel="noreferrer">gno/</a>. Unaudited software; use small amounts.</p>
      </footer>
    </article>
    ${toc}
  </main>
</div>
<div class="search" role="dialog" aria-modal="true" aria-label="Search the docs" hidden>
  <div class="search-box">
    <input type="search" placeholder="Search the docs, for example: redeem fee" aria-label="Search query" autocomplete="off" spellcheck="false">
    <ul class="results" role="listbox" aria-label="Search results"></ul>
    <p class="search-hint">Enter opens the first result · Esc closes</p>
  </div>
</div>
<script src="/docs/docs.js" defer></script>
</body>
</html>
`;
}

export function buildSite() {
  const site = loadSite();
  const files = new Map();
  const anchors = new Map();
  site.pages.forEach((page, i) => {
    const { headings, html } = outline(page.body);
    anchors.set(urlFor(page.slug), new Set([...headings.map((h) => h.id), ...[...html.matchAll(/\sid="([^"]+)"/g)].map((m) => m[1])]));
    files.set(page.slug === "index" ? "index.html" : page.slug + "/index.html", layout(site, page, i));
  });
  // Every internal docs link must point at a page and, if given, an anchor that exists.
  const problems = [];
  for (const page of site.pages)
    for (const [, href] of page.body.matchAll(/href="(\/docs\/[^"]*)"/g)) {
      const [path, hash] = href.split("#");
      const target = path.endsWith("/") ? path : path + "/";
      if (!anchors.has(target)) problems.push(page.slug + ": no page " + href);
      else if (hash && !anchors.get(target).has(hash)) problems.push(page.slug + ": no anchor " + href);
    }
  if (problems.length) throw Error("Broken docs links:\n" + problems.join("\n"));
  const search = site.pages.map((page) => {
    const { html, headings } = outline(page.body);
    return { t: page.title, g: page.group, u: urlFor(page.slug), d: page.description,
      h: headings.map((h) => [h.text, h.id]), x: plain(html.replace(/<a class="anchor"[^>]*>#<\/a>/g, "")) };
  });
  files.set("search.json", JSON.stringify(search));
  files.set("docs.css", readFileSync(join(source, "docs.css"), "utf8"));
  files.set("docs.js", readFileSync(join(source, "docs.js"), "utf8"));
  return files;
}

function listFiles(dir, prefix = "") {
  if (!existsSync(dir)) return [];
  return readdirSync(dir, { withFileTypes: true }).flatMap((entry) =>
    entry.isDirectory() ? listFiles(join(dir, entry.name), prefix + entry.name + "/") : [prefix + entry.name]);
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const files = buildSite();
  if (process.argv.includes("--check")) {
    const stale = [...files].filter(([name, text]) => !existsSync(join(output, name)) || readFileSync(join(output, name), "utf8") !== text).map(([name]) => name);
    const extra = listFiles(output).filter((name) => !files.has(name));
    if (stale.length || extra.length) {
      console.error("web/public/docs is out of date. Run: npm run docs\n" + [...stale, ...extra].join("\n"));
      process.exit(1);
    }
    console.log("docs up to date: " + files.size + " files");
  } else {
    rmSync(output, { recursive: true, force: true });
    for (const [name, text] of files) {
      mkdirSync(dirname(join(output, name)), { recursive: true });
      writeFileSync(join(output, name), text);
    }
    console.log("wrote " + files.size + " files to public/docs");
  }
}
