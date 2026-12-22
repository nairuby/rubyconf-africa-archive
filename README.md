# RubyConf Africa archive

Finished conferences, saved as plain HTML. They look the same as they did on the main site, but need no build step.

- `site/` is what visitors see. Its folders match the live URLs, e.g. `site/2019/schedule.html` is `/2019/schedule`.
- `site/archive-assets/` holds the CSS, scripts, fonts and images the archived pages share.
- `site/documents/` holds the PDFs those pages link to.
- `data/` is the permanent record of speakers, talks and sponsors. It is not published.
- `tools/` has the scripts that made this copy. You don't need them to edit pages.

## Preview

    python3 -m http.server 8000 --directory site

Then open http://localhost:8000/2019/. Links written without `.html`, and links to the current conference, only work on the real site.

## Fix something on an old page

Edit the HTML file in `site/<year>/`. If you change a speaker or talk, make the same change in `data/<year>/`.
If you use a CSS class that no archived page used before, add its rules to `site/archive-assets/css/archive.css`, because unused rules were removed.

## Deploy

Copy `site/` into the main site's build output, then add the redirects for old translated links such as `/fr/2019/`:

    python3 tools/redirects.py site OUTPUT_DIR
