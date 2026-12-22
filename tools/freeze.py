#!/usr/bin/env python3
"""Freeze rendered conference pages into a self-contained static archive.

usage: freeze.py PAGES_DIR SITE_REPO GIT_REF OUT_DIR
  PAGES_DIR  rendered pages (2015/, 2016/, ...)
  SITE_REPO  the main site's git checkout; assets are read from GIT_REF in it
  OUT_DIR    receives <year>/ pages plus archive-assets/ and documents/
Needs git, cwebp, ImageMagick (convert, identify) and node.
"""
import concurrent.futures as cf, os, re, shutil, subprocess, sys
from urllib.parse import quote, unquote, urljoin, urlsplit

pages, repo, ref, out = sys.argv[1:]
HOST = "https://rubyconf.africa"
CSS_IN = ["bootstrap", "bootstrapV5", "style", "responsive", "color-switcher-design"]
BIG = 150 * 1024
git = lambda *a: subprocess.run(["git", "-C", repo, *a], capture_output=True, check=True).stdout
tree = set(filter(None, git("ls-tree", "-r", "--name-only", "-z", ref).decode().split("\0")))
used, missing, renamed = set(), set(), {}

ATTR = re.compile(r'''(\s(?:href|src|data-src|poster|data-bg|content)=)("[^"]*"|'[^']*'|[^\s>"']+)''')
URL = re.compile(r'''url\(\s*(&quot;|["']?)([^"')&]+)\1\s*\)''')


def asset(raw, base):
    """Repo path of an asset reference, or None if it is not a local asset."""
    if not raw or raw.startswith(("#", "data:", "mailto:", "tel:", "javascript:")):
        return None
    u = urlsplit(urljoin(base, raw.strip()))
    if f"{u.scheme}://{u.netloc}" != HOST:
        return None
    p = re.sub("/+", "/", unquote(u.path)).lstrip("/")
    if not p.startswith(("images/", "assets/", "webfonts/", "documents/")):
        return None
    if p in tree:
        used.add(p)
        return p
    missing.add((p, base))
    return None


def new_url(p):
    p = renamed.get(p, p)
    if p.startswith("documents/"):
        return "/" + quote(p)
    return "/archive-assets/" + quote(p.removeprefix("assets/"))


def rewrite(html, base):
    def attr(m):
        v = m[2]; q = v[0] if v[0] in "\"'" else ""
        raw = v.strip(q) if q else v
        if m[1].strip() == "content=" and not raw.startswith(HOST):
            return m[0]
        p = asset(raw, base)
        if not p: return m[0]
        return f'{m[1]}"{HOST if raw.startswith(HOST) else ""}{new_url(p)}"'
    def css(m):
        p = asset(m[2], base)
        return f"url({m[1]}{new_url(p)}{m[1]})" if p else m[0]
    return URL.sub(css, ATTR.sub(attr, html))


def put(p, dest):
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with open(dest, "wb") as f: f.write(git("show", f"{ref}:{p}"))


def store(p):
    dest = os.path.join(out, new_url(p).lstrip("/")); dest = unquote(dest)
    put(p, dest)
    if p not in shrink: return
    tmp, webp = dest + ".tmp.png", os.path.splitext(dest)[0] + ".webp"
    size = 1200 if "/speakers/" in p else 1920
    subprocess.run(["convert", dest, "-auto-orient", "-strip", "-resize", f"{size}x{size}>", tmp], check=True, stderr=subprocess.DEVNULL)
    subprocess.run(["cwebp", "-quiet", "-q", "82", tmp, "-o", webp], check=True)
    os.remove(tmp)
    if os.path.getsize(webp) < 0.8 * os.path.getsize(dest):
        os.remove(dest); return p, os.path.splitext(p)[0] + ".webp"
    os.remove(webp)


html = {}
for d, _, fs in os.walk(pages):
    for f in fs:
        path = os.path.relpath(os.path.join(d, f), pages)
        s = open(os.path.join(d, f), encoding="utf-8").read()
        s = re.sub(r'\s*<script src="https://cdnjs\.cloudflare\.com/ajax/libs/(?:html2pdf\.js|html2canvas)/[^>]*></script>', "", s)
        links = r'(?:\s*<link href="/assets/css/(?:%s)\.css" rel="stylesheet"\s*/?>)+' % "|".join(CSS_IN)
        s, n = re.subn(links, '\n\t<link href="/archive-assets/css/archive.css" rel="stylesheet" />', s)
        if n != 1: print("note: stylesheet block replaced", n, "times in", path)
        html[path] = s

for path, s in html.items(): rewrite(s, f"{HOST}/{path}")        # collect assets
social = {asset(m, HOST) for s in html.values() for m in re.findall(r'content="(%s/[^"]+)"' % HOST, s)}
size = {}
for line in git("ls-tree", "-r", "-l", ref, "images").decode().splitlines():
    meta, name = line.split("\t"); size[name.strip('"')] = int(meta.split()[3])
shrink = {p for p in used if p.lower().endswith((".png", ".jpg", ".jpeg")) and size.get(p, 0) > BIG and p not in social}
with cf.ThreadPoolExecutor(6) as ex:
    renamed.update(filter(None, ex.map(store, sorted(used))))
stems = [v for v in renamed.values()]
assert len(stems) == len(set(stems)) and not set(stems) & used, "two images would share one .webp name"

for path, s in html.items():
    dest = os.path.join(out, path); os.makedirs(os.path.dirname(dest), exist_ok=True)
    open(dest, "w", encoding="utf-8").write(rewrite(s, f"{HOST}/{path}"))

# stylesheets: trimmed and merged by css.cjs, which prints the files they need
here = os.path.dirname(os.path.abspath(__file__))
tmpcss = os.path.join(out, ".css"); os.makedirs(tmpcss)
for p in tree:
    if p.startswith("assets/css/"): put(p, os.path.join(tmpcss, os.path.basename(p)))
r = subprocess.run(["node", os.path.join(here, "css.cjs"), repo, out, tmpcss], capture_output=True, text=True)
shutil.rmtree(tmpcss)
if r.returncode: sys.exit(r.stderr)
for u in r.stdout.split():
    p = os.path.normpath("assets/css/" + unquote(u))
    if p in tree: put(p, os.path.join(out, "archive-assets", p.removeprefix("assets/")))
    else: missing.add((p, "stylesheet"))

print(f"{len(html)} pages, {len(used)} assets, {len(renamed)} images converted to webp")
print("already-broken asset references:")
for p, where in sorted(missing): print("  ", p, "<-", where)
