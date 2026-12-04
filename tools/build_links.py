"""Build midashi.app short links that redirect to the App Store with
App Store Connect campaign tokens, and stamp the same tokens on the site's
own App Store links and smart app banner.

Edit links.json, then run from the repo root:  python3 tools/build_links.py

- links:    midashi.app/<slug>    -> ct=<value>
- creators: midashi.app/c/<slug>  -> ct=creator-<slug>
- site:     ct used by the site's own badges and its smart app banner

Without a pt (provider token) the links still work; they just aren't counted.
"""
import json, os, re, glob, html

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
cfg = json.load(open(os.path.join(ROOT, "links.json")))
APP, PT = cfg["app_id"], cfg["pt"].strip()

def store_url(ct):
    if not PT:
        return f"https://apps.apple.com/app/id{APP}"
    return f"https://apps.apple.com/app/apple-store/id{APP}?pt={PT}&ct={ct}&mt=8"

def check(ct):
    assert len(ct) <= 30 and re.fullmatch(r"[a-z0-9-]+", ct), f"bad campaign token: {ct}"

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>Midashi on the App Store</title>
<meta property="og:title" content="Midashi: Real Japanese, learned for good.">
<meta property="og:description" content="A course for iPhone, from your first kana toward fluency. All of N5 is free.">
<meta property="og:image" content="https://midashi.app/img/og-2.jpg">
<meta name="twitter:card" content="summary_large_image">
<meta http-equiv="refresh" content="0; url={url}">
<link rel="icon" href="/favicon.png" type="image/png">
<link rel="stylesheet" href="/style.css">
<script>location.replace({url_js});</script>
</head>
<body>
<main class="doc">
<p class="lead">Opening Midashi on the App Store…</p>
<p><a href="{url}">Tap here if nothing happens.</a></p>
</main>
</body>
</html>
"""

def write(path, ct):
    check(ct)
    url = store_url(ct)
    os.makedirs(os.path.join(ROOT, path), exist_ok=True)
    with open(os.path.join(ROOT, path, "index.html"), "w") as f:
        f.write(PAGE.format(url=html.escape(url), url_js=json.dumps(url)))
    return url

built = {}
for slug, ct in cfg["links"].items():
    built[f"/{slug}"] = (ct, write(slug, ct))
for slug, _ in cfg["creators"].items():
    built[f"/c/{slug}"] = (f"creator-{slug}", write(os.path.join("c", slug), f"creator-{slug}"))

# The site's own App Store links and smart app banner.
page_url = store_url(cfg["site"]["page"])
banner = f"app-id={APP}"
if PT:
    banner += f", affiliate-data=pt={PT}&amp;ct={cfg['site']['banner']}"
for f in glob.glob(os.path.join(ROOT, "**", "*.html"), recursive=True):
    rel = os.path.relpath(f, ROOT)
    if any(rel == os.path.join(p[1:], "index.html") for p in built):
        continue
    s = open(f).read()
    # Swap App Store links in the markup, but leave JSON-LD script blocks with the plain URL.
    parts = re.split(r'(<script type="application/ld\+json">.*?</script>)', s, flags=re.S)
    for i in range(0, len(parts), 2):
        parts[i] = re.sub(r'https://apps\.apple\.com/app/(?:apple-store/)?id\d+(?:\?[^"]*)?', html.escape(page_url), parts[i])
    for i in range(1, len(parts), 2):
        parts[i] = re.sub(r'https://apps\.apple\.com/app/(?:apple-store/)?id\d+(?:\?[^"]*)?', f"https://apps.apple.com/app/id{APP}", parts[i])
    s2 = "".join(parts)
    s2 = re.sub(r'<meta name="apple-itunes-app" content="[^"]*">', f'<meta name="apple-itunes-app" content="{banner}">', s2)
    if s2 != s:
        open(f, "w").write(s2)

for path, (ct, url) in built.items():
    print(f"midashi.app{path:<12} ct={ct:<20} {url}")
print("provider token:", PT or "NOT SET (links redirect but aren't counted)")
