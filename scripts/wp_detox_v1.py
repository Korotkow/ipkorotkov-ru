# -*- coding: utf-8 -*-
"""wp_detox_v1 — очистка WordPress-следов со статических страниц ipkorotkov.ru (слой 1).

Удаляет:
  - видимые WP-блоки: даты публикации, рубрики/метки, "Следующая", комментарии
    (список + форма), сайдбар-виджеты (Поиск, Свежие комментарии);
  - head-мусор: generator, RSD, wlwmanifest, shortlink, api.w.org, oEmbed,
    rss/atom feeds, ссылки на s.w.org/stats.wp.com/wp-json, дубли preload;
  - трекинг WordPress.com (stats.wp.com + _stq) — утечка данных на сторонний домен;
  - emoji-стек WP (script/style/module-loader);
  - мёртвые скрипты: весь wp-includes/js/dist (React-стек), iconvert-promoter
    (попапы), masonry/imagesloaded/comment-reply, Forminator (admin-ajax 404);
  - соответствующие inline-скрипты и инлайн-CSS плагинов;
  - wp-* классы у тега <body> (не используются в CSS);
  - data-kubio-component="masonry" (без jquery.masonry всё равно не работает).

НЕ трогает: Kubio frontend/scripts + jQuery (мобильное меню, вёрстка),
kubio/wp-block классы (живые CSS-селекторы), JSON-LD, canonical/og, нашу форму
(data-cfajax="v34"), кастомные скрипты (.metal-seo-delivery, sdekFilter).
Идемпотентен.
"""
import re
import sys
import os
import glob

def balanced_end(html, open_pos):
    depth = 0
    for m in re.finditer(r'<div\b[^>]*>|</div\s*>', html[open_pos:], flags=re.I):
        if m.group(0).lower().startswith('<div'):
            depth += 1
        else:
            depth -= 1
            if depth == 0:
                return open_pos + m.end()
    return len(html)

def remove_kubio_blocks(html, ktype):
    out, pos, n = html, 0, 0
    while True:
        m = re.search(r'<div\b[^>]*data-kubio="' + re.escape(ktype) + r'"[^>]*>', out[pos:], flags=re.I)
        if not m:
            break
        start = pos + m.start()
        end = balanced_end(out, start)
        out = out[:start] + out[end:]
        pos = start
        n += 1
    return out, n

def remove_column_containing(html, needle_re):
    out, n = html, 0
    while True:
        m = re.search(needle_re, out)
        if not m:
            break
        col = None
        for cm in re.finditer(r'<div\b[^>]*data-kubio="kubio/column"[^>]*>', out[:m.start()], flags=re.I):
            col = cm
        if not col:
            break
        start = col.start()
        end = balanced_end(out, start)
        if end <= m.start():
            break
        out = out[:start] + out[end:]
        n += 1
        if n > 10:
            break
    return out, n

HEAD_LINK_PATS = [
    r'<link[^>]*rel="EditURI"[^>]*>\s*',
    r"<link[^>]*rel='EditURI'[^>]*>\s*",
    r'<link[^>]*rel="wlwmanifest"[^>]*>\s*',
    r"<link[^>]*rel='wlwmanifest'[^>]*>\s*",
    r"<link[^>]*rel='shortlink'[^>]*>\s*",
    r'<link[^>]*rel="shortlink"[^>]*>\s*',
    r'<link[^>]*rel="https://api\.w\.org/"[^>]*>\s*',
    r'<link[^>]*oembed[^>]*>\s*',
    r'<link[^>]*type="application/rss\+xml"[^>]*>\s*',
    r'<link[^>]*type="application/atom\+xml"[^>]*>\s*',
    r'<link[^>]*(?:s\.w\.org|stats\.wp\.com|/wp-json/)[^>]*>\s*',
]

SCR_PATS = [
    r'<script[^>]*src="[^"]*wp-includes/js/dist/[^"]*"[^>]*>\s*</script>\s*',
    r'<script[^>]*src="[^"]*iconvert-promoter/[^"]*"[^>]*>\s*</script>\s*',
    r'<script[^>]*src="[^"]*(?:masonry|imagesloaded|comment-reply)[^"]*"[^>]*>\s*</script>\s*',
    r'<script[^>]*src="[^"]*stats\.wp\.com[^"]*"[^>]*>\s*</script>\s*',
    r'<script[^>]*src="[^"]*(?:forminator|jquery\.validate|front\.multi|intlTelInput)[^"]*"[^>]*>\s*</script>\s*',
]

INLINE_PATS = [
    r'<script[^>]*>\s*\(\s*async function \(\) \{ const getTimestamp.*?</script>\s*',
    r'<script id="iconvertpr-popups-main-js-before"[^>]*>.*?</script>\s*',
    r'<script id="iconvertpr-popups-main-js-extra"[^>]*>.*?</script>\s*',
    r'<script[^>]*>\s*var cs_promo_settings.*?</script>\s*',
    r'<script[^>]*>\s*wp\.i18n\.setLocaleData[^<]*</script>\s*',
    r'<script[^>]*>\s*\( function\( domain, translations \).*?</script>\s*',
    r'<script[^>]*>\s*\( function\(\) \{ var userId = 0.*?</script>\s*',
    r'<script[^>]*>\s*_stq = window\._stq.*?</script>\s*',
    r'<script type="speculationrules"[^>]*>.*?</script>\s*',
]

INLINE_MARKER_PATS = [
    r'<script[^>]*>(?:(?!</script>).)*?wp-emoji-settings(?:(?!</script>).)*?</script>\s*',
    r'<script[^>]*>(?:(?!</script>).)*?wp-emoji-loader(?:(?!</script>).)*?</script>\s*',
    r'<script[^>]*>(?:(?!</script>).)*?sourceURL=wp-(?:(?!</script>).)*?</script>\s*',
    r'<script[^>]*>(?:(?!</script>).)*?forminator_get_nonce(?:(?!</script>).)*?</script>\s*',
    r'<script[^>]*>(?:(?!</script>).)*?ForminatorFront(?:(?!</script>).)*?</script>\s*',
    r'<script[^>]*>(?:(?!</script>).)*?Forminator_Cform_Paginations(?:(?!</script>).)*?</script>\s*',
    r'<script[^>]*>(?:(?!</script>).)*?runForminatorFront(?:(?!</script>).)*?</script>\s*',
]

STYLE_PATS = [
    r'<style id="wp-emoji-styles-inline-css"[^>]*>.*?</style>\s*',
    r'<style id="cspromo-block-library-inline-css"[^>]*>.*?</style>\s*',
    r'<style id="jetpack-stats-inline-css"[^>]*>.*?</style>\s*',
]

def detox(h):
    log = []
    for marker, pat in [("Рубрики:", r'<p[^>]*>\s*Рубрики:\s*</p>'),
                        ("Метки:", r'<p[^>]*>\s*Метки:\s*</p>'),
                        ("Свежие комментарии", r'<h4[^>]*>\s*Свежие комментарии\s*</h4>'),
                        ("search-form", r'<form[^>]*class="[^"]*search-form[^"]*"')]:
        h, n = remove_column_containing(h, pat)
        if n: log.append(f"col[{marker}]x{n}")
    for ktype in ['kubio/post-meta', 'kubio/post-categories', 'kubio/post-tags',
                  'kubio/pagination-nav-button', 'kubio/post-comments', 'kubio/post-comments-form',
                  'kubio/search-form', 'kubio/core-latest-comments']:
        h, n = remove_kubio_blocks(h, ktype)
        if n: log.append(f"{ktype}x{n}")
    for p in HEAD_LINK_PATS:
        h, n = re.subn(p, '', h)
        if n: log.append(f"link x{n}")
    h, n = re.subn(r'<meta name="generator"[^>]*>\s*', '', h)
    if n: log.append(f"generator x{n}")
    seen = set(); removed = [0]
    def _pl(m):
        href = re.search(r'href="([^"]+)"', m.group(0))
        key = href.group(1) if href else ""
        if key in seen:
            removed[0] += 1
            return ''
        seen.add(key)
        return m.group(0)
    h = re.sub(r'<link rel="preload"[^>]*>', _pl, h)
    if removed[0]: log.append(f"preload_dup x{removed[0]}")
    h, n = re.subn(r'<script[^>]*wp-emoji[^>]*>\s*</script>\s*|<script id="wp-emoji-settings"[^>]*>.*?</script>\s*', '', h, flags=re.S)
    if n: log.append(f"emoji x{n}")
    for p in STYLE_PATS:
        h, n = re.subn(p, '', h, flags=re.S)
        if n: log.append(f"style x{n}")
    h, n = re.subn(r"<link[^>]*id='(?:iconvertpr|kubio-block-library-dep-fancybox|cspromo)[^']*'[^>]*>\s*", '', h)
    h, n2 = re.subn(r'<link[^>]*id="(?:iconvertpr|kubio-block-library-dep-fancybox|cspromo)[^"]*"[^>]*>\s*', '', h)
    if n + n2: log.append(f"iconvert_css x{n+n2}")
    h, n = re.subn(r"<link[^>]*href='[^']*wp-includes/css/buttons[^']*'[^>]*>\s*", '', h)
    if n: log.append(f"buttons_css x{n}")
    for p in SCR_PATS:
        h, n = re.subn(p, '', h)
        if n: log.append(f"scr x{n}")
    for p in INLINE_PATS:
        h, n = re.subn(p, '', h, flags=re.S)
        if n: log.append(f"inline x{n}")
    for p in INLINE_MARKER_PATS:
        h, n = re.subn(p, '', h, flags=re.S)
        if n: log.append(f"inline_marker x{n}")
    def _body(m):
        cls = re.search(r'class="([^"]*)"', m.group(0))
        if cls:
            keep = [c for c in cls.group(1).split() if not c.startswith('wp-')]
            if keep != cls.group(1).split():
                return m.group(0).replace(cls.group(1), " ".join(keep))
        return m.group(0)
    h2 = re.sub(r'<body[^>]*>', _body, h, count=1)
    if h2 != h: log.append("body_classes"); h = h2
    h, n = re.subn(r' data-kubio-component="masonry"', '', h)
    h, n2 = re.subn(r'(class="[^"]*?)kubio-query-loop--use-masonry ?', r'\1', h)
    if n + n2: log.append(f"masonry_comp x{n+n2}")
    return h, log

def main():
    target = sys.argv[1] if len(sys.argv) > 1 else "site"
    count = 0
    for path in glob.glob(os.path.join(target, "**", "*.html"), recursive=True):
        with open(path, encoding="utf-8", errors="replace") as f:
            h = f.read()
        nh, _ = detox(h)
        if nh != h:
            with open(path, "w", encoding="utf-8") as f:
                f.write(nh)
            count += 1
    print(f"[wp_detox_v1] changed: {count}")

if __name__ == "__main__":
    main()
