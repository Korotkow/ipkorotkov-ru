# -*- coding: utf-8 -*-
"""wp_detox_v2 — очистка мёртвых CSS-классов и Forminator CSS со статических страниц.

Для каждой страницы:
  1. Собирает все классы из class="..." (вне <script>/<style>).
  2. Собирает все CSS-классы: инлайн-стили + внешние CSS (link href, читается с диска).
  3. Собирает все JS-тексты: инлайн-скрипты + внешние скрипты (src, с диска).
  4. Класс считается мёртвым, если его нет ни в CSS (как селектор), ни как
     подстрока в JS, и его имя не содержит защитных подстрок (динамика JS:
     offscreen/accordion/dropdown/mobile и т.п.). Мёртвые классы срезаются из
     class-атрибутов — селекторы CSS не сопоставляются по подстрокам, JS тоже,
     поэтому срез безопасен.
  5. Удаляет link-теги мёртвых Forminator CSS (разметки Forminator на страницах
     больше нет — только наша форма с cf-* классами): intlTelInput, icons,
     form-base, form-full, utilities, grid, form-80 (~155 КБ на главную).

НЕ трогает: классы внутри <script>/<style>, живые CSS-классы, файлы CSS на диске.
Пропускает файлы без <style>: без CSS на странице любой класс выглядит мёртвым
(урок 18.12: v2 срезал class="lead" из исходников статей scripts/articles).
Идемпотентен. Нужен запуск после wp_detox_v1 (CSS/JS-мусор уже удалён).
"""
import re
import sys
import os
import glob

GUARD_SUBS = [
    "offscreen", "accordion", "dropdown", "mobile", "sticky", "lazy", "animate",
    "modal", "popup", "current", "active", "focus", "hover", "selected",
    "open", "show", "hide", "scroll", "wpcf7", "forminator", "intlTel", "masked",
]

DEAD_CSS_LINK_RE = r'<link[^>]*href=[\'\"][^\'\"]*(?:forminator|intlTelInput)[^\'\"]*\.css[^\'\"]*[\'\"][^>]*>\s*'

def css_classes(css):
    return set(re.findall(r'\.(-?[A-Za-z_][\w-]*)', css))

def html_classes(html):
    out = {}
    for m in re.finditer(r'class=[\'\"]([^\'\"]+)[\'\"]', html):
        for c in m.group(1).split():
            out[c] = out.get(c, 0) + 1
    return out

def split_outside_script_style(html):
    ranges, pos = [], 0
    for m in re.finditer(r'<(script|style)\b[^>]*>.*?</\1\s*>', html, flags=re.S | re.I):
        if m.start() > pos:
            ranges.append((pos, m.start()))
        pos = m.end()
    if pos < len(html):
        ranges.append((pos, len(html)))
    return ranges

def read_local(base, href):
    fn = os.path.join(base, href.strip().replace("../", ""))
    if os.path.exists(fn):
        try:
            with open(fn, encoding="utf-8", errors="replace") as f:
                return f.read()
        except Exception:
            return ""
    return ""

def page_detox(html, base):
    css_all = ""
    for body in re.findall(r'<style[^>]*>(.*?)</style>', html, flags=re.S):
        css_all += body
    for m in re.finditer(r'<link\b[^>]*href=[\'\"]([^\'\"]+\.css[^\'\"]*)[\'\"][^>]*>', html):
        css_all += read_local(base, m.group(1))
    js_all = ""
    for body in re.findall(r'<script\b[^>]*>(.*?)</script>', html, flags=re.S):
        js_all += body
    for m in re.finditer(r'<script\b[^>]*src=[\'\"]([^\'\"]+)[\'\"][^>]*>', html):
        js_all += read_local(base, m.group(1))

    cssc = css_classes(css_all)
    # count classes only in real markup (outside script/style): JS strings may
    # contain class-like text that never gets stripped
    classes = {}
    for (a, b) in split_outside_script_style(html):
        for c, n in html_classes(html[a:b]).items():
            classes[c] = classes.get(c, 0) + n
    dead = set()
    for c in classes:
        if c in cssc or c in js_all:
            continue
        if any(g in c for g in GUARD_SUBS):
            continue
        dead.add(c)

    changed = False
    if dead:
        ranges = split_outside_script_style(html)

        def strip_chunk(chunk):
            def repl(m):
                quote = m.group(1)
                orig = m.group(2).split()
                kept = [c for c in orig if c not in dead]
                if len(kept) == len(orig):
                    return m.group(0)
                return 'class=' + quote + ' '.join(kept) + quote
            return re.sub(r'class=([\'\"])([^\'\"]*)\1', repl, chunk)

        parts, pos = [], 0
        for (a, b) in ranges:
            parts.append(html[pos:a])
            parts.append(strip_chunk(html[a:b]))
            pos = b
        parts.append(html[pos:])
        html = "".join(parts)
        changed = changed or bool(dead)

    # мёртвые Forminator CSS — разметки больше нет, cf-* — наша вёрстка
    html, n_css = re.subn(DEAD_CSS_LINK_RE, "", html)
    if n_css:
        changed = True

    return html, (1 if changed else 0), dead

def main():
    target = sys.argv[1] if len(sys.argv) > 1 else "site"
    count = 0
    for path in glob.glob(os.path.join(target, "**", "*.html"), recursive=True):
        try:
            with open(path, encoding="utf-8", errors="replace") as f:
                h = f.read()
        except Exception:
            continue
        if "<style" not in h.lower():
            # no inline CSS on this page: any class would look dead (article
            # sources, fragments). Stripping classes there is destructive.
            continue
        base = os.path.dirname(path)
        nh, ch, _ = page_detox(h, base)
        if ch:
            with open(path, "w", encoding="utf-8") as f:
                f.write(nh)
            count += 1
    print("[wp_detox_v2] changed: %d" % count)

if __name__ == "__main__":
    main()
