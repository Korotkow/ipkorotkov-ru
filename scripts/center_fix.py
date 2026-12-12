#!/usr/bin/env python3
"""v31: центрирование СДЭК-абзаца на ПК.

Абзац «Телефон горячей линии СДЭК...» имеет max-width 840px, но сам блок
прижат к левому краю (боковые поля 0), поэтому на широких экранах он
выглядит прижатым влево. Заменяем боковые поля на auto — блок встаёт
по центру на любой ширине экрана. Идемпотентно: OLD после замены не встречается.
"""
import glob, os, sys

OLD = "margin:16px 0 10px;text-align:center;font-family:Mulish,Helvetica,Arial,sans-serif;"
NEW = "margin:16px auto 10px;text-align:center;font-family:Mulish,Helvetica,Arial,sans-serif;"


def main(site):
    if not os.path.isdir(site):
        alt = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), site)
        if os.path.isdir(alt):
            site = alt
        else:
            print("center_fix: site dir not found:", site)
            return 0
    total = 0
    for path in sorted(glob.glob(os.path.join(site, "**", "*.html"), recursive=True)):
        try:
            with open(path, encoding="utf-8") as f:
                text = f.read()
        except Exception:
            continue
        n = text.count(OLD)
        if not n:
            continue
        text = text.replace(OLD, NEW)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        total += n
        print("center_fix:", os.path.relpath(path, site).replace(os.sep, "/"), n)
    print("center_fix total:", total)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "site"))
