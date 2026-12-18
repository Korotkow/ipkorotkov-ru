#!/usr/bin/env python3
"""Targeted site fixes for ipkorotkov.ru.

Runs against both the main source checkout and the gh-pages build target.
Only known pages/strings are changed; missing pages and already-correct values
are skipped. The script is intentionally idempotent.
"""
import html
import re
import sys
from pathlib import Path

H1S = {
    "chertezhi-na-zakaz-kakie-dannye-nuzhny": "Чертежи на заказ: какие исходные данные нужны",
    "iz-chem-delayut-vtulki": "Из чего делают втулки: бронза, сталь, капролон",
    "izgotovlenie-detali-po-chertezham": "Изготовление деталей по чертежам заказчика",
    "izgotovlenie-flantsev-na-zakaz": "Изготовление фланцев на заказ",
    "izgotovlenie-rolikov-na-zakaz": "Изготовление роликов на заказ",
    "izgotovlenie-shkivov-na-zakaz": "Изготовление шкивов на заказ",
    "izgotovlenie-valov-na-zakaz": "Изготовление валов на заказ",
    "izgotovlenie-vtulok-na-zakaz": "Изготовление втулок на заказ",
    "kak-podgotovit-chertezh-dlya-tokarya": "Как подготовить чертёж для токаря",
    "lazernaya-rezka-listovogo-metalla": "Лазерная резка листового металла",
    "tokarnye-i-frezernye-raboty-na-ruchnyh-stankah": "Токарные и фрезерные работы на ручных станках",
    "tokarnye-raboty-na-zakaz": "Токарные работы на заказ",
}

CANONICAL = (
    '<link rel="canonical" href="https://ipkorotkov.ru/" />',
    '<link rel="canonical" href="https://ipkorotkov.ru/tokarnye-raboty-na-zakaz/" />',
)
OLD_SIZE_CLAIMS = (
    "Габариты и вес неограничены.",
    "Габариты и вес не ограничены.",
    "Габариты и вес неограничены",
    "Габариты и вес не ограничены",
)
NEW_SIZE_CLAIM = (
    "Размеры изготавливаемых деталей — длина до 1 м, диаметр до Ø330 мм. "
    "Габариты и вес отправления согласуем перед отправкой."
)

MENU_RE = re.compile(
    r'(<li id="menu-item-articles"[^>]*>.*?</li>\s*)'
    r'(<li id="menu-item-contacts"[^>]*>.*?</li>)',
    re.I | re.S,
)
ENTRY_RE = re.compile(
    r'(<div class="entry-content[^"]*wp-block-post-content[^"]*wp-block-post-content-is-layout-flow[^"]*">)',
    re.I,
)

OFFICE_CARD_RE = re.compile(
    r'(?P<prefix><!--[^\\n]*-->\\s*)?(?P<card><div class="office-card">[^\\n]*</div>)'
)

def dedupe_office_cards(data: str):
    """Remove only byte-distinct office cards with identical visible content."""
    seen = set()
    spans = []
    for match in OFFICE_CARD_RE.finditer(data):
        card = match.group("card").replace("</p</div>", "</p></div>")
        visible = html.unescape(re.sub(r"<[^>]*>", " ", card))
        key = " ".join(visible.casefold().split())
        if key in seen:
            spans.append((match.start(), match.end()))
        else:
            seen.add(key)
    for start, end in reversed(spans):
        data = data[:start] + data[end:]
    data = data.replace("</p</div>", "</p></div>")
    return data, len(spans)

def patch_page(page: Path, slug: str) -> bool:
    data = page.read_text(encoding="utf-8")
    original = data

    if slug in H1S and not re.search(r"<h1\b", data, re.I):
        match = ENTRY_RE.search(data)
        if match:
            heading = '<h1 class="wp-block-heading">' + H1S[slug] + "</h1>\n"
            data = data[:match.end()] + "\n" + heading + data[match.end():]
            print("H1 added:", slug)
        else:
            print("WARNING: entry-content anchor not found:", slug)

    if slug == "tokarnye-raboty-na-zakaz":
        old, new = CANONICAL
        if data.count(old) == 1:
            data = data.replace(old, new, 1)
            print("canonical fixed:", slug)

    if slug == "dostavka_i_regiony":
        data, removed_cards = dedupe_office_cards(data)
        if removed_cards:
            print("duplicate SDEK office cards removed:", removed_cards)
        if "</p</div>" not in data and "</p</div>" in original:
            print("malformed office-card closing tag fixed")
        for old in OLD_SIZE_CLAIMS:
            if old in data:
                data = data.replace(old, NEW_SIZE_CLAIM, 1)
                print("delivery dimensions corrected")
                break

    # Navigation order required by the site specification: Contacts, then Articles.
    data, n = MENU_RE.subn(lambda m: m.group(2) + m.group(1), data, count=1)
    if n:
        print("menu order corrected:", slug)

    if data != original:
        page.write_text(data, encoding="utf-8")
        return True
    return False

def main(root: str) -> int:
    base = Path(root)
    if not base.is_dir():
        print("site_quality_fix: directory not found:", base)
        return 0
    changed = 0
    for slug in H1S:
        page = base / slug / "index.html"
        if page.is_file() and patch_page(page, slug):
            changed += 1
    for slug in ("dostavka_i_regiony", "kontakty"):
        page = base / slug / "index.html"
        if page.is_file() and patch_page(page, slug):
            changed += 1

    # Apply the same navigation order to every page, including articles not
    # included in the targeted H1 list and pages built in the minimal design.
    menu_pages = 0
    for page in base.rglob("*.html"):
        try:
            data = page.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            continue
        fixed, n = MENU_RE.subn(lambda m: m.group(2) + m.group(1), data, count=1)
        if n and fixed != data:
            page.write_text(fixed, encoding="utf-8")
            menu_pages += 1
    print("site_quality_fix changed pages:", changed, "menu pages:", menu_pages, "in", base)
    return 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "site"))
