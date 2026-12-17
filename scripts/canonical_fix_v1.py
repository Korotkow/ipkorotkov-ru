#!/usr/bin/env python3
"""Canonical/robots fix v1: метаданные индексации для отдельных страниц.

Цель — любой каталог сайта (gh-pages при публикации и копия исходников в main).
Запускается из build_articles_v2.py ДО коммита исходников. Идемпотентно.

PAGES — самостоятельные индексируемые страницы: canonical, указывающий на
главную, заменяется на собственный URL страницы (главная не в списке — её
canonical на главную правильный).

TAG_PAGES — архивы тегов /tag/*: по решению владельца закрыты от индексации:
  - meta robots меняется с "index, follow, ..." на "noindex, follow, ...";
  - canonical заменяется на собственный URL (совместимо с noindex);
  - сами страницы не удаляются, статьи не меняются, теги убираются из sitemap
    отдельно (sitemap.xml правится напрямую).

Замены выполняются только по точным строкам; при более чем одном совпадении
файл пропускается с предупреждением (безопасность важнее результата).
"""
import sys
from pathlib import Path

PAGES = {
    "dostavka_i_regiony/index.html": "https://ipkorotkov.ru/dostavka_i_regiony/",
    "kontakty/index.html": "https://ipkorotkov.ru/kontakty/",
}

TAG_PAGES = {
    "tag/frezernye-raboty/index.html": "https://ipkorotkov.ru/tag/frezernye-raboty/",
    "tag/izgotovlenie-po-chertezham/index.html": "https://ipkorotkov.ru/tag/izgotovlenie-po-chertezham/",
    "tag/metalloobrabotka/index.html": "https://ipkorotkov.ru/tag/metalloobrabotka/",
    "tag/tokarnye-raboty/index.html": "https://ipkorotkov.ru/tag/tokarnye-raboty/",
}

OLD_CANON = '<link rel="canonical" href="https://ipkorotkov.ru/" />'

ROBOTS_INDEX = ("<meta name='robots' content='index, follow, max-image-preview:large, "
                "max-snippet:-1, max-video-preview:-1' />")
ROBOTS_NOINDEX = ("<meta name='robots' content='noindex, follow, max-image-preview:large, "
                  "max-snippet:-1, max-video-preview:-1' />")


def _canon_self(page: Path, self_url: str) -> None:
    text = page.read_text(encoding="utf-8")
    n = text.count(OLD_CANON)
    if n > 1:
        print(f"canonical_fix: SKIP {page.name} — {n} canonical matches, too risky")
        return
    if n == 1:
        page.write_text(text.replace(OLD_CANON, f'<link rel="canonical" href="{self_url}" />', 1), encoding="utf-8")
        print(f"canonical_fix: canonical fixed for {page.name}")
    else:
        print(f"canonical_fix: canonical already correct for {page.name}")


def _tag_noindex(page: Path, self_url: str) -> None:
    _canon_self(page, self_url)
    text = page.read_text(encoding="utf-8")
    n = text.count(ROBOTS_INDEX)
    if n > 1:
        print(f"canonical_fix: SKIP robots for {page.name} — {n} matches, too risky")
        return
    if n == 1:
        page.write_text(text.replace(ROBOTS_INDEX, ROBOTS_NOINDEX, 1), encoding="utf-8")
        print(f"canonical_fix: robots set to noindex,follow for {page.name}")
    else:
        print(f"canonical_fix: robots already noindex for {page.name}")


def main(site: str) -> int:
    base = Path(site)
    any_file = False
    for page_rel, self_url in PAGES.items():
        page = base / page_rel
        if not page.exists():
            print("canonical_fix: page not found:", page)
            continue
        any_file = True
        _canon_self(page, self_url)
    for page_rel, self_url in TAG_PAGES.items():
        page = base / page_rel
        if not page.exists():
            print("canonical_fix: page not found:", page)
            continue
        any_file = True
        _tag_noindex(page, self_url)
    if not any_file:
        print("canonical_fix: no target pages in", base)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "site"))
