#!/usr/bin/env python3
"""Загрузчик патча зеркала ipkorotkov.ru — собирает payload из частей.

Payload (gzip+base64) хранится в scripts/patch_payload.txt и, если он непустой,
используется напрямую (обратная совместимость). Иначе собирается из
scripts/parts/payload_part_NN.txt по возрастанию номера — это запасной канал
доставки длинного payload частями.

Запускается workflow mirror.yml ПОСЛЕ шага скачивания сайта:
    python3 scripts/patch_ru.py site/
"""
import base64, gzip, glob, os, re, sys

here = os.path.dirname(os.path.abspath(__file__))
main_path = os.path.join(here, "patch_payload.txt")

b64 = ""
if os.path.exists(main_path):
    with open(main_path, "r", encoding="ascii", errors="replace") as f:
        b64 = f.read().strip()

if not b64:
    parts = sorted(glob.glob(os.path.join(here, "parts", "payload_part_*.txt")))
    if not parts:
        print("ERROR: no payload parts found — patch aborted", file=sys.stderr)
        sys.exit(1)
    print("collecting payload from %d parts" % len(parts))
    chunks = []
    for p in parts:
        with open(p, "r", encoding="ascii", errors="replace") as f:
            chunk = f.read().strip()
        if not re.fullmatch(r"[A-Za-z0-9+/=]+", chunk):
            print("ERROR: invalid chunk %s — patch aborted" % p, file=sys.stderr)
            sys.exit(1)
        chunks.append(chunk)
    b64 = "".join(chunks)

try:
    code = gzip.decompress(base64.b64decode(b64))
except Exception as e:
    print("ERROR: cannot decode patch payload: %s" % e, file=sys.stderr)
    sys.exit(1)

g = {"__file__": os.path.abspath(__file__), "__name__": "__main__"}
exec(compile(code, "patch_ru_inline", "exec"), g)
