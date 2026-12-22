// Merge the archive stylesheets in their original order and drop unused rules.
const fs = require("fs"), path = require("path"), { createRequire } = require("module");
const [repo, out, cssDir] = process.argv.slice(2).map((p) => path.resolve(p));
const req = createRequire(path.join(repo, "package.json"));
const { PurgeCSS } = req("purgecss"), postcss = req("postcss");
const load = (name) => {
  const root = postcss.parse(fs.readFileSync(path.join(cssDir, name), "utf8"));
  root.walkAtRules("import", (r) => {
    const target = r.params.match(/url\(["']?([^"')]+)/)[1];
    if (/^https?:/.test(target)) remote.push(r.toString() + ";");
    else r.before(load(target).nodes);
    r.remove();
  });
  return root;
};
const remote = [], names = ["bootstrap", "bootstrapV5", "style", "responsive", "color-switcher-design"];
(async () => {
  const raw = names.map((n) => load(n + ".css").toString()).join("\n");
  const [{ css }] = await new PurgeCSS().purge({
    content: [`${out}/20*/**/*.html`, `${out}/archive-assets/js/*.js`],
    css: [{ raw }],
    safelist: { greedy: [/^owl-/, /^fancybox/] },
  });
  const root = postcss.parse(css);
  root.walkComments((c) => c.remove());
  // every browser that can run these pages uses woff2/woff
  root.walkAtRules("font-face", (f) => {
    const srcs = f.nodes.filter((n) => n.prop === "src");
    const woff = srcs.flatMap((d) => postcss.list.comma(d.value)).filter((v) => /\.woff2?\b/.test(v));
    if (!woff.length) return;
    srcs.slice(1).forEach((d) => d.remove());
    srcs[0].value = [...new Set(woff)].join(", ");
  });
  fs.mkdirSync(`${out}/archive-assets/css`, { recursive: true });
  const text = remote.join("\n") + "\n" + root.toString().replace(/\n\s*\n+/g, "\n");
  // images/ and webfonts/ sit beside css/ in the archive, not two levels up
  fs.writeFileSync(`${out}/archive-assets/css/archive.css`, text.replace(/(url\(\s*["']?)\.\.\/\.\.\//g, "$1../"));
  const urls = [...text.matchAll(/url\(\s*["']?([^"')]+)/g)].map((m) => m[1]).filter((u) => !/^(data:|https?:|#)/.test(u));
  console.log([...new Set(urls.map((u) => u.replace(/[?#].*/, "")))].join("\n"));
})().catch((e) => { console.error(e); process.exit(1); });
