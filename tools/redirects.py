#!/usr/bin/env python3
"""Write redirect pages from old translated archive URLs to the English pages.

usage: redirects.py SITE_DIR OUT_DIR
/fr/2019/schedule goes to /2019/schedule, and the same for sw, ja and ru.
The translated copies had the same English text, so nothing is lost.
Run it on deploy; the output does not need to be committed.
"""
import pathlib, sys
from urllib.parse import quote

LANGS = ["fr", "sw", "ja", "ru"]
PAGE = """<!doctype html>
<html lang="en">
<meta charset="utf-8">
<title>Page moved</title>
<link rel="canonical" href="https://rubyconf.africa{url}">
<script>location.replace("{url}" + location.search + location.hash)</script>
<meta http-equiv="refresh" content="0; url={url}">
<p>This page is now at <a href="{url}">{url}</a>.</p>
</html>
"""

site, out = map(pathlib.Path, sys.argv[1:])
count = 0
for page in sorted(site.glob("20*/**/*.html")):
    rel = page.relative_to(site)
    path = rel.as_posix()
    url = "/" + quote(path.removesuffix("index.html") if rel.name == "index.html" else path.removesuffix(".html"))
    for lang in LANGS:
        dest = out / lang / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(PAGE.format(url=url), encoding="utf-8")
        count += 1
print(f"{count} redirect pages written")
