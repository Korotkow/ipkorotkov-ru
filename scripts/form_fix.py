#!/usr/bin/env python3
"""v34: капча-off (v32) + AJAX-обработчик формы FormSubmit.

Фон: при деградации FormSubmit (14-15.12.2026) нативный POST обрабатывается
больше 35 секунд, и браузер показывает страницу ошибок formsubmit.co вместо
thanks.html, хотя заявка доставляется. Скрипт вставляет в страницы с формой
inline-скрипт, который:
  - перехватывает submit формы .contact-form-modern;
  - если файлов нет - отправляет поля через AJAX-эндпоинт (JSON);
  - при успехе заменяет форму сообщением «Заявка получена»;
  - при ошибке/таймауте отпускает нативную отправку (fallback, файлы дойдут);
  - если файлы выбраны - сразу нативная отправка (AJAX файлы не несёт).
Идемпотентно: страницы с маркером data-cfajax="v34" не трогаются.
"""
import glob
import os
import sys

FORMSUBMIT_MARK = '<input type="hidden" name="_captcha" value="false">'

AJAX_BLOCK = '''
<style>
.contact-form-modern .cf-ok{padding:6px 0 2px}
.contact-form-modern .cf-ok h3{margin:0 0 10px;font-size:clamp(22px,3vw,28px);line-height:1.25;font-weight:700;color:#17283b}
.contact-form-modern .cf-ok p{margin:0;color:#667487;font-size:15px;line-height:1.6}
</style>
<script data-cfajax="v34">
(function(){function init(){var f=document.querySelector('form.contact-form-modern');if(!f||f.getAttribute('data-ajax-on'))return;f.setAttribute('data-ajax-on','1');f.addEventListener('submit',function(e){if(f.getAttribute('data-native'))return;e.preventDefault();var btn=f.querySelector('.cf-submit');var txt=btn?btn.innerHTML:'';if(btn){btn.disabled=true;btn.innerHTML='Отправляем… это занимает до минуты';}var fl=f.querySelector('input[type=file]');if(fl&&fl.files&&fl.files.length>0){f.setAttribute('data-native','1');f.submit();return;}var payload={};var fd=new FormData(f);fd.forEach(function(v,k){if(typeof v==='string')payload[k]=v;});var ctl=('AbortController' in window)?new AbortController():null;var timer=ctl?setTimeout(function(){ctl.abort();},95000):null;fetch('https://formsubmit.co/ajax/tochka_rosta24@list.ru',{method:'POST',headers:{'Content-Type':'application/json','Accept':'application/json'},body:JSON.stringify(payload)}).then(function(r){try{return r.json();}catch(err){return {};}}).then(function(d){if(timer)clearTimeout(timer);var ok=d&&(d.success==='true'||d.success===true);if(ok){while(f.firstChild)f.removeChild(f.firstChild);var box=document.createElement('div');box.className='cf-ok';box.innerHTML='<h3>Заявка получена</h3><p>Спасибо! Мы свяжемся с вами по указанным контактам.</p>';f.appendChild(box);}else{if(btn){btn.disabled=false;btn.innerHTML=txt;}f.setAttribute('data-native','1');f.submit();}}).catch(function(){if(timer)clearTimeout(timer);if(btn){btn.disabled=false;btn.innerHTML=txt;}f.setAttribute('data-native','1');f.submit();});});}if(document.readyState==='loading'){document.addEventListener('DOMContentLoaded',init);}else{init();}})();
</script>
'''


def main(site):
    if not os.path.isdir(site):
        alt = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), site)
        if os.path.isdir(alt):
            site = alt
        else:
            print("form_fix: site dir not found:", site)
            return 0
    total = ajax = 0
    for path in sorted(glob.glob(os.path.join(site, "**", "*.html"), recursive=True)):
        try:
            with open(path, encoding="utf-8") as f:
                text = f.read()
        except Exception:
            continue
        changed = False
        if "formsubmit.co" in text and FORMSUBMIT_MARK not in text:
            idx = text.find('<form class="contact-form-modern"')
            if idx >= 0:
                gt = text.find(">", idx)
                if gt >= 0:
                    text = text[:gt + 1] + "\n  " + FORMSUBMIT_MARK + text[gt + 1:]
                    changed = True
                    total += 1
                    print("form_fix captcha:", os.path.relpath(path, site).replace(os.sep, "/"))
        if "formsubmit.co" in text and 'data-cfajax="v34"' not in text and '<form class="contact-form-modern"' in text:
            end = text.find("</form>")
            if end >= 0:
                insert_at = end + len("</form>")
                text = text[:insert_at] + AJAX_BLOCK + text[insert_at:]
                changed = True
                ajax += 1
                print("form_fix ajax:", os.path.relpath(path, site).replace(os.sep, "/"))
        if changed:
            try:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(text)
            except Exception as exc:
                print("form_fix write failed:", path, exc)
    print("form_fix total:", total, "ajax:", ajax)

    # metrika_fix_v1: insert the Yandex.Metrika counter into every page that lacks it.
    metrika = os.path.join(os.path.dirname(os.path.abspath(__file__)), "metrika_fix_v1.py")
    if os.path.isfile(metrika):
        import subprocess
        r = subprocess.run([sys.executable, metrika, site])
        if r.returncode:
            raise SystemExit("metrika_fix_v1 failed: %d" % r.returncode)

    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "site"))
