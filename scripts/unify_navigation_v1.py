#!/usr/bin/env python3
"""Replace broken legacy Kubio responsive navigation with one static site menu.

The old exported pages contain two WordPress/Kubio menu variants (desktop
dropdown and mobile accordion). Their Kubio stylesheets are not part of the
GitHub Pages repository, so the responsive visibility rules are unavailable.
This idempotent fixer hides those legacy menu containers and adds one
responsive, accessible static navigation to every affected HTML page.
"""
import re
import sys
from pathlib import Path

STYLE = """<style id="static-unified-navigation">
.kubio-dropdown-menu,.kubio-accordion-menu,
.wp-block-kubio-dropdown-menu,.wp-block-kubio-accordion-menu,
.wp-block-kubio-navigation-section__nav,
.wp-block-kubio-menu-offscreen,
.wp-block-kubio-menu-offscreen__offscreenOverlay,
.h-navigation-padding,
[data-kubio="kubio/navigation"]{display:none!important}
.site-nav{width:100%;background:#fff;border-bottom:1px solid #dfe5ec;position:relative;z-index:20}
.site-nav-inner{max-width:1120px;margin:0 auto;padding:11px 20px;display:flex;align-items:center;justify-content:center;flex-wrap:wrap;gap:8px 26px}
.site-nav a{display:inline-block;color:#205f9d;text-decoration:none;font:600 15px/1.4 Arial,sans-serif;padding:5px 0}
.site-nav a:hover,.site-nav a:focus{text-decoration:underline;color:#173f68}
@media(max-width:640px){.site-nav-inner{justify-content:flex-start;padding:10px 16px;gap:7px 17px}.site-nav a{font-size:14px}}
</style>"""

NAV = """<nav class="site-nav" aria-label="Основная навигация"><div class="site-nav-inner">
<a href="/">Главная</a>
<a href="/uslugi/">Услуги</a>
<a href="/dostavka_i_regiony/">Доставка и регионы</a>
<a href="/kontakty/">Контакты</a>
<a href="/stati/">Статьи</a>
</div></nav>"""

# v2: replace the legacy light header of the generated articles and the dark
# mini-template header of the static pages with one identical top bar.
NAV2 = ('<nav class="site-nav" aria-label="Основная навигация"><div class="site-nav-inner">\n'
        '<a href="/">Главная</a>\n'
        '<a href="/uslugi/">Услуги</a>\n'
        '<a href="/dostavka_i_regiony/">Доставка и регионы</a>\n'
        '<a href="/kontakty/">Контакты</a>\n'
        '<a href="/stati/">Статьи</a>\n'
        '</div></nav>')

STYLE2 = ('<style id="unified-top-nav">\n'
          '.site-nav{width:100%;background:#fff;border-bottom:1px solid #dfe5ec;position:relative;z-index:20}\n'
          '.site-nav-inner{max-width:1120px;margin:0 auto;padding:11px 20px;display:flex;align-items:center;justify-content:center;flex-wrap:wrap;gap:8px 26px}\n'
          '.site-nav a{display:inline-block;color:#205f9d;text-decoration:none;font:600 15px/1.4 Arial,sans-serif;padding:5px 0}\n'
          '.site-nav a:hover,.site-nav a:focus{text-decoration:underline;color:#173f68}\n'
          '@media(max-width:640px){.site-nav-inner{justify-content:flex-start;padding:10px 16px;gap:7px 17px}.site-nav a{font-size:14px}}\n'
          '</style>')

# v2.2: the parallel "services" publish scripts inject a second top nav
# (article-site-nav: brand + 4 links) on top of the unified bar. Drop both the
# block and its dead stylesheet everywhere it is still present.
ARTICLE_NAV_RE = re.compile(r'[ \t]*<nav class="article-site-nav".*?</nav>\s*', flags=re.S)
ARTICLE_NAV_STYLE_RE = re.compile(r'[ \t]*<style id="article-site-navigation">.*?</style>\s*', flags=re.S)

def patch(path: Path) -> bool:
    try:
        data = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return False

    original = data

    # Hide the complete legacy Kubio navigation shell, not just its inner menu.
    # Older exported pages retain desktop/mobile wrappers whose labels and
    # spacing can leak into the layout when the original Kubio CSS is absent.
    legacy_nav = re.search(
        r"""data-kubio=["']kubio/navigation["']|""",
        data, flags=re.I
    ) or re.search(
        r"""class=["'][^"']*(?:wp-block-kubio-navigation-section__nav|wp-block-kubio-menu-offscreen|kubio-dropdown-menu|kubio-accordion-menu)""",
        data, flags=re.I
    )
    if legacy_nav:
        static_style_re = re.compile(
            r'<style id="static-unified-navigation">.*?</style>', flags=re.S
        )
        if static_style_re.search(data):
            data = static_style_re.sub(STYLE, data, count=1)
        elif "</head>" in data:
            data = data.replace("</head>", STYLE + "\\n</head>", 1)

    # v2.2: drop the legacy article-site-nav block and its stylesheet before
    # any other handling, on every page.
    article_nav_removed = bool(ARTICLE_NAV_RE.search(data) or ARTICLE_NAV_STYLE_RE.search(data))
    if article_nav_removed:
        data = ARTICLE_NAV_RE.sub("", data)
        data = ARTICLE_NAV_STYLE_RE.sub("", data)

    # v2: replace the legacy generated-article header and the dark mini-template
    # header with the same unified top bar (before the Kubio handling below).
    # Breadcrumbs ("Главная / Статьи / ...") duplicate the top menu, so they are
    # removed together with the legacy header swap.
    crumbs_re = re.compile(r'<div class="crumbs">.*?</div>\s*', flags=re.S)
    if ('id="unified-top-nav"' in data) and crumbs_re.search(data):
        data = crumbs_re.sub("", data, count=1)
    elif ('<header class="top">' in data) or ('<div class="top">' in data):
        hm = re.search(r'<header class="top">.*?</header>', data, flags=re.S)
        if not hm:
            hm = re.search(r'<div class="top">.*?</div></div></div>', data, flags=re.S)
        if hm:
            data = data[:hm.start()] + NAV2 + data[hm.end():]
            if crumbs_re.search(data):
                data = crumbs_re.sub("", data, count=1)
            if "</head>" in data:
                data = data.replace("</head>", STYLE2 + "\n</head>", 1)
            else:
                data = STYLE2 + "\n" + data

    # Generated minimal-design articles already use their own unified nav.
    elif ('class="site-nav"' not in data) and (
        "kubio-dropdown-menu" in data or "kubio-accordion-menu" in data
    ):
        if 'id="static-unified-navigation"' not in data:
            if "</head>" in data:
                data = data.replace("</head>", STYLE + "\n</head>", 1)
            else:
                data = STYLE + "\n" + data
        if "<body" in data:
            data, n = re.subn(r"(<body\b[^>]*>)", r"\1\n" + NAV, data, count=1, flags=re.I)
            if not n:
                print("WARNING: body tag not found:", path)
                return False
        else:
            print("WARNING: body tag not found:", path)
            return False

    if data != original:
        path.write_text(data, encoding="utf-8")
        print(("article nav removed" if article_nav_removed else "patched"), ":", path)
        return True
    return False

def main(root: str) -> int:
    base = Path(root)
    if not base.is_dir():
        print("unify_navigation: directory not found:", base)
        return 0
    changed = sum(1 for page in base.rglob("*.html") if patch(page))
    print("unify_navigation changed pages:", changed, "in", base)
    return 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "site"))
