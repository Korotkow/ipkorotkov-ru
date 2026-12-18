# -*- coding: utf-8 -*-
"""wp_detox_v3 — срез мёртвых CSS-правил из инлайн-<style> (после wp_detox_v2).

На каждой странице (только со следами Kubio инлайн-стилей):
  1. Собирает class-атрибуты (вне script/style) и id-атрибуты.
  2. Разбирает каждый инлайн-<style> на токены с сохранением порядка:
     правило (групповые селекторы целиком), @media/@supports (рекурсивно),
     иные конструкции (@keyframes/@font-face/:root) — целиком.
  3. Селектор считается мёртвым, если ХОТЯ БЫ ОДИН его класс отсутствует
     в class-атрибутах страницы (движку нужен весь селектор для мэтча),
     кроме классов с защитными подстроками (динамика JS: offscreen/accordion/
     dropdown/mobile/sticky/lazy/animate/active/hover/... и т.п.).
     Селекторы с :not/:has/:is/:where — консервативно живые.
     Отсутствующий id не делает селектор мёртвым.
  4. Мёртвые селекторы вырезаются из групп; группа без живых селекторов
     удаляется целиком. Порядок правил не меняется (каскад сохраняется).
  5. Стили с id, содержащим "unified", не трогаются (наша навигация/форма).
  Страницы без Kubio-следов не изменяются. Идемпотентен.
"""
import re
import sys
import os
import glob

GUARD_SUBS = [
    "offscreen", "accordion", "dropdown", "mobile", "sticky", "lazy", "animate",
    "modal", "popup", "current", "active", "focus", "hover", "selected",
    "open", "show", "hide", "scroll", "cf-", "ru-x", "kubio-menu", "style-js",
    "entry-content", "site-nav", "header", "hero", "cta", "nav-", "btn", "foot",
    "contact", "sdek", "metal-seo", "review", "rvx", "lightbox", "slider",
    "swiper", "carousel", "toggle", "tab", "tooltip", "in-view", "reveal",
    "loaded", "ready", "iframe", "video",
]

PSEUDO_COMPLEX = re.compile(r":(not|has|is|where|matches)[ (]", re.I)
ATTR_CLS = re.compile(r"\[class", re.I)

KEEP_PREFIX = ("@keyframes", "@font-face", "font-face", ":root", "@charset",
               "@import", "@layer", "@container", "@page")


def parse(css):
    tokens = []
    i, n = 0, len(css)
    buf = []
    while i < n:
        ch = css[i]
        if ch in '"\'':
            j = i + 1
            while j < n:
                if css[j] == "\\":
                    j += 2
                    continue
                if css[j] == ch:
                    break
                j += 1
            buf.append(css[i:j + 1])
            i = j + 1
            continue
        if ch == "{":
            pre = "".join(buf).strip()
            buf = []
            depth, j = 1, i + 1
            while j < n and depth:
                cj = css[j]
                if cj in '"\'':
                    k = j + 1
                    while k < n:
                        if css[k] == "\\":
                            k += 2
                            continue
                        if css[k] == cj:
                            break
                        k += 1
                    j = k + 1
                    continue
                if cj == "{":
                    depth += 1
                elif cj == "}":
                    depth -= 1
                j += 1
            if depth:
                tokens.append(("other", css[i - 1:]))
                return tokens
            body = css[i + 1:j - 1]
            if pre.startswith(KEEP_PREFIX):
                tokens.append(("other", pre + "{" + body + "}"))
            elif pre.startswith(("@media", "@supports")):
                tokens.append(("media", pre, parse(body)))
            else:
                sels = [s.strip() for s in pre.split(",") if s.strip()]
                if sels:
                    tokens.append(("group", sels, body))
            i = j
            continue
        buf.append(ch)
        i += 1
    tail = "".join(buf)
    if tail.strip():
        tokens.append(("other", tail))
    return tokens


def render(tokens):
    out = []
    for t in tokens:
        if t[0] == "group":
            out.append(",".join(t[1]) + "{" + t[2] + "}")
        elif t[0] == "media":
            out.append(t[1] + "{" + render(t[2]) + "}")
        else:
            out.append(t[1])
    return "".join(out)


def sel_dead(sel, cls):
    if PSEUDO_COMPLEX.search(sel):
        return False
    if ATTR_CLS.search(sel):
        return False
    for cl in re.findall(r"\.([A-Za-z0-9_-]+)", sel):
        if cl in cls:
            continue
        if any(g in cl for g in GUARD_SUBS):
            continue
        if any(cl in k for k in cls):
            continue
        return True
    return False


def purge_tokens(tokens, cls, stats):
    kept = []
    for t in tokens:
        if t[0] == "group":
            live = [s for s in t[1] if not sel_dead(s, cls)]
            dead = [s for s in t[1] if sel_dead(s, cls)]
            if dead:
                stats[0] += len(dead)
                stats[1] += sum(len(s) + 1 for s in dead)
            if live:
                kept.append(("group", live, t[2]))
        elif t[0] == "media":
            sub = purge_tokens(t[2], cls, stats)
            if sub:
                kept.append((t[0], t[1], sub))
        else:
            kept.append(t)
    return kept


def html_class_set(html):
    cls = set()
    for m in re.finditer(r"class=([\'\"])([^\'\"]*)\1", html):
        cls.update(m.group(2).split())
    return cls


def page_purge(html):
    if ("style-jsE" not in html) and ("kubio-block-library-inline" not in html):
        return html, False
    cls = html_class_set(html)
    stats = [0, 0]
    out, pos = [], 0
    for m in re.finditer(r"<style\b([^>]*)>(.*?)</style>", html, flags=re.S):
        attrs, body = m.group(1), m.group(2)
        if "unified" in attrs:
            continue
        new_body = render(purge_tokens(parse(body), cls, stats))
        if new_body != body:
            out.append(html[pos:m.start(2)])
            out.append(new_body)
            pos = m.end(2)
    out.append(html[pos:])
    return "".join(out), (stats[0] > 0)


def main():
    target = sys.argv[1] if len(sys.argv) > 1 else "site"
    count = 0
    for path in glob.glob(os.path.join(target, "**", "*.html"), recursive=True):
        try:
            with open(path, encoding="utf-8", errors="replace") as f:
                h = f.read()
        except Exception:
            continue
        nh, ch = page_purge(h)
        if ch:
            with open(path, "w", encoding="utf-8") as f:
                f.write(nh)
            count += 1
    print("[wp_detox_v3] changed: %d" % count)


if __name__ == "__main__":
    main()
