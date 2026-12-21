#!/usr/bin/env python3
"""Remove the orphan `window.lodash = _.noConflict();` inline snippet.

Many pages carry the lodash script tail while lodash itself is never
loaded, so browsers throw `Uncaught ReferenceError: _ is not defined`.
Idempotent.

Usage: python3 scripts/lodash_fix_v1.py <target-dir>
"""
import re
import sys
from pathlib import Path

SNIPPET = re.compile(
    r'<script id="lodash-js-after">\s*window\.lodash = _\.noConflict\(\);\s*'
    r'//# sourceURL=lodash-js-after\s*</script>\s*')

def main():
    if len(sys.argv) != 2:
        print('usage: lodash_fix_v1.py <target-dir>')
        return 0
    root = Path(sys.argv[1])
    if not root.exists():
        print('target missing: %s' % root)
        return 0
    fixed = 0
    files = 0
    for path in root.rglob('*.html'):
        try:
            text = path.read_text(encoding='utf-8')
        except Exception:
            continue
        new_text, n = SNIPPET.subn('', text)
        if n:
            path.write_text(new_text, encoding='utf-8')
            fixed += n
            files += 1
    print('lodash_fix_v1: removed %d snippets in %d files' % (fixed, files))
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
