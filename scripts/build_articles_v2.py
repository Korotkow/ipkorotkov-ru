#!/usr/bin/env python3
"""Rebuild the 16 queued articles in the minimal article design.

Design reference: the article published 2026-12-10 (ustanovka-zagotovki-v-tokarnom-patrone):
light head, top bar, breadcrumbs, lead, SVG cover, semantic body, cross-links, footer.

Usage (from a checkout of main):
    python3 scripts/build_articles_v2.py --target ../site

where ../site is a checkout of the gh-pages branch. Pages are written as
<slug>/index.html, overwriting the current Kubio-rendered pages.
SVG covers are detected in <target>/images/articles/<slug>.svg.
"""
import argparse
import html
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

BASE = "https://ipkorotkov.ru/"

CSS = """*{box-sizing:border-box}body{margin:0;background:#f6f8fb;color:#263445;font:16px/1.72 Arial,sans-serif}
.top{background:#fff;color:#263445;padding:14px 22px;border-bottom:1px solid #dfe5ec}.top-inner{max-width:1120px;margin:auto;display:flex;align-items:center;justify-content:space-between;gap:14px 24px;flex-wrap:wrap}.top .brand{font-weight:700;color:#263445}.top .site-nav{display:flex;align-items:center;flex-wrap:wrap;gap:8px 22px}.top .site-nav a{color:#205f9d;text-decoration:none;font-weight:600}.top .site-nav a:hover,.top .site-nav a:focus{text-decoration:underline;color:#173f68}
main{max-width:900px;margin:0 auto;padding:38px 22px 70px}.crumbs{font-size:14px;color:#687789;margin-bottom:20px}.crumbs a{color:#286bb2;text-decoration:none}
h1{font-size:clamp(30px,5vw,43px);line-height:1.2;color:#1b2b40;margin:12px 0 18px}h2{font-size:26px;line-height:1.3;color:#1b2b40;margin:36px 0 12px}h3{font-size:20px;color:#263b53;margin:24px 0 8px}
.lead{font-size:19px;color:#536477}.cover{display:block;width:100%;height:auto;border-radius:14px;border:1px solid #dfe6ee;margin:26px 0 30px;background:#f3f6fa}
p{margin:12px 0}ul,ol{padding-left:25px}li{margin:7px 0}a{color:#205f9d}.note{background:#edf3f8;border-left:4px solid #6686a6;padding:14px 18px;margin:20px 0;border-radius:5px}
table{width:100%;border-collapse:collapse;margin:18px 0;background:#fff}th,td{border:1px solid #dce3eb;padding:11px;text-align:left;vertical-align:top}th{background:#edf2f7;color:#20344c}
footer{border-top:1px solid #dce3eb;margin-top:45px;padding-top:20px;color:#687789;font-size:14px}.foot-links{margin-bottom:8px}footer a{color:#205f9d;text-decoration:none}.foot-note{margin-top:8px}
@media(max-width:600px){main{padding:28px 16px 50px}table{font-size:14px}th,td{padding:8px}}"""

TOP = ('<header class="top"><div class="top-inner"><div class="brand">'
       'Металлообработка · ИП Коротков С.В.'
       '</div><nav class="site-nav" aria-label="Основная навигация">'
       '<a href="/">Главная</a><a href="/uslugi/">Услуги</a>'
       '<a href="/dostavka_i_regiony/">Доставка и регионы</a>'
       '<a href="/kontakty/">Контакты</a><a href="/stati/">Статьи</a>'
       '</nav></div></header>')

FOOTER = ('<footer><div class="foot-links">'
          '<a href="/">Главная</a> · '
          '<a href="/uslugi/">Услуги</a> · '
          '<a href="/tokarnye-raboty-na-zakaz/">Токарные работы на заказ</a> · '
          '<a href="/dostavka_i_regiony/">Доставка и регионы</a> · '
          '<a href="/kontakty/">Контакты</a></div>'
          '<div class="foot-note">Нужна деталь? Звоните '
          '<a href="tel:+79051521638">+7-905-152-16-38</a> '
          'или пишите в сообщения группы «Металлообработка в России».<br>'
          '© 2026 Металлообработка. г. Нерехта, ул. Чернышевского, гаражный бокс 41. '
          'Работаем по Москве и МО: доставка, самовывоз с ПВЗ СДЭК</div></footer>')

SERVICE = {
    "tokarnye-raboty-na-zakaz": "токарные работы на заказ",
    "tokarno-frezernye-raboty": "токарно-фрезерные работы",
    "izgotovlenie-detali-po-chertezham": "изготовление деталей по чертежам",
}

SHORT = {
    "narezanie-rezby-na-tokarnom-stanke": "Нарезание резьбы на токарном станке",
    "izgotovlenie-shponochnyh-pazov": "Изготовление шпоночных пазов",
    "rastochka-otverstij-na-stanke": "Расточка отверстий",
    "sverlenie-glubokih-otverstij-v-metalle": "Сверление глубоких отверстий",
    "obrabotka-nerzhaveyushchej-stali-na-tokarnom-stanke": "Обработка нержавеющей стали",
    "tokarnaya-obrabotka-alyuminiya": "Токарная обработка алюминия",
    "obrabotka-latuni-i-bronzy": "Обработка латуни и бронзы",
    "pripuski-na-mehanicheskuyu-obrabotku": "Припуски на механическую обработку",
    "posadki-valov-i-otverstij": "Посадки валов и отверстий",
    "izgotovlenie-detali-po-obraztsu-bez-chertezha": "Изготовление детали по образцу",
    "obrabotka-svarnyh-konstruktsij": "Обработка сварных конструкций",
    "kontrol-razmerov-tokarnyh-i-frezernyh-detalej": "Контроль размеров деталей",
    "izgotovlenie-partii-detalej-na-zakaz": "Изготовление партии деталей",
    "vybor-zagotovki-dlya-tokarnoj-detali": "Выбор заготовки для токарной детали",
    "materialy-dlya-tokarnyh-rabot": "Материалы для токарных работ",
    "sroki-i-tochnost-tokarnoy-obrabotki": "Сроки и точность токарной обработки",
}

RELATED = {
    "narezanie-rezby-na-tokarnom-stanke": ["izgotovlenie-shponochnyh-pazov", "kontrol-razmerov-tokarnyh-i-frezernyh-detalej", "tokarnye-raboty-na-zakaz"],
    "izgotovlenie-shponochnyh-pazov": ["rastochka-otverstij-na-stanke", "kontrol-razmerov-tokarnyh-i-frezernyh-detalej", "tokarnye-raboty-na-zakaz"],
    "rastochka-otverstij-na-stanke": ["sverlenie-glubokih-otverstij-v-metalle", "izgotovlenie-shponochnyh-pazov", "kontrol-razmerov-tokarnyh-i-frezernyh-detalej"],
    "sverlenie-glubokih-otverstij-v-metalle": ["rastochka-otverstij-na-stanke", "kontrol-razmerov-tokarnyh-i-frezernyh-detalej", "tokarnye-raboty-na-zakaz"],
    "obrabotka-nerzhaveyushchej-stali-na-tokarnom-stanke": ["tokarnaya-obrabotka-alyuminiya", "obrabotka-latuni-i-bronzy", "materialy-dlya-tokarnyh-rabot"],
    "tokarnaya-obrabotka-alyuminiya": ["obrabotka-nerzhaveyushchej-stali-na-tokarnom-stanke", "obrabotka-latuni-i-bronzy", "materialy-dlya-tokarnyh-rabot"],
    "obrabotka-latuni-i-bronzy": ["tokarnaya-obrabotka-alyuminiya", "obrabotka-nerzhaveyushchej-stali-na-tokarnom-stanke", "materialy-dlya-tokarnyh-rabot"],
    "pripuski-na-mehanicheskuyu-obrabotku": ["vybor-zagotovki-dlya-tokarnoj-detali", "posadki-valov-i-otverstij", "kontrol-razmerov-tokarnyh-i-frezernyh-detalej"],
    "posadki-valov-i-otverstij": ["pripuski-na-mehanicheskuyu-obrabotku", "kontrol-razmerov-tokarnyh-i-frezernyh-detalej", "izgotovlenie-detali-po-chertezham"],
    "izgotovlenie-detali-po-obraztsu-bez-chertezha": ["izgotovlenie-detali-po-chertezham", "kontrol-razmerov-tokarnyh-i-frezernyh-detalej", "tokarnye-raboty-na-zakaz"],
    "obrabotka-svarnyh-konstruktsij": ["tokarno-frezernye-raboty", "kontrol-razmerov-tokarnyh-i-frezernyh-detalej", "tokarnye-raboty-na-zakaz"],
    "kontrol-razmerov-tokarnyh-i-frezernyh-detalej": ["posadki-valov-i-otverstij", "pripuski-na-mehanicheskuyu-obrabotku", "tokarno-frezernye-raboty"],
    "izgotovlenie-partii-detalej-na-zakaz": ["sroki-i-tochnost-tokarnoy-obrabotki", "vybor-zagotovki-dlya-tokarnoj-detali", "tokarnye-raboty-na-zakaz"],
    "vybor-zagotovki-dlya-tokarnoj-detali": ["pripuski-na-mehanicheskuyu-obrabotku", "materialy-dlya-tokarnyh-rabot", "izgotovlenie-partii-detalej-na-zakaz"],
    "materialy-dlya-tokarnyh-rabot": ["obrabotka-nerzhaveyushchej-stali-na-tokarnom-stanke", "tokarnaya-obrabotka-alyuminiya", "obrabotka-latuni-i-bronzy"],
    "sroki-i-tochnost-tokarnoy-obrabotki": ["izgotovlenie-partii-detalej-na-zakaz", "kontrol-razmerov-tokarnyh-i-frezernyh-detalej", "tokarnye-raboty-na-zakaz"],
}


def build_page(item, body, has_svg):
    slug, title, desc = item["slug"], item["title"], item["description"]
    inner = body.strip()
    m = re.match(r"^<article>(.*)</article>$", inner, flags=re.S)
    if m:
        inner = m.group(1).strip()
    lead_m = re.match(r'(<p class="lead">.*?</p>)', inner, flags=re.S)
    if lead_m:
        lead, rest = lead_m.group(1), inner[lead_m.end():].strip()
    else:
        lead, rest = '<p class="lead">' + html.escape(desc) + "</p>", inner
    if re.search(r"<h1\b", rest, flags=re.I):
        raise SystemExit("body already contains h1: " + slug)

    img = ""
    og_img = ""
    jsonld_img = ""
    if has_svg:
        img = ('\n<img class="cover" src="/images/articles/' + slug + '.svg" alt="'
               + html.escape(title, quote=True) + '">')
        og_img = '\n<meta property="og:image" content="' + BASE + 'images/articles/' + slug + '.svg">'
        jsonld_img = '"image":"' + BASE + 'images/articles/' + slug + '.svg",'

    title_json = json.dumps(title, ensure_ascii=False)
    desc_json = json.dumps(desc, ensure_ascii=False)
    jsonld = ('{"@context":"https://schema.org","@type":"Article","headline":' + title_json
              + ',"description":' + desc_json + "," + jsonld_img
              + '"mainEntityOfPage":"' + BASE + slug + '/",'
              + '"author":{"@type":"Organization","name":"ИП Коротков С.В."},'
              + '"publisher":{"@type":"Organization","name":"ИП Коротков С.В."}}')

    et = html.escape(title, quote=True)
    ed = html.escape(desc, quote=True)
    rel_sources = [s for s in RELATED[slug] if s != "tokarnye-raboty-na-zakaz"]
    rel_links = ", ".join(
        '<a href="/' + s + '/">' + html.escape(SERVICE.get(s) or SHORT[s], quote=True) + "</a>"
        for s in rel_sources)
    rel = ('\n\n<h2>Что дальше</h2>\n'
           '<p>Подробнее об услуге: '
           '<a href="/tokarnye-raboty-na-zakaz/">токарные работы на заказ</a>. '
           'Также по теме: ' + rel_links + '.</p>')

    page = ("<!doctype html>\n<html lang=\"ru\">\n<head>\n<meta charset=\"utf-8\">\n"
            "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">\n"
            "<title>" + et + "</title>\n"
            "<meta name=\"description\" content=\"" + ed + "\">\n"
            "<meta name=\"robots\" content=\"index,follow\">\n"
            "<link rel=\"canonical\" href=\"" + BASE + slug + "/\">\n"
            "<meta property=\"og:type\" content=\"article\">\n"
            "<meta property=\"og:title\" content=\"" + et + "\">\n"
            "<meta property=\"og:description\" content=\"" + ed + "\">\n"
            "<meta property=\"og:url\" content=\"" + BASE + slug + "/\">\n"
            + og_img + "\n"
            "<meta name=\"twitter:card\" content=\"summary_large_image\">\n"
            "<script type=\"application/ld+json\">\n" + jsonld + "\n</script>\n"
            "<style>\n" + CSS + "\n</style>\n</head>\n<body>\n"
            + TOP + "\n<main>\n"
            + '<div class="crumbs"><a href="/">Главная</a> / '
              '<a href="/stati/">Статьи</a> / '
              + html.escape(SHORT[slug]) + "</div>\n"
            + "<h1>" + et + "</h1>\n"
            + lead + img + "\n"
            + rest + rel + "\n\n" + FOOTER + "\n</main>\n</body>\n</html>\n")
    return page


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", default=".")
    ap.add_argument("--target", default=".")
    args = ap.parse_args()
    src = Path(args.source)
    site = Path(args.target)
    items = json.loads((src / "scripts/new_articles.json").read_text(encoding="utf-8"))
    total = 0
    for item in items:
        body = (src / "scripts/articles" / item["file"]).read_text(encoding="utf-8")
        has_svg = (site / "images/articles" / (item["slug"] + ".svg")).exists()
        page = build_page(item, body, has_svg)
        out = site / item["slug"] / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(page, encoding="utf-8")
        total += out.stat().st_size
        print("%52s %6d bytes svg=%s" % (item["slug"], out.stat().st_size, has_svg))
    print("total", total)

    # v41: patch the service-page sources (main) to the final state, then
    # copy the five final service pages into the published tree. The service
    # pages are NOT regenerated by build_page: main is the single source.
    sp = src / "scripts" / "services_patch_v1.py"
    if sp.exists():
        r5 = subprocess.run([sys.executable, str(sp), "."], cwd=str(src))
        if r5.returncode:
            raise SystemExit("services_patch_v1 failed: %d" % r5.returncode)
    for slug in ("tokarnye-raboty-na-zakaz", "tokarno-frezernye-raboty",
                 "izgotovlenie-detali-po-chertezham", "uslugi",
                 "cherchenie-chertezhey-na-zakaz"):
        src_page = src / slug / "index.html"
        dst_page = site / slug / "index.html"
        if src_page.exists():
            dst_page.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src_page, dst_page)
            print("copied final service page:", slug)

    # v31: center the CDEK phone note paragraph (max-width 840px block was left-aligned).
    fixer = src / "scripts" / "center_fix.py"
    if fixer.exists():
        fx = subprocess.run([sys.executable, "scripts/center_fix.py", args.target], cwd=str(src))
        if fx.returncode:
            raise SystemExit("center_fix failed: %d" % fx.returncode)

    # SEO fix v1: H1 + title for tokarno-frezernye-raboty (idempotent patcher).
    seo = src / "scripts" / "seo_fix_v1.py"
    if seo.exists():
        r2 = subprocess.run([sys.executable, "scripts/seo_fix_v1.py", args.target], cwd=str(src))
        if r2.returncode:
            raise SystemExit("seo_fix_v1 failed: %d" % r2.returncode)

    # Canonical fix v1: self-canonical for dostavka_i_regiony and kontakty,
    # for both the published copy and the main-branch copy.
    cf = src / "scripts" / "canonical_fix_v1.py"
    if cf.exists():
        for tgt in (args.target, "."):
            r4 = subprocess.run([sys.executable, "scripts/canonical_fix_v1.py", tgt], cwd=str(src))
            if r4.returncode:
                raise SystemExit("canonical_fix_v1 (%s) failed: %d" % (tgt, r4.returncode))

    # Targeted quality fixes: missing H1s, self-canonical, delivery limits, menu order.
    quality = src / "scripts" / "site_quality_fix_v1.py"
    if quality.exists():
        for tgt in (args.target, "."):
            q = subprocess.run([sys.executable, "scripts/site_quality_fix_v1.py", tgt], cwd=str(src))
            if q.returncode:
                raise SystemExit("site_quality_fix_v1 (%s) failed: %d" % (tgt, q.returncode))

    # Replace broken legacy Kubio desktop/mobile menus with one static responsive nav.
    navfix = src / "scripts" / "unify_navigation_v1.py"
    if navfix.exists():
        for tgt in (args.target, "."):
            q = subprocess.run([sys.executable, str(navfix), tgt], cwd=str(src))
            if q.returncode:
                raise SystemExit("unify_navigation_v1 (%s) failed: %d" % (tgt, q.returncode))

    # WP detox v1: strip WordPress blocks, head junk, dead scripts and tracking (idempotent).
    detox = src / "scripts" / "wp_detox_v1.py"
    if detox.exists():
        for tgt in (args.target, "."):
            d = subprocess.run([sys.executable, str(detox), tgt], cwd=str(src))
            if d.returncode:
                raise SystemExit("wp_detox_v1 (%s) failed: %d" % (tgt, d.returncode))

    # WP detox v2: strip dead classes from markup, drop dead Forminator CSS links.
    detox2 = src / "scripts" / "wp_detox_v2.py"
    if detox2.exists():
        for tgt in (args.target, "."):
            d = subprocess.run([sys.executable, str(detox2), tgt], cwd=str(src))
            if d.returncode:
                raise SystemExit("wp_detox_v2 (%s) failed: %d" % (tgt, d.returncode))

    # WP detox v3: purge dead CSS rules from inline styles (idempotent).
    detox3 = src / "scripts" / "wp_detox_v3.py"
    if detox3.exists():
        for tgt in (args.target, "."):
            d = subprocess.run([sys.executable, str(detox3), tgt], cwd=str(src))
            if d.returncode:
                raise SystemExit("wp_detox_v3 (%s) failed: %d" % (tgt, d.returncode))

    # v41: site-wide fixes - orphan lodash snippet and outdated "сроки от 1 дня"
    # wording (both idempotent; applied to the published tree and the main copy).
    for fix_name in ("lodash_fix_v1.py", "ru_x_link_fix_v1.py"):
        fixer = src / "scripts" / fix_name
        if fixer.exists():
            for tgt in (args.target, "."):
                r6 = subprocess.run([sys.executable, str(fixer), tgt], cwd=str(src))
                if r6.returncode:
                    raise SystemExit("%s (%s) failed: %d" % (fix_name, tgt, r6.returncode))

    # v42: apply services_patch_v1 to the published tree as well (legacy
    # articles live only in gh-pages; the block is idempotent).
    if sp.exists():
        r7 = subprocess.run([sys.executable, str(sp), args.target], cwd=str(src))
        if r7.returncode:
            raise SystemExit("services_patch_v1 (%s) failed: %d" % (args.target, r7.returncode))

    # SEO fix v1.1 (sources copy): keep the main-branch copy of the page in sync
    # with the published version (title/H1/canonical), then commit and push main.
    if seo.exists():
        r3 = subprocess.run([sys.executable, "scripts/seo_fix_v1.py", "."], cwd=str(src))
        if r3.returncode:
            raise SystemExit("seo_fix_v1 (sources) failed: %d" % r3.returncode)
        subprocess.run(["git", "config", "user.name", "Korotkow"], cwd=str(src), check=True)
        subprocess.run(["git", "config", "user.email", "Korotkow@users.noreply.github.com"], cwd=str(src), check=True)
        subprocess.run(["git", "add", "-A"], cwd=str(src), check=True)
        cm = subprocess.run(["git", "commit", "-m", "SEO fixes: sync source copies of patched pages (title/H1/canonical)"], cwd=str(src))
        if cm.returncode == 0:
            ph = subprocess.run(["git", "push", "origin", "main"], cwd=str(src))
            if ph.returncode:
                print("WARNING: push main failed: %d (rerun will retry)" % ph.returncode)


if __name__ == "__main__":
    main()

