#!/usr/bin/env python3
"""v32: отключение капчи-страницы FormSubmit на страницах с формой.

FormSubmit показывает свою страницу-капчу ('Almost There'), если форма
не отправляет скрытое поле _captcha=false. Скрипт вставляет это поле
сразу после открывающего тега <form class="contact-form-modern"...>
во всех *.html сайта. Идемпотентно: страницы с полем пропускаются.
"""
import glob
import os
import sys

FORMSUBMIT_MARK = '<input type="hidden" name="_captcha" value="false">'


def main(site):
    if not os.path.isdir(site):
        alt = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), site)
        if os.path.isdir(alt):
            site = alt
        else:
            print("form_fix: site dir not found:", site)
            return 0
    total = 0
    for path in sorted(glob.glob(os.path.join(site, "**", "*.html"), recursive=True)):
        try:
            with open(path, encoding="utf-8") as f:
                text = f.read()
        except Exception:
            continue
        if "formsubmit.co" not in text or FORMSUBMIT_MARK in text:
            continue
        idx = text.find('<form class="contact-form-modern"')
        if idx < 0:
            continue
        gt = text.find(">", idx)
        if gt < 0:
            continue
        text = text[:gt + 1] + "\n  " + FORMSUBMIT_MARK + text[gt + 1:]
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        total += 1
        print("form_fix:", os.path.relpath(path, site).replace(os.sep, "/"))
    print("form_fix total:", total)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "site"))
