#!/usr/bin/env python3
"""Bring the service-page sources (main) to the final state, idempotently.

Patches in place, inside the main checkout (cwd):
  tokarnye-raboty-na-zakaz, tokarno-frezernye-raboty,
  izgotovlenie-detali-po-chertezham:
    - drop WP meta (author/twitter:label1/twitter:data1)
    - og:type article -> website
    - drop the orphan lodash-js-after inline snippet
    - drop CATEGORIES:/Tags: and kubio/query-pagination blocks
    - replace the inline service-pages-responsive-css with the final CSS
      (center the content column, mobile paddings; no pagination rules)
    - insert the Yandex.Metrika counter when missing
  uslugi:
    - wording of the laser cutting hero line (mediation, not in-house)
    - insert the Yandex.Metrika counter when missing
  legacy articles (ARTICLE_SLUGS):
    - insert the same responsive CSS block when missing

Usage: python3 scripts/services_patch_v1.py <root>
(the script must be run from a checkout of main; <root> defaults to ".")
"""
import os
import re
import sys
from pathlib import Path

METRIKA = """<!-- Yandex.Metrika counter -->
<script type="text/javascript" >
   (function(m,e,t,r,i,k,a){m[i]=m[i]||function(){(m[i].a=m[i].a||[]).push(arguments)}};
   m[i].l=1*new Date();
   for (var j = 0; j < document.scripts.length; j++) {if (document.scripts[j].src === r) {return;}}
   k=e.createElement(t),a=e.getElementsByTagName(t)[0],k.async=1,k.src=r,a.parentNode.insertBefore(k,a)
   })(window, document,'script','https://mc.yandex.ru/metrika/tag.js?id=113864441', 'ym');

   ym(113864441, 'init', {ssr:true, webvisor:true, clickmap:true, ecommerce:"dataLayer", referrer: document.referrer, url: location.href, accurateTrackBounce:true, trackLinks:true});
</script>
<noscript><div><img src="https://mc.yandex.ru/watch/113864441" style="position:absolute; left:-9999px;" alt=""></div></noscript>
<!-- /Yandex.Metrika counter -->"""

LODASH_RE = re.compile(
    r'<script id="lodash-js-after">\s*window\.lodash = _\.noConflict\(\);\s*'
    r'//# sourceURL=lodash-js-after\s*</script>\s*')

NEW_CSS_CORE = (
    '#kubio .style-local-28-container{margin-left:auto;margin-right:auto;}\n'
    '.wp-block-post-content{padding-left:16px;padding-right:16px;}\n'
    '@media (min-width:768px){.wp-block-post-content{padding-left:0;padding-right:0;}}\n'
    '.ru-x{max-width:min(1080px, calc(100% - 32px));}\n'
    '.ru-x ul{flex-wrap:wrap;}\n'
    '@media (max-width:600px){\n'
    '  .wp-block-post-content{font-size:16px;line-height:1.6;}\n'
    '  .ru-x{width:calc(100% - 24px);max-width:100%;margin:22px auto;padding:16px;}\n'
    '}\n')

SERVICE_SLUGS = ("tokarnye-raboty-na-zakaz", "tokarno-frezernye-raboty",
                 "izgotovlenie-detali-po-chertezham")


def drop_balanced_block(text, marker):
    """Remove <div ...marker...> ... </div> with balanced inner div tags."""
    m = re.search(marker, text)
    if not m:
        return text, False
    start = m.start()
    pos = start
    depth = 0
    while True:
        nxt_open = text.find('<div', pos)
        nxt_close = text.find('</div>', pos)
        if nxt_close == -1:
            raise RuntimeError('unbalanced div search for %r' % marker)
        if nxt_open != -1 and nxt_open < nxt_close:
            depth += 1
            pos = nxt_open + 4
        else:
            depth -= 1
            pos = nxt_close + 6
            if depth == 0:
                return text[:start] + text[pos:], True


def patch_service_page(text):
    text = re.sub(r'\s*<meta name="author" content="admin" />', '', text)
    text = re.sub(r'\s*<meta name="twitter:label1"[^>]*>', '', text)
    text = re.sub(r'\s*<meta name="twitter:data1"[^>]*>', '', text)
    text = re.sub(r'(<meta property="og:type" content=")article(" */>)', r'\g<1>website\g<2>', text)
    text, _ = LODASH_RE.subn('', text)
    # remove the row blocks holding CATEGORIES:/Tags: labels
    for label in ('CATEGORIES:', 'Tags:'):
        if re.search(r'data-kubio="kubio/text">' + label + r'</p>', text):
            text, _ = drop_balanced_block(
                text,
                r'<div class="wp-block" data-kubio="kubio/row">(?:(?!data-kubio="kubio/row">).)*?data-kubio="kubio/text">' + label + r'</p>')
    # remove the pagination block
    text, _ = drop_balanced_block(text, r'<div class="wp-block" data-kubio="kubio/query-pagination">')
    # replace the inline service-pages CSS
    if re.search(r'<style id="service-pages-responsive-css">', text):
        text = re.sub(r'<style id="service-pages-responsive-css">.*?</style>',
                      lambda m: '<style id="service-pages-responsive-css">' + NEW_CSS_CORE + '</style>',
                      text, count=1, flags=re.S)
    if 'ym(113864441' not in text:
        text = text.replace('</head>', METRIKA + '\n</head>', 1)
    return text


def patch_uslugi(text):
    text = text.replace('выполняем лазерную резку и чертим чертежи',
                        'организуем лазерную резку по чертежам партнёров-производств и чертим чертежи')
    text, _ = LODASH_RE.subn('', text)
    if 'ym(113864441' not in text:
        text = text.replace('</head>', METRIKA + '\n</head>', 1)
    return text


ARTICLE_CSS_BLOCK = (
    '<style id="service-pages-responsive-css">'
    '#kubio .style-local-28-container{margin-left:auto;margin-right:auto;}'
    '.wp-block-post-content{padding-left:16px;padding-right:16px;}'
    '@media (min-width:768px){.wp-block-post-content{padding-left:0;padding-right:0;}}'
    '.ru-x{max-width:min(1080px, calc(100% - 32px));}'
    '.ru-x ul{flex-wrap:wrap;}'
    '@media (max-width:600px){'
    '.wp-block-post-content{font-size:16px;line-height:1.6;}'
    '.ru-x{width:calc(100% - 24px);max-width:100%;margin:22px auto;padding:16px;}'
    '}'
    '</style>')

ARTICLE_SLUGS = ("iz-chem-delayut-vtulki",
                 "chertezhi-na-zakaz-kakie-dannye-nuzhny",
                 "izgotovlenie-flantsev-na-zakaz",
                 "izgotovlenie-rolikov-na-zakaz",
                 "izgotovlenie-shkivov-na-zakaz",
                 "izgotovlenie-valov-na-zakaz",
                 "izgotovlenie-vtulok-na-zakaz",
                 "kak-podgotovit-chertezh-dlya-tokarya",
                 "lazernaya-rezka-listovogo-metalla",
                 "tokarnye-i-frezernye-raboty-na-ruchnyh-stankah")


def patch_article_css(text):
    """Insert the responsive CSS block (same as on service pages) into legacy articles."""
    if 'service-pages-responsive-css' in text:
        return text, False
    if '</head>' not in text:
        return text, False
    return text.replace('</head>', ARTICLE_CSS_BLOCK + '\n</head>', 1), True


PHOTO_URL = "izgotovlenie-vtulok-na-zakaz-e1650221854202.jpg"

PHOTO_LEAD = ('Токарная обработка — основной способ получить деталь вращения. '
              'Типовые заказы:</p>')

PHOTO_FIGURE = (
    '<figure style="margin:0;">'
    '<img src="../wp-content/uploads/2026/10/' + PHOTO_URL + '" '
    'alt="Партия токарных деталей — втулки и валы на верстаке" loading="lazy" '
    'style="width:100%;height:auto;border-radius:12px;border:1px solid #dfe6ee;margin:20px 0 8px;">'
    '<figcaption style="font-size:14px;color:#5a6472;margin:0 0 20px;">'
    'Нестандартные детали по чертежам заказчика из Красногорска'
    '</figcaption></figure>')


def patch_tokarnye_photo(text):
    """Insert the real workshop photo (from the homepage cases) once."""
    if PHOTO_URL in text:
        return text, False
    if PHOTO_LEAD not in text:
        return text, False
    return text.replace(PHOTO_LEAD, PHOTO_LEAD + '\n\n' + PHOTO_FIGURE, 1), True


def check_service_page(text):
    bad = []
    if 'lodash-js-after' in text: bad.append('lodash')
    if re.search(r'name="author" content="admin"', text): bad.append('author-meta')
    if 'twitter:label1' in text: bad.append('twitter')
    if re.search(r'og:type" content="article"', text): bad.append('og:article')
    if re.search(r'kubio/query-pagination', text): bad.append('pagination')
    if re.search(r'data-kubio="kubio/text">(?:Tags:|CATEGORIES:)</p>', text): bad.append('tags')
    if 'ym(113864441' not in text: bad.append('metrika')
    return bad


def main():
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('.')
    problems = []
    for slug in SERVICE_SLUGS:
        page = root / slug / 'index.html'
        if not page.exists():
            problems.append('%s: missing' % slug)
            continue
        text = page.read_text(encoding='utf-8')
        text = patch_service_page(text)
        if slug == 'tokarnye-raboty-na-zakaz':
            text, inserted = patch_tokarnye_photo(text)
            if inserted:
                print('inserted tokarnye workshop photo')
        bad = check_service_page(text)
        if slug == 'tokarnye-raboty-na-zakaz' and PHOTO_URL not in text:
            bad = bad + ['photo-missing']
        if bad:
            problems.append('%s: %s' % (slug, ','.join(bad)))
        page.write_text(text, encoding='utf-8')
        print('patched service page: %s (%d bytes)' % (slug, len(text)))
    uslugi = root / 'uslugi' / 'index.html'
    if uslugi.exists():
        text = uslugi.read_text(encoding='utf-8')
        text = patch_uslugi(text)
        if 'ym(113864441' not in text:
            problems.append('uslugi: metrika')
        if 'lodash-js-after' in text:
            problems.append('uslugi: lodash')
        uslugi.write_text(text, encoding='utf-8')
        print('patched uslugi (%d bytes)' % len(text))
    else:
        problems.append('uslugi: missing')
    for slug in ARTICLE_SLUGS:
        page = root / slug / 'index.html'
        if not page.exists():
            print('article not in this tree (skipped): %s' % slug)
            continue
        text = page.read_text(encoding='utf-8')
        text, inserted = patch_article_css(text)
        if inserted:
            print('inserted article responsive css: %s' % slug)
        page.write_text(text, encoding='utf-8')
    if problems:
        print('SERVICES PATCH PROBLEMS:', problems)
        return 1
    print('services_patch_v1: all clean')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
