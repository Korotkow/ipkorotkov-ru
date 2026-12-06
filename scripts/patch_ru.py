#!/usr/bin/env python3
"""
Патч зеркала ipkorotkov.ru (репо ipkorotkov-ru, workflow mirror.yml).
Запускается в GitHub Actions ПОСЛЕ шага скачивания сайта: python3 scripts/patch_ru.py site/
Делает:
  1. Чинит битые внутренние ссылки, которые wget портит при конвертации
     (index.html%3Fp=N.html и slug.html -> рабочие адреса).
  2. Вставляет на главную блок "Полезные статьи" (перед копирайтом в футере).
  3. Вставляет в статьи блок "Смотрите также" (после последнего параграфа контента).
  4. Добавляет страницу Услуги (site/uslugi/index.html) и строку в sitemap.xml.
  5. Создаёт страницу благодарности site/thanks.html (цель формы FormSubmit:
     форма ведёт на https://ipkorotkov.ru/thanks.html, страница обязательна,
     иначе после отправки заявки клиент попадает на 404).
  6. Переводит английские строки интерфейса на русский (Previous/Next, CATEGORIES,
     Tags, Search, No responses yet, email в форме комментариев, имя автора admin).
  7. Рубрика: отображаемое имя "Без рубрики" -> "Статьи" (WP недоступен напрямую).
  8. Дата публикации в мете поста: wget свёл ссылку на архив даты в самоссылку
     index.html (создаёт дубль URL /slug/index.html) — меняем её на страницу
     рубрики "Статьи" (/category/uncategorized/), а ссылку времени — на канонический
     адрес самого поста.
  9. noindex для страниц-дублей: архивы дат /2026/MM/DD/ и wget-снимки ?p=ID,
     ?page_id=NN, ?kubio-preview=...
Идемпотентен: повторный запуск не дублирует блоки.
"""
import sys, os, re, glob, html

BASE = "https://ipkorotkov.ru"

# Маппинг WP ?p=ID -> постоянный адрес (собран по текстам ссылок в статьях)
P_MAP = {
    "1":   BASE + "/",
    "119": BASE + "/dostavka_i_regiony/",
    "188": BASE + "/kontakty/",
    "408": BASE + "/tokarno-frezernye-raboty/",
    "409": BASE + "/izgotovlenie-detali-po-chertezham/",
    "410": BASE + "/tokarnye-raboty-na-zakaz/",
}

# Slug-страницы, которые wget портит до "slug.html" -> надо "slug/"
SLUG_FIX = [
    "материалы-для-токарных-работ",
    "сроки-и-точность-токарной-обработки",
    "tokarnye-raboty-na-zakaz",
    "izgotovlenie-detali-po-chertezham",
    "tokarno-frezernye-raboty",
    "kak-podgotovit-chertezh-dlya-tokarya",
    "dostavka_i_regiony",
    "kontakty",
]

ST = {
    "tokarnye-raboty-na-zakaz": "Токарные работы на заказ — сроки от 1 дня",
    "izgotovlenie-detali-po-chertezham": "Изготовление деталей по чертежам",
    "tokarno-frezernye-raboty": "Токарно-фрезерные работы",
    "kak-podgotovit-chertezh-dlya-tokarya": "Как подготовить чертёж для токаря",
    "материалы-для-токарных-работ": "Материалы для токарных работ",
    "сроки-и-точность-токарной-обработки": "Сроки и точность токарной обработки",
    "dostavka_i_regiony": "Доставка и регионы",
}
MARKER = '<!-- links-block -->'

STYLE = (
    '<style>'
    '.ru-x { max-width:1080px;margin:26px auto;padding:22px;background:#fff;border:1px solid #e3e7ec;'
    'border-radius:12px;font-family:-apple-system,Segoe UI,Roboto,Arial,sans-serif; }'
    '.ru-x h2 { font-size:19px;color:#1c2330;margin-bottom:10px; }'
    '.ru-x ul { list-style:none;padding:0;margin:0;display:flex;flex-wrap:wrap;gap:8px 26px; }'
    '.ru-x li { font-size:14.5px; }'
    '.ru-x a { color:#1f4e79;text-decoration:none;font-weight:500; }'
    '.ru-x a:hover { text-decoration:underline; }'
    '</style>'
)

def links_block(exclude, extra_note=None):
    items = []
    for slug, title in ST.items():
        if slug == exclude:
            continue
        items.append(f'<li><a href="{BASE}/{slug}/">{html.escape(title)}</a></li>')
    uslugi = f'<li><a href="{BASE}/uslugi/"><strong>Все услуги</strong></a></li>'
    note = f'<p style="font-size:13.5px;color:#6a7380;margin:8px 0 0;">{extra_note}</p>' if extra_note else ""
    return (MARKER + STYLE + '<div class="ru-x"><h2>Полезные материалы и услуги</h2>'
            '<ul>' + uslugi + "".join(items) + '</ul>' + note + '</div>')

def fix_broken_links(text):
    stats = {}
    def repl(m):
        pid = m.group(1)
        url = P_MAP.get(pid)
        if url is None:
            return m.group(0)  # неизвестный ID не трогаем
        stats[f"p={pid}"] = stats.get(f"p={pid}", 0) + 1
        return url
    # съедаем wget-префикс ../ и ../../, чтобы не получить "../https://..."
    text = re.sub(r'(?:(?:\.\./)+)?index\.html%3Fp=(\d+)\.html', repl, text)

    for slug in SLUG_FIX:
        pat = re.compile(r'(?:\.\./)+' + re.escape(slug) + r'\.html')
        n = len(pat.findall(text))
        if n:
            text = pat.sub(BASE + "/" + slug + "/", text)
            stats[slug] = stats.get(slug, 0) + n

    # canonical: wget свёл "https://ipkorotkov.ru/" к относительному index.html — вернуть абсолютный
    def canon_repl(m):
        return m.group(1) + BASE + "/" + m.group(3)
    text, nc = re.subn(r'(<link[^>]*rel="canonical"[^>]*href=")(?:\.\./)*(?:[^"/]*)(index\.html)(")', canon_repl, text)
    if nc:
        stats["canonical"] = stats.get("canonical", 0) + nc
    return text, stats

def insert_before_marker(text, needle, block):
    """Вставить block перед первым вхождением needle (если его ещё нет)."""
    if MARKER in text:
        return text, False
    i = text.find(needle)
    if i == -1:
        return text, False
    return text[:i] + block + text[i:], True

def insert_after_last_p(text, block):
    """Вставить block после последнего </p> в документе."""
    if MARKER in text:
        return text, False
    i = text.rfind("</p>")
    if i == -1:
        return text, False
    j = i + len("</p>")
    return text[:j] + block + text[j:], True


# ---------- 6) Перевод английских строк интерфейса (непереведённые строки темы/формы) ----------

UI_TEXT_REPLACEMENTS = [
    (">Previous</span>", ">Предыдущая</span>"),
    (">Next</span>", ">Следующая</span>"),
    (">CATEGORIES:</p>", ">Рубрики:</p>"),
    (">Tags:</p>", ">Метки:</p>"),
    ("No responses yet", "Пока нет комментариев"),
    ('placeholder="Search..."', 'placeholder="Поиск..."'),
    (">Search</span>", ">Поиск</span>"),
    ("Ваш адрес email не будет опубликован.", "Ваш адрес электронной почты не будет опубликован."),
    (">Email <span", ">Электронная почта <span"),
    ("Сохранить моё имя, email и адрес сайта в этом браузере", "Сохранить моё имя, электронную почту и адрес сайта в этом браузере"),
    ("Уведомить меня о новых комментариях по email.", "Уведомить меня о новых комментариях по электронной почте."),
    ("Лента записей автора admin", "Лента записей автора ИП Коротков С.В."),
    ("admin, Автор в ИП Коротков С.В.", "Автор — ИП Коротков С.В."),
    ('\\"name\\":\\"admin\\"', '\\"name\\":\\"ИП Коротков С.В.\\"'),
    ('"name":"admin"', '"name":"ИП Коротков С.В."'),
    ('\\"caption\\":\\"admin\\"', '\\"caption\\":\\"ИП Коротков С.В.\\"'),
    ('"caption":"admin"', '"caption":"ИП Коротков С.В."'),
]

# имя автора "admin" в мета-строке статей (href -> /author/admin/) и на странице автора
AUTHOR_RE = re.compile(r'(<a href="(?:\.\./)*author/admin/index\.html"\s*>\s{0,120})admin(\s*</a>)')

def translate_ui(text, stats):
    for old, new in UI_TEXT_REPLACEMENTS:
        n = text.count(old)
        if n:
            text = text.replace(old, new)
            key = "translate:" + old[:30]
            stats[key] = stats.get(key, 0) + n
    text, n = AUTHOR_RE.subn(r"\g<1>ИП Коротков С.В.\g<2>", text)
    if n:
        stats["translate:author-admin"] = stats.get("translate:author-admin", 0) + n
    return text


# ---------- 7) Рубрика: "Без рубрики" -> "Статьи" ----------
# WP-REST закрыт, посты в WP висят в uncategorized — переименовываем только отображение.
# Ссылка остаётся на /category/uncategorized/ (страница зеркала существует и работает).
CATEGORY_RENAMES = [("Без рубрики", "Статьи")]

def rename_category(text, stats):
    for old, new in CATEGORY_RENAMES:
        n = text.count(old)
        if n:
            text = text.replace(old, new)
            stats[f"category:{old}->{new}"] = stats.get(f"category:{old}->{new}", 0) + n
    return text


# ---------- 8) Дата в мете поста ----------
# В мете: <span class="metadata-item"><a href=...>дата</a></span> (архив даты / wget-самоссылка
# index.html) и ещё один <span> со временем (ссылка на сам пост). Цели:
#   - дата -> страница рубрики "Статьи" (/category/uncategorized/) — внутренняя перелинковка;
#   - время -> канонический адрес самого поста (BASE/slug/), без дублирующего /slug/index.html.
META_DATE_RE = re.compile(r'(<span class="metadata-item">[\s\S]{0,200}?<a href=")(?:\.\./)*(?:2026/\d+/\d+/)?index\.html(")')
META_TIME_RE = re.compile(r'(<span class="metadata-item">[\s\S]{0,200}?<a href=")index\.html(")')

def fix_meta_date_link(text, slug, stats):
    text, n = META_DATE_RE.subn(rf'\g<1>{BASE}/category/uncategorized/\g<2>', text, count=1)
    if n:
        stats[f"meta-date->{slug}"] = stats.get(f"meta-date->{slug}", 0) + n
    text, n2 = META_TIME_RE.subn(rf'\g<1>{BASE}/{slug}/\g<2>', text, count=1)
    if n2:
        stats[f"meta-time->{slug}"] = stats.get(f"meta-time->{slug}", 0) + n2
    return text


# ---------- 9) noindex для страниц-дублей ----------
# Архивы дат (/2026/MM/DD/) и wget-снимки постов/главной под ?p=ID, ?page_id=NN, ?kubio-preview=... —
# тот же контент под другими адресами, в sitemap не входят. Не даем им попадать в индекс.
NOINDEX_MARK = '<meta name="robots" content="noindex, follow">'

def is_duplicate_page(rel):
    return (rel.startswith("2026/")
            or "?p=" in rel or "%3Fp=" in rel
            or "?page_id=" in rel or "?kubio-preview=" in rel)

def add_noindex(text, stats):
    if 'name="robots"' in text:
        return text
    new_text, n = re.subn(r'<head[^>]*>', lambda m: m.group(0) + "\n" + NOINDEX_MARK, text, count=1)
    if n:
        stats["noindex"] = stats.get("noindex", 0) + 1
        text = new_text
    return text


def main(site_dir):
    report = []
    for path in sorted(glob.glob(os.path.join(site_dir, "**", "*.html"), recursive=True)):
        # нашу страницу Услуг не патчим — она генерируется целиком ниже
        rel = os.path.relpath(path, site_dir).replace(os.sep, "/")
        if rel == "uslugi/index.html" or rel == "thanks.html":
            continue
        with open(path, encoding="utf-8") as f:
            text = f.read()
        orig = text

        # 1) починка битых ссылок (везде)
        text, stats = fix_broken_links(text)
        if stats:
            report.append(f"{path}: fixed {stats}")

        # 1b) перевод английских строк интерфейса (везде)
        text = translate_ui(text, stats)

        # 1c) рубрика: переименовать "Без рубрики" -> "Статьи"
        text = rename_category(text, stats)

        # 1d) мета поста: дата -> рубрика "Статьи", время -> канонический адрес поста
        slug_dir = rel.split("/")[0]
        if rel.endswith("index.html") and slug_dir in ST:
            text = fix_meta_date_link(text, slug_dir, stats)

        # 1e) noindex для архивов дат и wget-дублей ?p=/?page_id/?kubio-preview
        if is_duplicate_page(rel):
            text = add_noindex(text, stats)

        # 2) страница Услуги не патчим (она наша), только главная и статьи
        name = os.path.basename(path)
        if name == "index.html":
            is_home = (os.path.dirname(path) == site_dir.rstrip("/"))
            if is_home:
                block = links_block(None,
                    extra_note='Нужна деталь? Звоните <a href="tel:+79051521638" style="color:#b06f10;font-weight:600;">+7-905-152-16-38</a> или пишите в сообщения группы «Металлообработка в России».')
                text, inserted = insert_before_marker(text, "© 2026 Металлообработка", block)
                if inserted:
                    report.append(f"{path}: inserted links block (before copyright)")
            else:
                # это внутренняя страница/статья/доставка/контакты — вставка после последнего </p>
                slug = None
                for s in ST:
                    if f"/{s}/" in path or s in path:
                        slug = s
                        break
                block = links_block(slug,
                    extra_note='Обсудить заказ: <a href="tel:+79051521638" style="color:#b06f10;font-weight:600;">+7-905-152-16-38</a> (Telegram), <a href="https://ok.ru/group/70000062062598" style="color:#b06f10;font-weight:600;">сообщения группы в ОК</a> или <a href="https://ipkorotkov.ru/kontakty/" style="color:#b06f10;font-weight:600;">форма на сайте</a>.')
                text, inserted = insert_after_last_p(text, block)
                if inserted:
                    report.append(f"{path}: inserted related-links block")

        if text != orig:
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)

    # 3) страница Услуги
    src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "uslugi_page.html")
    if os.path.exists(src):
        uslugi_dir = os.path.join(site_dir, "uslugi")
        os.makedirs(uslugi_dir, exist_ok=True)
        with open(src, encoding="utf-8") as f:
            page = f.read()
        target = os.path.join(uslugi_dir, "index.html")
        if not (os.path.exists(target) and MARKER not in page):
            with open(target, "w", encoding="utf-8") as f:
                f.write(page)
            report.append(f"{target}: created services page")

    # 4) страница благодарности (цель _next у формы на главной)
    thanks_src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "thanks_page.html")
    thanks_target = os.path.join(site_dir, "thanks.html")
    if os.path.exists(thanks_src):
        with open(thanks_src, encoding="utf-8") as f:
            thanks = f.read()
        # всегда перезаписываем из шаблона — это генерируемый файл, никаких блоков в него не вносим
        with open(thanks_target, "w", encoding="utf-8") as f:
            f.write(thanks)
        report.append(f"{thanks_target}: created/updated thanks page (form _next target)")
    else:
        print(f"WARNING: {thanks_src} not found — thanks.html not created")

    # 5) sitemap: добавить /uslugi/ (посты slug-URL в него входит из WP, архивы дат и ?p= — не добавляем: дубли)
    sm_path = os.path.join(site_dir, "sitemap.xml")
    if os.path.exists(sm_path):
        with open(sm_path, encoding="utf-8") as f:
            sm = f.read()
        if "/uslugi/" not in sm:
            sm = sm.replace("</urlset>", '<url><loc>' + BASE + '/uslugi/</loc></url>\n</urlset>')
            with open(sm_path, "w", encoding="utf-8") as f:
                f.write(sm)
            report.append("sitemap.xml: added /uslugi/")

    print("\n".join(report) if report else "no changes")
    # проверка: битых ссылок не осталось
    left = 0
    for path in sorted(glob.glob(os.path.join(site_dir, "**", "*.html"), recursive=True)):
        with open(path, encoding="utf-8") as f:
            t = f.read()
        for slug in SLUG_FIX:
            if re.search(r'(?:\.\./)+' + re.escape(slug) + r'\.html"', t):
                print(f"WARNING leftover slug.html: {path} {slug}")
                left += 1
        if re.search(r'(?:\.\./)+index\.html%3Fp=(119|188|408|409|410)\.html', t):
            print(f"WARNING leftover p= link: {path}")
            left += 1
        if re.search(r'<a href="\.\./2026/\d+/\d+/index\.html"', t) and os.path.relpath(path, site_dir).replace(os.sep, "/").split("/")[0] in ST:
            print(f"WARNING leftover date link: {path}")
            left += 1
    print("leftover broken links:", left)
    return 0 if left == 0 else 1

if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "site"))
