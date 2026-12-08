#!/usr/bin/env python3
from pathlib import Path
import re, html, shutil
root=Path("site")
slug="izgotovlenie-vtulok-na-zakaz"
template=root/"kak-podgotovit-chertezh-dlya-tokarya"/"index.html"
if not template.exists():
    raise SystemExit("Template page is missing; refusing to publish an unstyled page")
source=template.read_text(encoding="utf-8")
body=Path("scripts/bushings_article.html").read_text(encoding="utf-8")
pattern=r'(<div class="entry-content[^"]*"[^>]*>).*?(</div></div></div></div></div></div><div class="wp-block wp-block-kubio-row)'
updated,n=re.subn(pattern,lambda m:m.group(1)+body+m.group(2),source,count=1,flags=re.S)
if n!=1:
    raise SystemExit("Could not safely locate article content container")
title="Изготовление втулок на заказ: материал, посадки и точность"
description="Как выбрать материал втулки, определить посадку с зазором или натягом, подготовить чертёж и проконтролировать размеры при токарной обработке."
url="https://ipkorotkov.ru/"+slug+"/"
updated=re.sub(r"<title>.*?</title>",lambda _:f"<title>{title}</title>",updated,count=1,flags=re.S)
updated=re.sub(r'<meta name="description" content="[^"]*"\s*/?>',lambda _:f'<meta name="description" content="{description}" />',updated,count=1)
updated=re.sub(r'<link rel="canonical" href="[^"]*"\s*/?>',lambda _:f'<link rel="canonical" href="{url}" />',updated,count=1)
updated=re.sub(r'<meta property="og:title" content="[^"]*"\s*/?>',lambda _:f'<meta property="og:title" content="{title}" />',updated,count=1)
updated=re.sub(r'<meta property="og:description" content="[^"]*"\s*/?>',lambda _:f'<meta property="og:description" content="{description}" />',updated,count=1)
updated=re.sub(r'<meta property="og:url" content="[^"]*"\s*/?>',lambda _:f'<meta property="og:url" content="{url}" />',updated,count=1)
updated=re.sub(r'<script type="application/ld\+json" class="yoast-schema-graph">.*?</script>',"",updated,count=1,flags=re.S)
out=root/slug/"index.html"
out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(updated,encoding="utf-8")
if Path("images").exists():
    shutil.copytree("images",root/"images",dirs_exist_ok=True)
sm=root/"sitemap.xml"
if sm.exists():
    sitemap=sm.read_text(encoding="utf-8")
    if url not in sitemap:
        sitemap=sitemap.replace("</urlset>",f"<url><loc>{html.escape(url)}</loc></url>\n</urlset>")
        sm.write_text(sitemap,encoding="utf-8")
print("Created",out,"bytes",out.stat().st_size)


# Export the existing materials article at its canonical public URL and retain a typo-safe alias.
source_body = Path("scripts/vtulki_content.html").read_text(encoding="utf-8")
canonical_slug = "iz-chem-delayut-vtulki"
canonical_title = "Из чего делают втулки: бронза, сталь, капролон"
canonical_description = "Как выбрать материал для втулки: бронза, сталь, нержавейка и капролон, их свойства, ограничения и условия применения."
canonical_url = "https://ipkorotkov.ru/" + canonical_slug + "/"
canonical_html, count = re.subn(pattern, lambda m: m.group(1) + source_body + m.group(2), source, count=1, flags=re.S)
if count != 1:
    raise SystemExit("Could not safely build the canonical bushing-material article")
canonical_html = re.sub(r"<title>.*?</title>", lambda _: f"<title>{html.escape(canonical_title)}</title>", canonical_html, count=1, flags=re.S)
canonical_html = re.sub(r'<meta name="description" content="[^"]*"\s*/?>', lambda _: f'<meta name="description" content="{html.escape(canonical_description, quote=True)}" />', canonical_html, count=1)
canonical_html = re.sub(r'<link rel="canonical" href="[^"]*"\s*/?>', lambda _: f'<link rel="canonical" href="{canonical_url}" />', canonical_html, count=1)
canonical_html = re.sub(r'<meta property="og:title" content="[^"]*"\s*/?>', lambda _: f'<meta property="og:title" content="{html.escape(canonical_title, quote=True)}" />', canonical_html, count=1)
canonical_html = re.sub(r'<meta property="og:description" content="[^"]*"\s*/?>', lambda _: f'<meta property="og:description" content="{html.escape(canonical_description, quote=True)}" />', canonical_html, count=1)
canonical_html = re.sub(r'<meta property="og:url" content="[^"]*"\s*/?>', lambda _: f'<meta property="og:url" content="{canonical_url}" />', canonical_html, count=1)
canonical_html = re.sub(r'<script type="application/ld\+json" class="yoast-schema-graph">.*?</script>', "", canonical_html, count=1, flags=re.S)
canonical_out = root / canonical_slug / "index.html"
canonical_out.parent.mkdir(parents=True, exist_ok=True)
canonical_out.write_text(canonical_html, encoding="utf-8")
print("Created canonical bushing-material article", canonical_out)
