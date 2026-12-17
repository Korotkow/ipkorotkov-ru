#!/usr/bin/env python3
"""SEO fix v1: H1, Title и canonical для tokarno-frezernye-raboty.

Цель — любой каталог, содержащий tokarno-frezernye-raboty/index.html
(ветка публикации gh-pages и копия в исходниках main). Запускается из
build_articles_v2.py; проверка проходит на любой цели.

Идемпотентно: H1 вставляется только если в странице нет <h1; замена Title и
canonical выполняется только при встрече старых значений.

Что делает:
  1. Вставляет коммерческий H1 перед лид-абзацем внутри entry-content.
  2. Заменяет старый Title (в <title>, og:title и JSON-LD) на усиленный.
  3. Исправляет canonical, если он указывает на главную, на саму страницу.
Сами страницы и адреса не меняются.
"""
import re
import sys
from pathlib import Path

PAGE = "tokarno-frezernye-raboty/index.html"

OLD_TITLE = "Токарно-фрезерные работы на заказ — Москва и МО | ИП Коротков С.В."
NEW_TITLE = "Токарно-фрезерные работы на заказ: детали по чертежам | Москва и МО"

SELF_URL = "https://ipkorotkov.ru/tokarno-frezernye-raboty/"

H1_HTML = ('<h1 class="wp-block-heading" style="font-family:Mulish,Helvetica,Arial,sans-serif;'
           'font-weight:700;font-size:clamp(24px,4vw,34px);line-height:1.3;'
           'color:rgba(var(--kubio-color-6),1);margin:0 0 18px;">'
           'Токарно-фрезерные работы на заказ в Москве и области</h1>')

ANCHOR_RE = re.compile(
    r'(wp-block-post-content-is-layout-flow">)'
    r'(\s*<p class="wp-block-paragraph">Токарные и фрезерные работы)'
)

CANONICAL_RE = re.compile(r'(<link rel="canonical" href=")https://ipkorotkov\.ru/("\s*/?>)')


def main(site: str) -> int:
    page = Path(site) / PAGE
    if not page.exists():
        print("seo_fix: page not found:", page)
        return 1
    text = page.read_text(encoding="utf-8")
    changed = False

    if "<h1" not in text:
        m = ANCHOR_RE.search(text)
        if not m:
            print("seo_fix: anchor not found in", page)
            return 1
        text = text[: m.end(1)] + "\n" + H1_HTML + text[m.start(2):]
        changed = True
        print("seo_fix: H1 inserted")
    else:
        print("seo_fix: H1 already present, skipped")

    if OLD_TITLE in text:
        text = text.replace(OLD_TITLE, NEW_TITLE)
        changed = True
        print("seo_fix: title replaced (all occurrences)")
    else:
        print("seo_fix: OLD_TITLE not found, skipped")

    if CANONICAL_RE.search(text):
        text = CANONICAL_RE.sub(lambda mm: mm.group(1) + SELF_URL + mm.group(2), text)
        changed = True
        print("seo_fix: canonical fixed ->", SELF_URL)
    else:
        print("seo_fix: canonical already correct, skipped")

    if changed:
        page.write_text(text, encoding="utf-8")
        print("seo_fix: written", page)
    else:
        print("seo_fix: nothing to change")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "site"))
