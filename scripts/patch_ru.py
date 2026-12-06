#!/usr/bin/env python3
"""
Патч зеркала ipkorotkov.ru — v11.

Исходный код патча сжат (gzip + base64) и хранится в scripts/patch_payload.txt —
так файл патча остаётся компактным, а исходник всегда можно восстановить
(gzip -d < payload после base64 -d). Распаковывается и выполняется здесь же.
Запускается workflow mirror.yml ПОСЛЕ шага скачивания сайта:
    python3 scripts/patch_ru.py site/
"""
import base64, gzip, os, sys

here = os.path.dirname(os.path.abspath(__file__))
payload_path = os.path.join(here, "patch_payload.txt")

if not os.path.exists(payload_path):
    print("ERROR: payload not found: %s — patch aborted" % payload_path, file=sys.stderr)
    sys.exit(1)

with open(payload_path, "r", encoding="ascii") as f:
    b64 = f.read().strip()

try:
    code = gzip.decompress(base64.b64decode(b64))
except Exception as e:
    print("ERROR: cannot decode patch payload: %s" % e, file=sys.stderr)
    sys.exit(1)

g = {"__file__": os.path.abspath(__file__), "__name__": "__main__"}
exec(compile(code, "patch_ru_inline", "exec"), g)
