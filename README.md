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

Changes pushed here do not go live by themselves. The main site uses one fixed commit of this repo, so to publish a change:

1. Push it to `main` here and copy the full commit SHA (`git rev-parse HEAD`).
2. In [nairuby/rubyconf.africa](https://github.com/nairuby/rubyconf.africa), open `.github/workflows/deploy.yml` and set `ref` under "Fetch archived conferences" to that SHA.
3. Open a pull request there. The change goes live when it is merged and deployed.

The deploy does the following, which you can also run by hand. Copy `site/` into the main site's build output, then add the redirects for old translated links such as `/fr/2019/`:

    python3 tools/redirects.py site OUTPUT_DIR
