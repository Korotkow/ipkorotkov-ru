#!/usr/bin/env python3
"""Insert the Yandex.Metrika counter (113864441) into every HTML page that lacks it.

Idempotent: any page already containing mc.yandex.ru/watch/ is left untouched.
Run on the gh-pages checkout: python3 scripts/metrika_fix_v1.py <site-root>
"""
import sys
from pathlib import Path

COUNTER_ID = "113864441"

SNIPPET = """
<!-- Yandex.Metrika counter -->
<script type="text/javascript" >
   (function(m,e,t,r,i,k,a){m[i]=m[i]||function(){(m[i].a=m[i].a||[]).push(arguments)};
   m[i].l=1*new Date();
   for (var j = 0; j < document.scripts.length; j++) {if (document.scripts[j].src === r) {return;}}
   k=e.createElement(t),a=e.getElementsByTagName(t)[0],k.async=1,k.src=r,a.parentNode.insertBefore(k,a)
   })(window, document,'script','https://mc.yandex.ru/metrika/tag.js?id=113864441', 'ym');

   ym(113864441, 'init', {ssr:true, webvisor:true, clickmap:true, ecommerce:"dataLayer", referrer: document.referrer, url: location.href, accurateTrackBounce:true, trackLinks:true});
</script>
<noscript><div><img src="https://mc.yandex.ru/watch/113864441" style="position:absolute; left:-9999px;" alt="" /></div></noscript>
<!-- /Yandex.Metrika counter -->
"""


def patch(path):
    data = path.read_text(encoding="utf-8")
    if "mc.yandex.ru/watch/" in data:
        return False
    i = data.lower().find("</head>")
    if i < 0:
        return False
    actual = data[i:i + 7]
    data = data[:i] + SNIPPET + actual + data[i + 7:]
    path.write_text(data, encoding="utf-8")
    return True


def main():
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
    changed = 0
    total = 0
    for path in sorted(root.rglob("*.html")):
        total += 1
        try:
            if patch(path):
                changed += 1
                print("METRIKA INSERTED:", path)
        except Exception as exc:
            print("SKIP %s: %s" % (path, exc))
    print("[metrika_fix_v1] html files: %d, changed: %d" % (total, changed))
    return 0


if __name__ == "__main__":
    sys.exit(main())
