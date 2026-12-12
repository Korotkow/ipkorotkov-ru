#!/usr/bin/env python3
"""v31: центрирование СДЭК-абзаца на ПК.

Абзац «Телефон горячей линии СДЭК...» прижат к левому краю (боковые поля 0).
На dostavka_i_regiony блок ограничен правилом .entry-content:not(.wc-tab) > *
{max-width:840px}, на kontakty этого правила нет — поэтому auto-поля там дают 0.
Решение: margin auto И max-width:840px прямо в инлайне абзаца — центрирование
не зависит от внешнего CSS. Идемпотентно: OLD/OLD_B после замены не встречаются.
"""
import glob, os, sys

OLD = "margin:16px 0 10px;text-align:center;font-family:Mulish,Helvetica,Arial,sans-serif;"
OLD_B = "margin:16px auto 10px;text-align:center;font-family:Mulish,Helvetica,Arial,sans-serif;"
NEW = "margin:16px auto 10px;max-width:840px;text-align:center;font-family:Mulish,Helvetica,Arial,sans-serif;"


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
        n = text.count(OLD) + text.count(OLD_B)
        if not n:
            continue
        text = text.replace(OLD, NEW).replace(OLD_B, NEW)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        total += n
        print("center_fix:", os.path.relpath(path, site).replace(os.sep, "/"), n)
    print("center_fix total:", total)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "site"))
