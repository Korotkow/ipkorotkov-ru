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
  10. Карточки "Примеры работ": добавляет ряд из 3 карточек (втулки/вкладыши) для
     городов со спросом — Королёв, Зеленоград, Клин (запросы вида "токарные работы
     в <город>" ведут на главную, усиливаем её городскими кейсами).
  11. Города со спросом: перечисляет их перед таблицей ПВЗ СДЭК на главной,
     выделяет жирным их строки в таблице, удаляет строки городов без спроса
     (таблица остаётся справочником городов с реальным спросом), добавляет
     телефон горячей линии СДЭК (запросы "телефон сдэк" ведут на наш сайт).
     На /dostavka_i_regiony/ — блок с телефоном СДЭК + наш телефон + трим
     карточек ПВЗ городов без спроса.
  12. Дизайн блока перелинковки: без навязанного font-family (наследует Mulish),
     сетка ссылок вместо рваного ряда, светлый фон, маркеры; апгрейд старых блоков.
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
    '.ru-x { max-width:1080px;margin:26px auto;padding:20px 26px;background:#f8fafc;'
    'border:1px solid #e3e7ec;border-radius:12px; }'
    '.ru-x h2 { font-size:17px;font-weight:600;color:#1c2330;margin:0 0 12px; }'
    '.ru-x ul { list-style:none;padding:0;margin:0;'
    'display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:5px 28px; }'
    '.ru-x li { font-size:14.5px;line-height:1.55; }'
    '.ru-x li:before { content:"\\2014\\00a0";color:#b06f10; }'
    '.ru-x a { color:#1f4e79;text-decoration:none; }'
    '.ru-x a:hover { text-decoration:underline; }'
    '.ru-x-note { font-size:13.5px;color:#6a7380;margin:10px 0 0; }'
    '</style>'
)

def links_block(exclude, extra_note=None):
    items = []
    for slug, title in ST.items():
        if slug == exclude:
            continue
        items.append(f'<li><a href="{BASE}/{slug}/">{html.escape(title)}</a></li>')
    uslugi = f'<li><a href="{BASE}/uslugi/"><strong>Все услуги</strong></a></li>'
    note = f'<p class="ru-x-note">{extra_note}</p>' if extra_note else ""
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
    text, nc = re.subn(r'(<link[^>]*rel="canonical"[^>]*href=")(?:\.\./)*(?:[^"]*)(index\.html)(")', canon_repl, text)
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


# ---------- 10) Карточки "Примеры работ": города со спросом ----------
# Копируем ряд из 3 колонок (style-local-133) с заменой подписей, фото, alt и размеров.
# Все фото существуют в wp-content/uploads/2026/10/ на зеркале.
EXAMPLES_MARKER = '<!-- examples-cards-extra -->'

NEW_CARDS = [
    # (старый текст подписи, новый текст, старое имя файла, новое имя файла, alt)
    ("Выполнили партию деталей из дюрали для предприятия в Химках",
     "Изготовление втулок для предприятия в Королёве",
     "i-1.webp", "i-3.webp",
     "Изготовление втулок на заказ Королёв"),
    ("Для Подольска из стали",
     "Вкладыши для заказчика из Зеленограда",
     "AdobeStock_2186259951-2.jpeg", "para_val_vtulka_1-150x150.jpeg",
     "Изготовление вкладышей на заказ Зеленоград"),
    ("Токарная обработка по чертежам заказчика из Мытищ, нержавейка",
     "Втулки и вкладыши для предприятия в Клину",
     "NY7gmyfvQoMC-1920-c68fc2c0.webp", "izgotovlenie-vtulok-na-zakaz-e1650221854202.jpg",
     "Втулки и вкладыши на заказ Клин"),
]
IMG_SIZES = {
    "i-3.webp": (1280, 720),
    "para_val_vtulka_1-150x150.jpeg": (150, 150),
    "izgotovlenie-vtulok-na-zakaz-e1650221854202.jpg": (1024, 591),
}

def insert_examples_cards(text, stats):
    if EXAMPLES_MARKER in text:
        return text
    if "Примеры работ для заказчиков" not in text:
        return text
    anchor = NEW_CARDS[0][0]
    a = text.find(anchor)
    if a == -1:
        return text
    r = text.rfind('data-kubio="kubio/row"', 0, a)
    if r == -1:
        return text
    start = text.rfind("<div", 0, r)
    depth, end = 0, -1
    for m in re.finditer(r"<div\b|</div", text[start:]):
        if m.group(0) == "</div":
            depth -= 1
            if depth == 0:
                end = start + m.end()
                break
        else:
            depth += 1
    if end == -1:
        return text
    row = text[start:end]
    if any(old not in row for old, _, _, _, _ in NEW_CARDS):
        return text
    new_row = row
    new_row = re.sub(r'\ssrcset="[^"]*"', "", new_row)
    new_row = re.sub(r'\ssizes="[^"]*"', "", new_row)
    for old_text, new_text, old_img, new_img, alt in NEW_CARDS:
        new_row = new_row.replace(old_text, new_text)
        url = f"wp-content/uploads/2026/10/{new_img}"
        w, h = IMG_SIZES[new_img]
        def img_repl(m, old_img=old_img, new_img=new_img, alt=alt, url=url, w=w, h=h):
            tag = m.group(0)
            if old_img not in tag:
                return tag
            tag = re.sub(r'(src=")[^"]*(")', lambda mm: mm.group(1) + url + mm.group(2), tag, count=1)
            tag = tag.replace('alt=""', f'alt="{alt}"', 1)
            tag = re.sub(r'width="\d+"', f'width="{w}"', tag, count=1)
            tag = re.sub(r'height="\d+"', f'height="{h}"', tag, count=1)
            return tag
        new_row = re.sub(r'<img [^>]*>', img_repl, new_row)
    stats["examples-cards-extra"] = 3
    return text[:end] + EXAMPLES_MARKER + new_row + text[end:]


# ---------- 11) Города со спросом: таблица ПВЗ СДЭК на главной ----------
DEMAND_CITIES = [
    "Москва", "Балашиха", "Одинцово", "Люберцы", "Электросталь", "Троицк, Московская область",
    "Раменское", "Чехов", "Можайск", "Сергиев Посад", "Истра", "Егорьевск",
    "Домодедово", "Кашира", "Долгопрудный", "Видное", "Наро-Фоминск",
    "Орехово-Зуево", "Дзержинский", "Звенигород", "Апрелевка", "Воскресенск",
    "Лобня", "Нахабино", "Жуковский", "Ногинск", "Дмитров", "Дубна",
    "Солнечногорск", "Щелково", "Щербинка", "Электроугли", "Коломна",
    "Химки", "Мытищи", "Красногорск", "Подольск", "Королев", "Клин", "Зеленоград",
]
DEMAND_NOTE_V1 = ('<!-- demand-cities-note -->\n'
               '  <p>Города со стабильным спросом на токарные работы — Балашиха, Одинцово,\n'
               '  Люберцы, Электросталь, Троицк, Раменское, Чехов, Домодедово, Видное,\n'
               '  Сергиев Посад, Истра, Егорьевск и другие — отмечены в таблице жирным.\n'
               '  Изготовим деталь по чертежу и привезём в ближайший пункт выдачи.</p>\n\n')

DEMAND_NOTE = ('<!-- demand-cities-note -->\n'
               '  <p>Города со стабильным спросом на токарные работы — Балашиха, Одинцово,\n'
               '  Люберцы, Электросталь, Троицк, Раменское, Чехов, Домодедово, Видное,\n'
               '  Сергиев Посад, Истра, Егорьевск и другие — отмечены в таблице жирным.\n'
               '  Телефон горячей линии СДЭК: <a href="tel:88002500405">8 800 250-04-05</a>\n'
               '  (бесплатно по России), контакт-центр: +7 (495) 009-04-05.\n'
               '  Изготовим деталь по чертежу и привезём в ближайший пункт выдачи:\n'
               '  <a href="tel:+79051521638">+7-905-152-16-38</a> (ИП Коротков С.В.).</p>\n\n')

def insert_demand_note(text, stats):
    if "demand-cities-note" in text:
        # апгрейд ноты v1 (без телефона СДЭК) -> v2 на живом сайте
        if DEMAND_NOTE_V1 in text:
            stats["demand-cities-note-upgrade"] = 1
            return text.replace(DEMAND_NOTE_V1, DEMAND_NOTE, 1)
        return text
    i = text.find('<div class="metal-table-wrap">')
    if i == -1:
        return text
    stats["demand-cities-note"] = 1
    return text[:i] + DEMAND_NOTE + text[i:]

def trim_demand_table(text, stats):
    """Удалить из таблицы ПВЗ строки городов без спроса (спрос по Вордстату, 30 дней)."""
    if "demand-table-trimmed" in text:
        return text
    s = text.find('<div class="metal-table-wrap">')
    if s == -1:
        return text
    e = text.find('</table>', s)
    if e == -1:
        return text
    seg = text[s:e]
    keep = {c.split(",")[0].strip().lower() for c in DEMAND_CITIES}
    # населённые пункты, привязанные к городам со спросом (районы Москвы,
    # поглощённые/прилегающие города) — не удаляем, спрос покрывает основной город
    DEMAND_AREA_ALIAS = {
        "железнодорожный": "балашиха",
        "климовск": "подольск",
        "павшинская пойма": "красногорск",
        "томилино": "люберцы",
        "малаховка": "люберцы",
        "обухово": "ногинск",
        "тарасково": "наро-фоминск",
        "ново-переделкино": "москва",
        "северный (москва)": "москва",
        "солнцево": "москва",
        "румянцево": "москва",
        "некрасовка": "москва",
        "московский": "москва",
        "сходня": "химки",
        "химки новые": "химки",
    }
    removed = 0
    for row in re.findall(r'<tr>.*?</tr>', seg, re.S):
        m = re.search(r'<td>(.*?)</td>', row)
        if m is None:
            continue  # строка заголовка th
        cell = re.sub(r'<[^>]+>', "", m.group(1))
        city = cell.split(",")[0].strip().lower()
        if city not in keep and city not in DEMAND_AREA_ALIAS:
            seg = seg.replace(row, "", 1)
            removed += 1
    if removed:
        stats["demand-table-trimmed"] = removed
        seg = seg.replace('<div class="metal-table-wrap">',
                          '<div class="metal-table-wrap"><!-- demand-table-trimmed -->', 1)
        return text[:s] + seg + text[e:]
    return text

def trim_office_cards(text, stats):
    """Удалить из каталога ПВЗ на /dostavka_i_regiony/ карточки городов без спроса."""
    if "office-cards-trimmed" in text:
        return text
    keep = {c.split(",")[0].strip().lower() for c in DEMAND_CITIES}
    # сателлиты городов со спросом — не удаляем (спрос покрывает основной город)
    DEMAND_AREA_ALIAS = {
        "железнодорожный": "балашиха",
        "климовск": "подольск",
        "павшинская пойма": "красногорск",
        "томилино": "люберцы",
        "малаховка": "люберцы",
        "обухово": "ногинск",
        "тарасково": "наро-фоминск",
        "ново-переделкино": "москва",
        "северный (москва)": "москва",
        "солнцево": "москва",
        "румянцево": "москва",
        "некрасовка": "москва",
        "московский": "москва",
        "сходня": "химки",
        "химки новые": "химки",
    }
    keep.update(DEMAND_AREA_ALIAS)
    removed, cuts = 0, []
    for m in re.finditer(r'<div class="office-card">', text):
        city_m = re.search(r'<div class="office-city">([^<]+)<', text[m.start():m.start()+220])
        if city_m is None:
            continue
        city = city_m.group(1).strip().lower()
        # "Красногорск, Павшинская пойма" — точка ПВЗ в городе со спросом
        if city in keep or city.split(",")[0].strip() in keep:
            continue
        # конец карточки: сбалансированный </div>
        depth, end = 0, -1
        for d in re.finditer(r'<div\b|</div\s*>', text[m.start():]):
            if d.group(0).startswith('<div'):
                depth += 1
            else:
                depth -= 1
                if depth == 0:
                    end = m.start() + d.end()
                    break
        if end == -1:
            continue
        start = m.start()
        # захватить предшествующий комментарий <!-- Название -->
        p = text.rfind('<!--', 0, start)
        if p != -1:
            q = text.find('-->', p)
            if q != -1 and q < start and text[q+3:start].strip() == '':
                start = p
        cuts.append((start, end))
        removed += 1
    if not removed:
        return text
    for s, e in reversed(cuts):
        text = text[:s] + text[e:]
    # маркер перед первой оставшейся карточкой
    text = text.replace('<div class="office-card">', '<!-- office-cards-trimmed --><div class="office-card">', 1)
    stats["office-cards-trimmed"] = removed
    return text

def insert_cdek_phone(text, stats):
    """На странице доставки: телефон СДЭК (ловим запросы "телефон сдэк") + наш телефон."""
    if "cdek-phone-note" in text:
        return text
    i = text.find("</h1>")
    if i == -1:
        return text
    j = i + len("</h1>")
    block = ('\n<!-- cdek-phone-note -->\n'
             '<p><strong>Телефон горячей линии СДЭК: <a href="tel:88002500405">8 800 250-04-05</a></strong> —'
             ' бесплатно по России, контакт-центр: +7 (495) 009-04-05. Пункты выдачи СДЭК,'
             ' куда мы отвозим заказы, перечислены в таблице ниже. Заказать токарные работы'
             ' с доставкой: <a href="tel:+79051521638">+7-905-152-16-38</a> (ИП Коротков С.В.).</p>\n')
    stats["cdek-phone-note"] = 1
    return text[:j] + block + text[j:]

def highlight_demand_cities(text, stats):
    n_total = 0
    for city in DEMAND_CITIES:
        new = f"<td><strong>{city}</strong></td>"
        if new in text:
            continue
        old = f"<td>{city}</td>"
        n = text.count(old)
        if n:
            text = text.replace(old, new)
            n_total += n
    if n_total:
        stats["demand-cities-strong"] = stats.get("demand-cities-strong", 0) + n_total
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

        # 1b2) дизайн блока перелинковки: апгрейд старой версии (шрифт сайта,
        # сетка ссылок, светлый фон) — Костя 06.12: старый вид на ПК не годится
        if MARKER in text and ".ru-x { max-width:1080px;margin:26px auto;padding:22px;" in text:
            i = text.find("<style>.ru-x {")
            j = text.find("</style>", i)
            if i != -1 and j != -1:
                text = text[:i] + STYLE + text[j + len("</style>") :]
                text = text.replace('<p style="font-size:13.5px;color:#6a7380;margin:8px 0 0;">',
                                    '<p class="ru-x-note">')
                stats["links-block-redesign"] = 1

        # 1c) рубрика: переименовать "Без рубрики" -> "Статьи"
        text = rename_category(text, stats)

        # 1d) мета поста: дата -> рубрика "Статьи", время -> канонический адрес поста
        slug_dir = rel.split("/")[0]
        if rel.endswith("index.html") and slug_dir in ST:
            text = fix_meta_date_link(text, slug_dir, stats)

        # 1e) noindex для архивов дат и wget-дублей ?p=/?page_id/?kubio-preview
        if is_duplicate_page(rel):
            text = add_noindex(text, stats)

        # 1f) страница доставки: телефон СДЭК + наш телефон + трим карточек ПВЗ
        if rel == "dostavka_i_regiony/index.html":
            text = insert_cdek_phone(text, stats)
            text = trim_office_cards(text, stats)

        # 2) страница Услуги не патчим (она наша), только главная и статьи
        name = os.path.basename(path)
        if name == "index.html":
            is_home = (os.path.dirname(path) == site_dir.rstrip("/"))
            if is_home:
                # 10) карточки "Примеры работ" для городов со спросом (втулки/вкладыши)
                text = insert_examples_cards(text, stats)
                # 11) города со спросом в блоке ПВЗ СДЭК + телефон СДЭК + трим таблицы
                text = insert_demand_note(text, stats)
                text = highlight_demand_cities(text, stats)
                text = trim_demand_table(text, stats)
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
