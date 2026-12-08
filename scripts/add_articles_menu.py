#!/usr/bin/env python3
"""Add a compact Articles hub and a persistent Articles item to desktop/mobile menus."""
from pathlib import Path
from html import escape
import re, sys

site = Path(sys.argv[1] if len(sys.argv) > 1 else "site")
excluded = {
    "stati", "uslugi", "kontakty", "dostavka_i_regiony", "author",
    "category", "tag", "2026", "wp-content", "wp-includes", "wp-admin",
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
.article-site-nav{width:100%;background:#fff;border-bottom:1px solid #e6ebf1;box-shadow:0 2px 10px rgba(25,45,65,.04);font:15px/1.4 Arial,sans-serif}
.article-site-nav__inner{max-width:1160px;margin:0 auto;padding:14px 22px;display:flex;align-items:center;justify-content:space-between;gap:18px}
.article-site-nav__brand{font-weight:700;color:#20344c;text-decoration:none;white-space:nowrap}
.article-site-nav__links{display:flex;align-items:center;gap:22px;flex-wrap:wrap}
.article-site-nav a{color:#34495e;text-decoration:none}.article-site-nav a:hover{color:#2878df}
.article-site-nav__links a[aria-current="page"]{color:#2878df;font-weight:700}
@media(max-width:620px){.article-site-nav__inner{align-items:flex-start;flex-direction:column;padding:13px 16px;gap:10px}.article-site-nav__links{gap:12px 18px}}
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
</style></head><body><nav class="article-site-nav" aria-label="Основная навигация"><div class="article-site-nav__inner"><a class="article-site-nav__brand" href="/">ИП Коротков С.В.</a><div class="article-site-nav__links"><a href="/">Главная</a><a href="/uslugi/">Услуги</a><a href="/stati/" aria-current="page">Статьи</a><a href="/kontakty/">Контакты</a></div></div></nav><main><div class="eyebrow">Полезные материалы</div>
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
menu_item = '<li id="menu-item-articles" class="menu-item menu-item-type-custom menu-item-articles"><a href="/stati/" style=";--kubio-menu-item-depth:0">Статьи</a></li>'
article_slugs = {url.strip("/").split("/")[-1] for _, _, url in articles}
favicon = '<link rel="icon" href="https://ipkorotkov.ru/wp-content/uploads/2026/11/search_16604290-150x150.png" type="image/png" sizes="150x150">'
nav_css = """<style id="article-site-navigation">
.article-site-nav{width:100%;background:#fff;border-bottom:1px solid #e6ebf1;box-shadow:0 2px 10px rgba(25,45,65,.04);font:15px/1.4 Arial,sans-serif}
.article-site-nav__inner{max-width:1160px;margin:0 auto;padding:14px 22px;display:flex;align-items:center;justify-content:space-between;gap:18px}
.article-site-nav__brand{font-weight:700;color:#20344c;text-decoration:none;white-space:nowrap}
.article-site-nav__links{display:flex;align-items:center;gap:22px;flex-wrap:wrap}
.article-site-nav a{color:#34495e;text-decoration:none}
.article-site-nav a:hover{color:#2878df}
.article-site-nav__links a[aria-current="page"]{color:#2878df;font-weight:700}
.article-back-link{max-width:1160px;margin:22px auto 0;padding:0 22px;font:600 15px/1.5 Arial,sans-serif}
.article-back-link a{color:#2878df;text-decoration:none}
.article-back-link a:hover{text-decoration:underline}
@media(max-width:620px){.article-site-nav__inner{align-items:flex-start;flex-direction:column;padding:13px 16px;gap:10px}.article-site-nav__links{gap:12px 18px}.article-back-link{padding:0 16px;margin-top:16px}}
</style>"""
updated_count = 0
for page in site.rglob("*.html"):
    if page == hub_dir / "index.html":
        continue
    try:
        data = page.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        continue
    original = data

    # Normalize favicon links to absolute URLs so nested article paths resolve reliably.
    data = re.sub(
        r'<link\b(?=[^>]*\brel=["\'](?:icon|shortcut icon|apple-touch-icon)["\'])[^>]*>\s*',
        '',
        data, flags=re.I
    )
    icon_links = (
        '<link rel="icon" type="image/png" sizes="32x32" href="https://ipkorotkov.ru/wp-content/uploads/2026/11/search_16604290-150x150.png">\\n'
        '<link rel="icon" type="image/png" sizes="192x192" href="https://ipkorotkov.ru/wp-content/uploads/2026/11/search_16604290-300x300.png">\\n'
        '<link rel="apple-touch-icon" href="https://ipkorotkov.ru/wp-content/uploads/2026/11/search_16604290-300x300.png">'
    )
    data = re.sub(r'</head>', icon_links + '\\n</head>', data, count=1, flags=re.I)

    # Article pages receive a compact, responsive navigation and an obvious route back.
    if page.parent.name in article_slugs:
        if 'id="article-site-navigation"' not in data:
            data = re.sub(r'</head>', nav_css + '\n</head>', data, count=1, flags=re.I)
        if 'class="article-site-nav"' not in data:
            current = page.parent.name
            nav = (
                '<nav class="article-site-nav" aria-label="Основная навигация"><div class="article-site-nav__inner">'
                '<a class="article-site-nav__brand" href="/">ИП Коротков С.В.</a>'
                '<div class="article-site-nav__links">'
                '<a href="/">Главная</a><a href="/uslugi/">Услуги</a>'
                '<a href="/stati/" aria-current="page">Статьи</a><a href="/kontakty/">Контакты</a>'
                '</div></div></nav>'
            )
            data = re.sub(r'(<body\b[^>]*>)', lambda m: m.group(1) + '\n' + nav, data, count=1, flags=re.I)
        if 'class="article-back-link"' not in data:
            back = '<div class="article-back-link"><a href="/stati/">← Все статьи</a></div>'
            match = re.search(r'<div class="entry-content[^"]*"[^>]*>', data, flags=re.I)
            if match:
                data = data[:match.start()] + back + data[match.start():]
            else:
                data = re.sub(r'(<body\b[^>]*>.*?</nav>)', lambda m: m.group(1) + back, data, count=1, flags=re.I|re.S)

    # On pages that have the original WordPress primary menu, keep exactly one
    # Articles item and place it immediately before Contacts.
    def repair_menu(match):
        content = match.group(0)
        content = re.sub(
            r"<li\b[^>]*>.*?<a\b[^>]*href=[\"'](?:https?://[^/]+)?/stati/?(?:[?#][^\"']*)?[\"'][^>]*>.*?</a>.*?</li>",
            "",
            content, count=0, flags=re.I | re.S
        )
        contact = re.search(
            r"<li\b[^>]*>.*?<a\b[^>]*href=[\"'](?:https?://[^/]+)?/(?:kontakty|contacts)/?(?:[?#][^\"']*)?[\"'][^>]*>.*?</a>.*?</li>",
            content, flags=re.I | re.S
        )
        if contact:
            return content[:contact.start()] + menu_item + content[contact.start():]
        return content.replace("</ul>", menu_item + "</ul>", 1)

    data = re.sub(
        r"<ul\b[^>]*id=[\"']menu-primary-menu[\"'][^>]*>.*?</ul>",
        repair_menu, data, flags=re.I | re.S
    )
    if data != original:
        page.write_text(data, encoding="utf-8")
        updated_count += 1

print("Articles found:", len(articles))
print("Pages with navigation/favicon updates:", updated_count)
print("Hub:", hub_dir / "index.html")
