#!/usr/bin/env python3
from pathlib import Path
import json, re, html, shutil

root = Path("site")
template = root / "kak-podgotovit-chertezh-dlya-tokarya" / "index.html"
if not template.exists():
    raise SystemExit("Template page is missing; refusing to publish unstyled articles")
source = template.read_text(encoding="utf-8")
items = json.loads(Path("scripts/new_articles.json").read_text(encoding="utf-8"))
pattern = r'(<div class="entry-content[^"]*"[^>]*>).*?(</div></div></div></div></div></div><div class="wp-block wp-block-kubio-row)'
for item in items:
    slug, title, description = item["slug"], item["title"], item["description"]
    body = Path("scripts/articles", item["file"]).read_text(encoding="utf-8")
    updated, count = re.subn(pattern, lambda match: match.group(1) + body + match.group(2), source, count=1, flags=re.S)
    if count != 1:
        raise SystemExit(f"Could not safely locate article content container for {slug}")
    url = "https://ipkorotkov.ru/" + slug + "/"
    updated = re.sub(r"<title>.*?</title>", lambda _: f"<title>{html.escape(title)}</title>", updated, count=1, flags=re.S)
    updated = re.sub(r'<meta name="description" content="[^"]*"\s*/?>', lambda _: f'<meta name="description" content="{html.escape(description, quote=True)}" />', updated, count=1)
    updated = re.sub(r'<link rel="canonical" href="[^"]*"\s*/?>', lambda _: f'<link rel="canonical" href="{url}" />', updated, count=1)
    updated = re.sub(r'<meta property="og:title" content="[^"]*"\s*/?>', lambda _: f'<meta property="og:title" content="{html.escape(title, quote=True)}" />', updated, count=1)
    updated = re.sub(r'<meta property="og:description" content="[^"]*"\s*/?>', lambda _: f'<meta property="og:description" content="{html.escape(description, quote=True)}" />', updated, count=1)
    updated = re.sub(r'<meta property="og:url" content="[^"]*"\s*/?>', lambda _: f'<meta property="og:url" content="{url}" />', updated, count=1)
    updated = re.sub(r'<script type="application/ld\+json" class="yoast-schema-graph">.*?</script>', "", updated, count=1, flags=re.S)
    output = root / slug / "index.html"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(updated, encoding="utf-8")
    sitemap = root / "sitemap.xml"
    if sitemap.exists():
        content = sitemap.read_text(encoding="utf-8")
        if url not in content:
            content = content.replace("</urlset>", f"<url><loc>{html.escape(url)}</loc></url>\\n</urlset>")
            sitemap.write_text(content, encoding="utf-8")
    print("Created", output, "bytes", output.stat().st_size)
