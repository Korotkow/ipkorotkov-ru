#!/usr/bin/env python3
"""Replace broken legacy Kubio responsive navigation with one static site menu.

The old exported pages contain two WordPress/Kubio menu variants (desktop
dropdown and mobile accordion). Their Kubio stylesheets are not part of the
GitHub Pages repository, so the responsive visibility rules are unavailable.
This idempotent fixer hides those legacy menu containers and adds one
responsive, accessible static navigation to every affected HTML page.
"""
import sys
from pathlib import Path

STYLE = """<style id="static-unified-navigation">
.kubio-dropdown-menu,.kubio-accordion-menu,
.wp-block-kubio-dropdown-menu,.wp-block-kubio-accordion-menu{display:none!important}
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

def patch(path: Path) -> bool:
    try:
        data = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return False

    # Generated minimal-design articles already use their own unified nav.
    if 'class="site-nav"' in data:
        return False
    if "kubio-dropdown-menu" not in data and "kubio-accordion-menu" not in data:
        return False
    original = data

    if 'id="static-unified-navigation"' not in data:
        if "</head>" in data:
            data = data.replace("</head>", STYLE + "\n</head>", 1)
        else:
            data = STYLE + "\n" + data

    if "<body" in data:
        import re
        data, n = re.subn(r"(<body\\b[^>]*>)", r"\\1\n" + NAV, data, count=1, flags=re.I)
        if not n:
            print("WARNING: body tag not found:", path)
            return False
    else:
        print("WARNING: body tag not found:", path)
        return False

    if data != original:
        path.write_text(data, encoding="utf-8")
        print("unified navigation:", path)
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
