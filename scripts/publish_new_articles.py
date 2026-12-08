#!/usr/bin/env python3
from pathlib import Path
import json, re, html, shutil

root = Path("site")
template = root / "kak-podgotovit-chertezh-dlya-tokarya" / "index.html"
if not template.exists():
    raise SystemExit("Template page is missing; refusing to publish unstyled articles")
source = template.read_text(encoding="utf-8")
items = json.loads(Path("scripts/new_articles.json").read_text(encoding="utf-8"))
image_root = root / "images" / "articles"
image_root.mkdir(parents=True, exist_ok=True)
pattern = r'(<div class="entry-content[^"]*"[^>]*>).*?(</div></div></div></div></div></div><div class="wp-block wp-block-kubio-row)'
for item in items:
    slug, title, description = item["slug"], item["title"], item["description"]
    body = Path("scripts/articles", item["file"]).read_text(encoding="utf-8")
    image_file = Path("scripts/article-images", slug + ".svg")
    if image_file.exists():
        shutil.copy2(image_file, image_root / (slug + ".svg"))
        figure = (f'<figure class="article-illustration" style="margin:28px 0;text-align:center;">'
                  f'<img src="/images/articles/{slug}.svg" alt="{html.escape(title, quote=True)}" '
                  f'width="1200" height="675" loading="lazy" decoding="async" '
                  f'style="display:block;width:100%;height:auto;border-radius:12px;" />'
                  f'<figcaption style="margin-top:8px;color:#526d82;font-size:14px;">'
                  f'{html.escape(title)} — техническая схема</figcaption></figure>')
        if not re.search(r'<img\b', body, flags=re.I):
            body, n = re.subn(r'(<p\b[^>]*class=["\'][^"\']*lead[^"\']*["\'][^>]*>.*?</p>)',
                              lambda m: m.group(1) + figure, body, count=1, flags=re.I|re.S)
            if n == 0:
                body = re.sub(r'(</article>)', figure + r'\1', body, count=1, flags=re.I)
    # The article body must contain one semantic H1; source files keep reusable H2/H3 sections.
    if not re.search(r"<h1\b", body, flags=re.I):
        body = re.sub(r"(<article\b[^>]*>)", lambda m: m.group(1) + f"<h1>{html.escape(title)}</h1>", body, count=1, flags=re.I)
    updated, count = re.subn(pattern, lambda match: match.group(1) + body + match.group(2), source, count=1, flags=re.S)
    if count != 1:
        raise SystemExit(f"Could not safely locate article content container for {slug}")
    url = "https://ipkorotkov.ru/" + slug + "/"
    # The exported WordPress template contains two title elements; keep exactly one.
    updated = re.sub(r"<title>.*?</title>", "", updated, flags=re.S)
    updated = re.sub(r"(<meta charset=[^>]+>)", lambda m: m.group(1) + f"\n<title>{html.escape(title)}</title>", updated, count=1, flags=re.I)
    # Drop stale duplicate image preloads inherited from the source-page template.
    updated = re.sub(r'<link rel="preload" as="image"[^>]*>\s*', "", updated, flags=re.I)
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
            content = content.replace("</urlset>", f"<url><loc>{html.escape(url)}</loc></url>\n</urlset>")
            sitemap.write_text(content, encoding="utf-8")
    print("Created", output, "bytes", output.stat().st_size)


# Preserve the legacy, publicly referenced bushing-material URL and provide the requested spelling as an alias.
canonical_slug = "iz-chem-delayut-vtulki"
alias_slug = "iz-chego-delayut-vtulki"
canonical_page = root / canonical_slug / "index.html"
if canonical_page.exists():
    alias_url = "https://ipkorotkov.ru/" + alias_slug + "/"
    canonical_url = "https://ipkorotkov.ru/" + canonical_slug + "/"
    alias_dir = root / alias_slug
    alias_dir.mkdir(parents=True, exist_ok=True)
    alias_html = f"""<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Из чего делают втулки — переход на актуальную страницу</title>
<link rel="canonical" href="{canonical_url}">
<meta name="robots" content="noindex,follow">
<meta http-equiv="refresh" content="0;url={canonical_url}">
<script>location.replace("{canonical_url}");</script></head>
<body><p>Статья переехала: <a href="{canonical_url}">«Из чего делают втулки»</a>.</p></body></html>"""
    (alias_dir / "index.html").write_text(alias_html, encoding="utf-8")
    print("Created legacy URL alias", alias_url, "->", canonical_url)
