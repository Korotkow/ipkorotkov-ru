#!/usr/bin/env python3
"""Drop the outdated 'сроки от 1 дня' promise site-wide.

Replaces the legacy nav/link text, meta descriptions and card copy with
neutral wording that does not promise turnaround. Idempotent.

Usage: python3 scripts/ru_x_link_fix_v1.py <target-dir>
"""
import sys
from pathlib import Path

REPLACEMENTS = [
    ('Токарные работы на заказ — сроки от 1 дня', 'Токарные работы на заказ'),
    ('Сроки от 1 дня, доставка по Москве и МО.',
     'Стоимость и сроки согласуем после оценки чертежа, доставка по Москве и МО.'),
    ('Партии до 500 штук, сроки от 1 дня, доставка по Москве и МО.',
     'Партии до 500 штук, стоимость и сроки согласуем после оценки чертежа, доставка по Москве и МО.'),
    ('сроки от 1 дня, доставка по Москве и МО.',
     'стоимость и сроки согласуем после оценки чертежа, доставка по Москве и МО.'),
]

def main():
    if len(sys.argv) != 2:
        print('usage: ru_x_link_fix_v1.py <target-dir>')
        return 0
    root = Path(sys.argv[1])
    if not root.exists():
        print('target missing: %s' % root)
        return 0
    updated = 0
    for path in root.rglob('*.html'):
        try:
            text = path.read_text(encoding='utf-8')
        except Exception:
            continue
        new_text = text
        for old, new in REPLACEMENTS:
            new_text = new_text.replace(old, new)
        if new_text != text:
            path.write_text(new_text, encoding='utf-8')
            updated += 1
    print('ru_x_link_fix_v1: updated %d files' % updated)
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
