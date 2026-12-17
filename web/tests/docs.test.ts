import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";

const web = new URL("../", import.meta.url);
const read = (path: string) => readFileSync(new URL(path, web), "utf8");

describe("docs site", () => {
  it("is generated, up to date, and has no broken internal links", () => {
    // The generator throws on a broken /docs link or anchor, and --check fails on stale output.
    const out = execFileSync(process.execPath, ["scripts/build-docs.mjs", "--check"], { cwd: web, encoding: "utf8" });
    expect(out).toContain("docs up to date");
  });

  it("lists every page in navigation and search", () => {
    const nav = JSON.parse(read("docs-src/nav.json")) as { group: string; pages: [string, string][] }[];
    const slugs = nav.flatMap((g) => g.pages.map(([slug]) => slug));
    const search = JSON.parse(read("public/docs/search.json")) as { u: string }[];
    expect(search.map((s) => s.u)).toEqual(slugs.map((s) => (s === "index" ? "/docs/" : "/docs/" + s + "/")));
    const home = read("public/docs/index.html");
    for (const slug of slugs) expect(home).toContain(slug === "index" ? 'href="/docs/"' : 'href="/docs/' + slug + '/"');
  });

  it("is reachable from the app and served by Vercel", () => {
    expect(read("src/App.tsx")).toContain('href="/docs/"');
    const vercel = JSON.parse(read("vercel.json")) as { rewrites: { source: string; destination: string }[] };
    expect(vercel.rewrites).toContainEqual({ source: "/docs", destination: "/docs/index.html" });
  });
});
