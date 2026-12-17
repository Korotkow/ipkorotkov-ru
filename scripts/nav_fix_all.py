#!/usr/bin/env python3
"""Unify the top navigation bar across every page of the site (v2).

One identical top bar everywhere: <nav class="site-nav"> with five links
(Главная, Услуги, Доставка и регионы, Контакты, Статьи) and the same inline
stylesheet. Legacy header blocks are replaced in place:

- <header class="top">...: generated minimal-design articles (build_articles_v2);
- <div class="top">...</div></div></div>: the older mini template pages
  (/stati/, otrezka-zagotovki, ustanovka-zagotovki).

Pages that already carry the unified bar (the GitHub-mirror pages patched by
unify_navigation_v1) are left untouched. The fixer is idempotent.

Usage:  python3 scripts/nav_fix_all.py <target-site-dir>
"""
import re
import sys
from pathlib import Path

NAV = ('<nav class="site-nav" aria-label="Основная навигация"><div class="site-nav-inner">\n'
       '<a href="/">Главная</a>\n'
       '<a href="/uslugi/">Услуги</a>\n'
       '<a href="/dostavka_i_regiony/">Доставка и регионы</a>\n'
       '<a href="/kontakty/">Контакты</a>\n'
       '<a href="/stati/">Статьи</a>\n'
       '</div></nav>')

STYLE = ('<style id="unified-top-nav">\n'
         '.site-nav{width:100%;background:#fff;border-bottom:1px solid #dfe5ec;position:relative;z-index:20}\n'
         '.site-nav-inner{max-width:1120px;margin:0 auto;padding:11px 20px;display:flex;align-items:center;justify-content:center;flex-wrap:wrap;gap:8px 26px}\n'
         '.site-nav a{display:inline-block;color:#205f9d;text-decoration:none;font:600 15px/1.4 Arial,sans-serif;padding:5px 0}\n'
         '.site-nav a:hover,.site-nav a:focus{text-decoration:underline;color:#173f68}\n'
         '@media(max-width:640px){.site-nav-inner{justify-content:flex-start;padding:10px 16px;gap:7px 17px}.site-nav a{font-size:14px}}\n'
         '</style>')

def patch(path: Path) -> bool:
    try:
        data = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return False
    if 'id="unified-top-nav"' in data:
        return False
    has_legacy = ('<header class="top">' in data) or ('<div class="top">' in data)
    if '<nav class="site-nav"' in data and not has_legacy:
        return False  # unified bar already present (mirror pages)
    m = re.search(r'<header class="top">.*?</header>', data, flags=re.S)
    if not m:
        m = re.search(r'<div class="top">.*?</div></div></div>', data, flags=re.S)
    if not m:
        return False
    data = data[:m.start()] + NAV + data[m.end():]
    if "</head>" in data:
        data = data.replace("</head>", STYLE + "\n</head>", 1)
    else:
        data = STYLE + "\n" + data
    path.write_text(data, encoding="utf-8")
    return True

def main(root: str) -> int:
    base = Path(root)
    if not base.is_dir():
        print("nav_fix_all: directory not found:", base)
        return 0
    changed = sum(1 for page in base.rglob("*.html") if patch(page))
    print("nav_fix_all changed pages:", changed, "in", base)
    return 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "."))
