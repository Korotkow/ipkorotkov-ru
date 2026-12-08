#!/usr/bin/env python3
from pathlib import Path
import re, html
root=Path("site")
slug="sborka-tokarnogo-chpu-centra"
template=root/"kak-podgotovit-chertezh-dlya-tokarya"/"index.html"
if not template.exists():
    raise SystemExit("Template page is missing; refusing to publish an unstyled page")
source=template.read_text(encoding="utf-8")
body=Path("scripts/cnc_article.html").read_text(encoding="utf-8")
# Replace the article content block while preserving the site's existing header, footer and theme assets.
pattern=r'(<div class="entry-content[^"]*"[^>]*>).*?(</div></div></div></div></div></div><div class="wp-block wp-block-kubio-row)'
updated,n=re.subn(pattern,lambda m:m.group(1)+body+m.group(2),source,count=1,flags=re.S)
if n!=1:
    raise SystemExit("Could not safely locate article content container")
title="Как собрать токарный ЧПУ-центр по металлу своими руками"
description="Практическое руководство по модернизации токарного станка в ЧПУ-центр: ШВП, сервоприводы, револьверная головка, смазка, контроллер и безопасность."
url="https://ipkorotkov.ru/"+slug+"/"
updated=re.sub(r"<title>.*?</title>",f"<title>{title}</title>",updated,count=1,flags=re.S)
updated=re.sub(r'<meta name="description" content="[^"]*"\s*/?>',f'<meta name="description" content="{description}" />',updated,count=1)
updated=re.sub(r'<link rel="canonical" href="[^"]*"\s*/?>',f'<link rel="canonical" href="{url}" />',updated,count=1)
updated=re.sub(r'<meta property="og:title" content="[^"]*"\s*/?>',f'<meta property="og:title" content="{title}" />',updated,count=1)
updated=re.sub(r'<meta property="og:description" content="[^"]*"\s*/?>',f'<meta property="og:description" content="{description}" />',updated,count=1)
updated=re.sub(r'<meta property="og:url" content="[^"]*"\s*/?>',f'<meta property="og:url" content="{url}" />',updated,count=1)
# Remove copied Yoast graph: its Article IDs and dates belong to the template article.
updated=re.sub(r'<script type="application/ld\+json" class="yoast-schema-graph">.*?</script>',"",updated,count=1,flags=re.S)
out=root/slug/"index.html"
out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(updated,encoding="utf-8")
# Keep the generated sitemap in sync with the additional published page.
sm=root/"sitemap.xml"
if sm.exists():
    sitemap=sm.read_text(encoding="utf-8")
    if url not in sitemap:
        sitemap=sitemap.replace("</urlset>",f"<url><loc>{html.escape(url)}</loc></url>\\n</urlset>")
        sm.write_text(sitemap,encoding="utf-8")
print("Created",out,"bytes",out.stat().st_size)
