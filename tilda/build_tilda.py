# -*- coding: utf-8 -*-
"""Собирает версию сайта «Сауле» для Тильды из ../index.html.

Тильда не принимает готовый сайт, поэтому:
- стили и скрипт лежат отдельными файлами тут (app.css, app.js);
- Тильда подключает saule.css и saule.js с GitHub Pages: это крошечные загрузчики, которые тянут app.css и app.js
  с jsDelivr. Поэтому при правке стилей или скрипта Тильду трогать не нужно;
- картинки, логотипы и шрифты отдаёт jsDelivr (тот же репозиторий, закреплённый коммит): GitHub у части
  казахстанских провайдеров отдаёт 6-25 КБ/с, jsDelivr в разы быстрее;
- разметка режется на три куска (block1..3.html), каждый вставляется в свой блок T123 «HTML-код»;
- все пути к картинкам, PDF, логотипам и шрифтам становятся полными адресами.

Запуск из корня репозитория, в два шага (jsDelivr отдаёт файлы по номеру коммита, поэтому сначала коммит):
1. Закоммитить и запушить новые картинки, если были (сборка берёт последний коммит, где менялись img, logo, fonts).
2. python tilda/build_tilda.py   -> пишет app.css и app.js. Закоммитить и запушить их.
3. python tilda/build_tilda.py   -> пишет загрузчики saule.css, saule.js и block1..3.html. Закоммитить и запушить.
Новые стили и скрипт доходят до сайта сами за 10 минут. block1..3.html вставлять в Тильду, только если менялась разметка.
"""
import io, os, re, subprocess, sys

BASE = 'https://ilyasaffonovv-commits.github.io/saule/'
VER = sys.argv[1] if len(sys.argv) > 1 else '1'
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

def git(*a):
    return subprocess.check_output(('git', '-c', 'safe.directory=*') + a, cwd=ROOT).decode('utf-8', 'replace').strip()
assert not git('status', '--porcelain', '--', 'img', 'logo', 'fonts'), 'сначала закоммить и запушь изменения в img, logo, fonts'
REF = git('log', '-1', '--format=%H', '--', 'img', 'logo', 'fonts')
assert re.fullmatch(r'[0-9a-f]{40}', REF), REF
CDN = 'https://cdn.jsdelivr.net/gh/ilyasaffonovv-commits/saule@%s/' % REF

s = io.open(os.path.join(ROOT, 'index.html'), encoding='utf-8', newline='').read().replace('\r\n', '\n')

# --- стили ---
css = '\n'.join(m.group(1) for m in re.finditer(r'<style[^>]*>(.*?)</style>', s, re.S))
css, n_font = re.subn(r'url\((["\']?)fonts/', lambda m: 'url(' + m.group(1) + CDN + 'fonts/', css)
# Базовые стили Тильды (tilda-grid) нашим не мешают: наши правила идут позже и сильнее.
css_guard = ''

# --- скрипты ---
scripts = list(re.finditer(r'<script([^>]*)>(.*?)</script>', s, re.S))
s_early, s_ld, s_open, s_main = scripts[0], scripts[1], scripts[2], scripts[3]
assert 'ld+json' in s_ld.group(1) and len(s_main.group(2)) > 50000, 'структура index.html изменилась'
js = s_main.group(2)
# В index.html все пути к фото идут через B (пусто), IM и IT. Тут B становится адресом CDN.
assert js.count("const B='';") == 1 and not re.search(r'''="img/|(?<!B\+)'img/'\+''', js), 'пути к фото в скрипте изменились'
js = js.replace("const B='';", "const B='" + CDN + "';")
n1 = len(re.findall(r'\bI[MT]\b|B\+', js))

# --- разметка ---
b0 = s.index('<body')
b0 = s.index('>', b0) + 1
body = s[b0:s_main.start()]
body, n_attr = re.subn(r'((?:src|href|srcset)=")((?:img|pdf|logo)/)', lambda m: m.group(1) + (BASE if m.group(2) == 'pdf/' else CDN) + m.group(2), body)
assert not re.search(r'(?:src|href|srcset|poster)="(?:img|pdf|logo|fonts)/', body)

i_menu = body.index('<section class="menu" id="menu">')
i_halls = body.index('<section class="halls" id="halls">')
head_bits = (
    '<link rel="stylesheet" href="%stilda/saule.css?v=%s">\n' % (BASE, VER)
    + '<script>' + s_early.group(2) + '</script>\n'
    + s_ld.group(0).replace('"img/', '"' + BASE + 'img/') + '\n'
)
# Тильда красит все ссылки внутри #allrecords в свой цвет и добавляет отступы спискам (правила с id сильнее наших).
# Поэтому каждый кусок сразу после загрузки переезжает в свой контейнер #saule-root перед #allrecords.
MOVE = ('<script>(function(){var p=document.currentScript.previousElementSibling,r=document.getElementById("saule-root");'
        'if(!r){r=document.createElement("div");r.id="saule-root";var a=document.getElementById("allrecords");'
        'if(a&&a.parentNode){a.parentNode.insertBefore(r,a)}else{document.body.insertBefore(r,document.body.firstChild)}}'
        'while(p.firstChild){r.appendChild(p.firstChild)}p.parentNode.removeChild(p)})();</script>\n')
def part(html):
    return '<div class="saule-part">\n' + html.strip() + '\n</div>\n' + MOVE
blocks = [
    head_bits + part(body[:i_menu]),
    part(body[i_menu:i_halls]),
    part(body[i_halls:]) + '<script src="%stilda/saule.js?v=%s"></script>\n' % (BASE, VER),
]

def w(name, text):
    io.open(os.path.join(HERE, name), 'w', encoding='utf-8', newline='\n').write(text)
    print('%-12s %7d байт' % (name, len(text.encode('utf-8'))))

w('app.css', css + '\n' + css_guard + 'html{--saule-css:1}\n')
w('app.js', js)
if git('status', '--porcelain', '--', 'tilda/app.css', 'tilda/app.js'):
    print('Шаг 1 из 2: закоммить и запушь tilda/app.css и tilda/app.js, потом запусти сборку ещё раз.')
    sys.exit(0)
CODE = git('log', '-1', '--format=%H', '--', 'tilda/app.css', 'tilda/app.js')
CODE_CDN = 'https://cdn.jsdelivr.net/gh/ilyasaffonovv-commits/saule@%s/tilda/' % CODE
# Загрузчики. GitHub у части провайдеров медленный, поэтому с него идут только эти две строчки,
# а сами стили и скрипт (как и фото) отдаёт jsDelivr. Если jsDelivr не ответил, берём копию с GitHub.
w('saule.css', '/* стили сайта лежат на CDN, сборка tilda/build_tilda.py */\n@import url("%sapp.css");\n' % CODE_CDN)
w('saule.js', '/* скрипт сайта лежит на CDN, сборка tilda/build_tilda.py */\n'
  '(function(){var C="%s",G="%stilda/",d=document;'
  'function js(u,f){var s=d.createElement("script");s.src=u;s.onerror=f||null;d.body.appendChild(s)}'
  'if(getComputedStyle(d.documentElement).getPropertyValue("--saule-css").trim()!=="1"){'
  'var l=d.createElement("link");l.rel="stylesheet";l.href=G+"app.css";d.head.appendChild(l)}'
  'js(C+"app.js",function(){js(G+"app.js")})})();\n' % (CODE_CDN, BASE))
for i, b in enumerate(blocks, 1):
    w('block%d.html' % i, b)
print('пути: шрифты', n_font, '| разметка', n_attr, '| скрипт', n1, '| CDN фото', REF[:7], '| CDN код', CODE[:7])

# --- локальная проверка: страница, собранная как на Тильде ---
rec = ('<div id="rec%d" class="r t-rec" style=" " data-record-type="131">\n<!-- T123 -->\n<div class="t123">'
       '<div class="t-container_100 "><div class="t-width t-width_100 ">\n%s\n</div></div></div></div>\n')
test = ('<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">'
        '<title>Сауле: проверка сборки под Тильду</title><meta name="robots" content="noindex,nofollow">'
        '<meta name="description" content="">'
        '<link rel="stylesheet" href="https://static.tildacdn.pro/css/tilda-grid-3.0.min.css">'
        '<link rel="stylesheet" href="https://static.tildacdn.pro/ws/project1571674/tilda-blocks-page6990545.min.css">'
        '</head><body class="t-body" style="margin:0;"><div id="allrecords" class="t-records" data-hook="blocks-collection-content-node">\n'
        + ''.join(rec % (100 + i, b) for i, b in enumerate(blocks))
        + '</div></body></html>\n')
test = test.replace(BASE + 'tilda/saule.css', 'saule.css').replace(BASE + 'tilda/saule.js', 'saule.js')
w('_test.html', test)
