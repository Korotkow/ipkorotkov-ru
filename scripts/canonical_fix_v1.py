#!/usr/bin/env python3
"""Canonical fix v1: canonical на саму страницу для самостоятельных страниц.

Цель — любой каталог сайта (gh-pages при публикации и копия исходников в main).
Запускается из build_articles_v2.py. Идемпотентно.

Заменяет canonical, указывающий на главную, только внутри перечисленных страниц
(их собственных файлов), чтобы не задеть главную, у которой canonical на главную —
правильный. Страница должна быть самостоятельной и индексируемой; теги-архивы
здесь не перечислены сознательно (их индексация решается отдельно).
"""
import sys
from pathlib import Path

PAGES = {
    "dostavka_i_regiony/index.html": "https://ipkorotkov.ru/dostavka_i_regiony/",
    "kontakty/index.html": "https://ipkorotkov.ru/kontakty/",
}

OLD_CANON = '<link rel="canonical" href="https://ipkorotkov.ru/" />'


def main(site: str) -> int:
    base = Path(site)
    any_file = False
    for page_rel, self_url in PAGES.items():
        page = base / page_rel
        if not page.exists():
            print("canonical_fix: page not found:", page)
            continue
        any_file = True
        text = page.read_text(encoding="utf-8")
        new = f'<link rel="canonical" href="{self_url}" />'
        n = text.count(OLD_CANON)
        if n > 1:
            print(f"canonical_fix: SKIP {page_rel} — {n} matches, too risky")
            continue
        if n == 1:
            text = text.replace(OLD_CANON, new, 1)
            page.write_text(text, encoding="utf-8")
            print(f"canonical_fix: fixed {page_rel} -> {self_url}")
        else:
            print(f"canonical_fix: nothing to change for {page_rel}")
    if not any_file:
        print("canonical_fix: no target pages in", base)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "site"))
