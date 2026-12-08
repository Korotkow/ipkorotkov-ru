#!/usr/bin/env python3
"""Add a compact Articles hub and a persistent Articles item to desktop/mobile menus."""
from pathlib import Path
from html import escape
import re, sys

site = Path(sys.argv[1] if len(sys.argv) > 1 else "site")
excluded = {
    "stati", "uslugi", "kontakty", "dostavka_i_regiony", "author",
    "category", "tag", "2026", "wp-content", "wp-includes", "wp-admin",
    "iz-chego-delayut-vtulki", "материалы-для-токарных-работ", "сроки-и-точность-токарной-обработки",
}
def page_title(path):
    data = path.read_text(encoding="utf-8", errors="ignore")
    m = re.search(r"<title[^>]*>(.*?)</title>", data, re.I | re.S)
    title = re.sub(r"<[^>]+>", "", m.group(1)).strip() if m else path.parent.name.replace("-", " ").title()
    title = re.sub(r"\s+", " ", title)
    title = re.sub(r"\s*[|–—-]\s*ИП Коротков.*$", "", title, flags=re.I)
    d = re.search(r'<meta[^>]+name=["\']description["\'][^>]+content=["\']([^"\']*)', data, re.I)
    desc = re.sub(r"\s+", " ", d.group(1)).strip() if d else ""
    return title, desc

# Discover only top-level article pages; service and archive sections are not mixed into the blog.
articles = []
for folder in sorted(site.iterdir()):
    if not folder.is_dir() or folder.name in excluded or folder.name.startswith("."):
        continue
    page = folder / "index.html"
    if not page.is_file():
        continue
    title, desc = page_title(page)
    if not title or title.lower() in {"page not found", "404"}:
        continue
    articles.append((title, desc, "/" + folder.name + "/"))

# Keep the CNC build article as a small supplementary item, not a service/category.
articles.sort(key=lambda x: (("чпу" in x[0].lower() or "cnc" in x[0].lower()), x[0].casefold()))
cards = []
for title, desc, url in articles:
    is_cnc = "чпу" in title.lower() or "cnc" in title.lower()
    label = "Дополнительный материал об оборудовании" if is_cnc else "Практический материал"
    cards.append(
        '<article class="article-card"><span class="article-label">' + escape(label) +
        '</span><h2><a href="' + escape(url, quote=True) + '">' + escape(title) +
        '</a></h2>' + ('<p>' + escape(desc) + '</p>' if desc else '') +
        '<a class="read-more" href="' + escape(url, quote=True) + '">Читать статью →</a></article>'
    )

hub = """<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Статьи о металлообработке — ИП Коротков</title>
<meta name="description" content="Практические статьи о токарной и фрезерной обработке, изготовлении деталей, материалах, чертежах и точности.">
<link rel="canonical" href="https://ipkorotkov.ru/stati/">
<link rel="icon" href="https://ipkorotkov.ru/wp-content/uploads/2026/11/search_16604290-150x150.png" type="image/png" sizes="150x150">
<style>
*{box-sizing:border-box}body{margin:0;background:#f6f8fb;color:#263445;font:16px/1.65 Arial,sans-serif}
main{max-width:1160px;margin:0 auto;padding:52px 22px 72px}
.eyebrow{color:#2878df;font-weight:700;letter-spacing:.04em;text-transform:uppercase;font-size:13px}
h1{font-size:clamp(30px,5vw,44px);line-height:1.15;margin:10px 0 14px;color:#17283d}
.intro{max-width:760px;color:#5d6b7b;font-size:18px;margin:0 0 34px}
.grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:18px}
.article-card{background:#fff;border:1px solid #e5eaf0;border-radius:12px;padding:22px;display:flex;flex-direction:column;min-height:220px;box-shadow:0 4px 16px rgba(30,55,80,.04)}
.article-label{font-size:12px;color:#2878df;font-weight:700}
h2{font-size:19px;line-height:1.35;margin:12px 0 8px}h2 a{color:#20344c;text-decoration:none}h2 a:hover{color:#2878df}
p{font-size:14px;color:#687789;margin:0 0 18px}.read-more{margin-top:auto;color:#2878df;text-decoration:none;font-weight:700;font-size:14px}
@media(max-width:850px){.grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:560px){main{padding:34px 16px 52px}.grid{grid-template-columns:1fr}.article-card{min-height:0}}
</style></head><body><main><div class="eyebrow">Полезные материалы</div>
<h1>Статьи о металлообработке</h1>
<p class="intro">Разбираем технологии обработки металла, изготовление деталей по чертежам, выбор материалов, посадки и контроль размеров. Материалы помогут подготовить исходные данные для заказа и лучше понять производственный процесс.</p>
<section class="grid">
""" + "\n".join(cards) + """
</section></main></body></html>
"""
hub_dir = site / "stati"
hub_dir.mkdir(parents=True, exist_ok=True)
(hub_dir / "index.html").write_text(hub, encoding="utf-8")

# Add a visible site navigation to article pages and repair the primary menu.
menu_items = (
    '<li id="menu-item-home" class="menu-item menu-item-type-custom"><a href="/" style=";--kubio-menu-item-depth:0">Главная</a></li>'
    '<li id="menu-item-delivery" class="menu-item menu-item-type-custom"><a href="/dostavka_i_regiony/" style=";--kubio-menu-item-depth:0">Доставка и регионы</a></li>'
    '<li id="menu-item-articles" class="menu-item menu-item-type-custom menu-item-articles"><a href="/stati/" style=";--kubio-menu-item-depth:0">Статьи</a></li>'
    '<li id="menu-item-contacts" class="menu-item menu-item-type-custom"><a href="/kontakty/" style=";--kubio-menu-item-depth:0">Контакты</a></li>'
)
updated_count = 0
for page in site.rglob("*.html"):
    if page == hub_dir / "index.html":
        continue
    try:
        data = page.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        continue
    original = data

    # Every article card must point to a page whose canonical URL is that same article.
    page_slug = page.parent.name
    article_url = next((url for _, _, url in articles if url.strip("/") == page_slug), None)
    if article_url:
        canonical_url = "https://ipkorotkov.ru" + article_url
        data, _ = re.subn(
            r'<link\\b(?=[^>]*\\brel=["\\']canonical["\\'])[^>]*>',
            lambda _: f'<link rel="canonical" href="{canonical_url}" />',
            data, count=1, flags=re.I | re.S
        )

    # Rebuild only the primary menu so old relative/absolute Articles links cannot accumulate.
    def repair_menu(match):
        opening = re.match(r"<ul\b[^>]*>", match.group(0), flags=re.I).group(0)
        return opening + menu_items + "</ul>"

    data = re.sub(
        r'<ul\b[^>]*id="menu-primary-menu"[^>]*>.*?</ul>',
        repair_menu, data, flags=re.I | re.S
    )
    if data != original:
        page.write_text(data, encoding="utf-8")
        updated_count += 1

# Keep legacy duplicate URLs available as noindex redirects, but out of the article catalog.
legacy_aliases = {
    "iz-chego-delayut-vtulki": "iz-chem-delayut-vtulki",
    "материалы-для-токарных-работ": "materialy-dlya-tokarnyh-rabot",
    "сроки-и-точность-токарной-обработки": "sroki-i-tochnost-tokarnoy-obrabotki",
}
for alias_slug, target_slug in legacy_aliases.items():
    alias_dir = site / alias_slug
    if not alias_dir.is_dir():
        continue
    target_url = f"https://ipkorotkov.ru/{target_slug}/"
    redirect = f\'''<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Страница перенесена</title><link rel="canonical" href="{target_url}">
<meta name="robots" content="noindex,follow"><meta http-equiv="refresh" content="0;url={target_url}">
<script>location.replace("{target_url}");</script></head><body><p>Статья перенесена: <a href="{target_url}">открыть актуальную версию</a>.</p></body></html>\'''
    (alias_dir / "index.html").write_text(redirect, encoding="utf-8")

# Remove redirected aliases from the XML sitemap so search engines discover only canonical article URLs.
sitemap = site / "sitemap.xml"
if sitemap.exists():
    sitemap_text = sitemap.read_text(encoding="utf-8")
    for alias_slug in legacy_aliases:
        sitemap_text = re.sub(
            r"<url>(?:(?!</url>).)*" + re.escape(alias_slug) + r"(?:(?!</url>).)*</url>\\s*",
            "", sitemap_text, flags=re.I | re.S
        )
    sitemap.write_text(sitemap_text, encoding="utf-8")

print("Articles found:", len(articles))
print("Pages with navigation/favicon updates:", updated_count)
print("Hub:", hub_dir / "index.html")
