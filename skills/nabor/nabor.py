#!/usr/bin/env python3
"""Ролик из rolik.json. Запуск из папки человека, R = rabota/ИМЯ:
  nabor.py golos  R                озвучить текст сцен, узнать время каждого слова
  nabor.py svoy   R запись.mp3     взять твою запись вместо озвучки
  nabor.py kadry  R [сек сек ...]  лист кадров: по два на сцену или в названные секунды
  nabor.py ocenka R                оценка движения: 8 проверок и список слабых мест
  nabor.py sobrat R                собрать ролик в папку gotovo и проверить файл
"""
import asyncio, contextlib, difflib, io, json, math, mimetypes, os, re, subprocess, sys, time, wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import unquote, urlparse
from osnova import Beda, DOM, chernye, ff, ffmpeg, info, kadrov, load, save, zapusk

TUT = Path(__file__).resolve().parent / 'dvizhok'
FPS, ADRES = 30, 'http://nabor.local'
GOLOSA = {'muzhskoy': 'ru-RU-DmitryNeural', 'zhenskiy': 'ru-RU-SvetlanaNeural'}
norm = lambda s: re.sub(r'[^а-яa-z0-9]', '', s.lower().replace('ё', 'е'))


# ---------- браузер ----------
@contextlib.contextmanager
def brauzer():
    os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH', str(DOM / 'brauzer'))
    from playwright.sync_api import sync_playwright, Error
    kl = ['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--hide-scrollbars', '--force-color-profile=srgb']
    with sync_playwright() as p:
        b, bedy = None, []
        svoy = os.environ.get('NABOR_BRAUZER')           # свой путь к Chrome, если нужен
        for kak in ([{'executable_path': svoy}] if svoy else []) + [{}, {'channel': 'chrome'}, {'channel': 'msedge'}]:
            try:
                b = p.chromium.launch(args=kl, **kak)
                break
            except Error as e:
                bedy.append(str(e)[-900:])
        if not b:
            raise Beda('нечем рисовать кадры. Запусти ustanovka.py --postavit\n' + bedy[0])
        try:
            yield b
        finally:
            b.close()


def stranica(b, R, D, mashtab=1.0):
    """Открыть движок с этим роликом. Файлы отдаём сами, в интернет страница не ходит."""
    p = b.new_page(viewport={'width': 1080, 'height': 1920}, device_scale_factor=mashtab)
    oshibki = []
    p.on('pageerror', lambda e: oshibki.append(str(e)))

    def otdat(route):
        put = unquote(urlparse(route.request.url).path)
        if not route.request.url.startswith(ADRES + '/'):
            return route.abort()
        if put == '/rolik.json':
            return route.fulfill(body=json.dumps(D, ensure_ascii=False), content_type='application/json; charset=utf-8')
        koren = R / 'video' if put.startswith('/video/') else TUT
        f = (koren / put.removeprefix('/video/').lstrip('/')).resolve()
        if koren.resolve() not in f.parents or not f.is_file():
            return route.fulfill(status=404, body='')
        tip = {'.js': 'text/javascript', '.woff2': 'font/woff2'}.get(f.suffix) or mimetypes.guess_type(f.name)[0] or 'application/octet-stream'
        route.fulfill(body=f.read_bytes(), content_type=tip)
    p.route('**/*', otdat)
    p.goto(ADRES + '/index.html')
    try:
        p.wait_for_function('window.zagruzhen', timeout=30000)
        p.evaluate('nabor.nachalo()')
    except Exception as e:
        raise Beda('ролик не открылся: ' + (oshibki[0] if oshibki else str(e).split('\n')[0])) from None
    return p


# ---------- ролик ----------
def zagruzit(R, nuzhno_vremya=True):
    R = Path(R)
    D = load(R / 'rolik.json')
    if not D.get('sceny'):
        raise Beda('в rolik.json нет сцен')
    if not nuzhno_vremya:
        return R, D
    if not (R / 'vremya.json').exists():
        raise Beda('сначала команда golos (или montazh.py rezat для своей съёмки)')
    V = load(R / 'vremya.json')
    golova, W = D.get('stil') == 'golova', V['slova']
    if golova:
        n = 0
        for s in D['sceny']:
            if 'slova' not in s:
                raise Beda('для вида «голова» у каждой сцены нужны номера слов: "slova": [0, 12]')
            a, b = s['slova']
            if a != n or b < a or b >= len(W):
                raise Beda(f'сцены должны идти подряд без пропусков: ждал слово {n}, стоит {a}-{b}, всего слов {len(W)}')
            s['chisla'], n = (a, b), b + 1
        if n != len(W):
            raise Beda(f'последняя сцена должна закончиться словом {len(W) - 1}')
        konec, D['kadrov_video'] = V['dlina'], V['kadrov']
    else:
        if V.get('tekst') != tekst_rolika(D)[0]:
            raise Beda('текст сцен изменился после озвучки, повтори команду golos')
        n = 0
        for s in D['sceny']:
            k = len(s['rech'].split())
            s['chisla'], n = (n, n + k - 1), n + k
        konec = V['dlina'] + float(D.get('hvost', 1.1))
    D['slova'] = []
    for i, s in enumerate(D['sceny']):
        a, b = s['chisla']
        s['nachalo'] = W[a][1]
        s['slova_vremya'] = [w[:3] for w in W[a:b + 1]]
        D['slova'] += [[*w[:3], i] for w in W[a:b + 1]]
    D['dlina'] = round(math.floor(konec * FPS) / FPS, 4)
    return R, D


def tekst_rolika(D):
    """Текст для экрана и текст для голоса: в "chitat" записано, как произносить трудные слова."""
    for i, s in enumerate(D['sceny'], 1):
        if not s.get('rech', '').strip():
            raise Beda(f'в сцене {i} нет речи')
    ekran = ' '.join(' '.join(s['rech'].split()) for s in D['sceny'])
    zamena = {norm(k): v for k, v in D.get('chitat', {}).items()}
    vsluh = []
    for w in ekran.split():
        z = zamena.get(norm(w))
        vsluh.append(re.sub(r'[\w-]+', lambda m: z, w, count=1) if z else w)
    return ekran, vsluh


def sovmestit(ekran, uslyshano, dlina):
    """Каждому слову с экрана дать время. uslyshano = [слово, с, до]; где не совпало, делим промежуток поровну."""
    A, B = [norm(w) for w in ekran], [norm(w[0]) for w in uslyshano]
    vr = [None] * len(A)
    for op, a1, a2, b1, b2 in difflib.SequenceMatcher(None, A, B, autojunk=False).get_opcodes():
        if op == 'equal' or (op == 'replace' and a2 - a1 == b2 - b1):
            for i in range(a2 - a1):
                vr[a1 + i] = uslyshano[b1 + i][1:3]
        elif op == 'replace':
            s, e = uslyshano[b1][1], uslyshano[b2 - 1][2]
            for i in range(a2 - a1):
                vr[a1 + i] = [s + (e - s) * i / (a2 - a1), s + (e - s) * (i + 1) / (a2 - a1)]
    i = 0
    while i < len(vr):
        if vr[i] is None:
            j = i
            while j < len(vr) and vr[j] is None:
                j += 1
            s, e = vr[i - 1][1] if i else 0.0, vr[j][0] if j < len(vr) else dlina
            for k in range(i, j):
                vr[k] = [s + (e - s) * (k - i) / (j - i), s + (e - s) * (k - i + 1) / (j - i)]
            i = j
        i += 1
    return [[w, round(a, 3), round(max(b, a + .05), 3)] for w, (a, b) in zip(ekran, vr)]


def dlina_zvuka(p):
    t = subprocess.run([ffmpeg()[0], '-hide_banner', '-nostdin', '-i', str(p), '-f', 'null', '-'], capture_output=True).stderr.decode('utf-8', 'replace')
    m = re.findall(r'time=(\d+):(\d+):([\d.]+)', t)
    if not m:
        raise Beda('не читается звук ' + str(p))
    return int(m[-1][0]) * 3600 + int(m[-1][1]) * 60 + float(m[-1][2])


def cmd_golos(R):
    R, D = zagruzit(R, False)
    ekran, vsluh = tekst_rolika(D)
    import edge_tts
    golos = GOLOSA.get(D.get('golos', 'muzhskoy'), D.get('golos'))

    async def skazat():
        c = edge_tts.Communicate(' '.join(vsluh), golos, rate=f'{int(D.get("skorost", 12)):+d}%', boundary='WordBoundary')
        b, w = io.BytesIO(), []
        async for q in c.stream():
            if q['type'] == 'audio':
                b.write(q['data'])
            else:
                w.append([q['text'], q['offset'] / 1e7, (q['offset'] + q['duration']) / 1e7])
        return b.getvalue(), w
    for zhdat in (3, 6, 12, 20, 30, 0):                  # сбои у голоса короткие: пережидаем
        try:
            zvuk, w = asyncio.run(skazat())
            break
        except Exception as e:
            if zhdat:
                print(f'Голос не ответил, повторяю через {zhdat} с', flush=True)
                time.sleep(zhdat)
            else:
                raise Beda(f'голос не ответил ({type(e).__name__}). Проверь интернет, повтори через пару минут или поставь "golos": "zhenskiy". Другой путь: записать текст самому и дать команду svoy')
    (R / 'golos_syroy.mp3').write_bytes(zvuk)
    zapisat(R, ekran, szhat_pauzy(R, sovmestit(vsluh, w, dlina_zvuka(R / 'golos_syroy.mp3'))), len(w))


def szhat_pauzy(R, W, do=.3):
    """Между фразами голос молчит почти секунду. Оставляем треть, слова сдвигаем."""
    import numpy as np
    SR = 48000
    x = np.frombuffer(ff('-v', 'error', '-i', R / 'golos_syroy.mp3', '-ar', SR, '-ac', 1, '-f', 's16le', '-', bajty=True), np.int16).astype(np.float32)
    kuski, p, sdvig, out = [], 0, 0.0, []
    tiho = np.abs(x) < 260
    for i, (w, a, b) in enumerate(W):
        if i and a - W[i - 1][2] > do:                   # режем только там, где по звуку правда тишина
            s, e = int(W[i - 1][2] * SR), int(a * SR)
            gr = np.flatnonzero(~tiho[s:e])
            hvost = s + (gr[gr < (e - s) * .7].max(initial=0)) + int(.06 * SR)
            lish = e - int(.05 * SR) - hvost - int((do - .11) * SR)
            if lish > 0:
                kuski.append(x[p:hvost + int((do - .11) * SR / 2)])
                p = hvost + int((do - .11) * SR / 2) + lish
                sdvig += lish / SR
        out.append([w, round(a - sdvig, 3), round(b - sdvig, 3)])
    kuski.append(x[p:])
    for k in kuski:                                      # мягкие края, чтобы не щёлкало
        n = min(240, len(k) // 2)
        k[:n] *= np.linspace(0, 1, n)
        k[len(k) - n:] *= np.linspace(1, 0, n)
    y = np.concatenate(kuski).astype(np.int16)
    with wave.open(str(R / 'golos.wav'), 'wb') as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR); f.writeframes(y.tobytes())
    return out


def zapisat(R, ekran, W, uslyshano):
    W = [[e, *w[1:]] for e, w in zip(ekran.split(), W)]
    save(R / 'vremya.json', dict(tekst=ekran, slova=W, dlina=round(W[-1][2], 3)))
    slog = len(re.findall('[аеёиоуыэюя]', ekran.lower()))
    print(f'Озвучка: {W[-1][2]:.1f} с, слов {len(W)}, услышано {uslyshano}, {slog / W[-1][2]:.1f} слога в секунду')
    print('  '.join(f'{a:.1f} {w}' for w, a, _ in W))


def cmd_svoy(R, zapis):
    R, D = zagruzit(R, False)
    ekran, vsluh = tekst_rolika(D)
    from montazh import pcm, raspoznat, wav
    wav(zapis, R / 'svoy16.wav')
    w = raspoznat(pcm(R / 'svoy16.wav'))
    if not w:
        raise Beda('в записи не слышно слов')
    a = max(0, w[0]['s'] - .12)
    ff('-v', 'error', '-y', '-ss', a, '-i', zapis, '-map', '0:a:0', '-ar', 48000, '-ac', 1, R / 'golos.wav')
    sl = [[q['t'], q['s'] - a, q['do'] - a] for q in w]
    pohozhe = difflib.SequenceMatcher(None, [norm(x) for x in vsluh], [norm(x[0]) for x in sl]).ratio()
    zapisat(R, ekran, sovmestit(vsluh, sl, sl[-1][2]), len(w))
    if pohozhe < .8:
        print(f'ВНИМАНИЕ: запись и текст сцен сошлись на {pohozhe:.0%}. Поправь речь в rolik.json под запись и повтори')


# ---------- кадры ----------
def snyat(p, t, tip='jpeg', q=93):
    p.evaluate('t=>nabor.kadr(t)', t)
    return p.screenshot(type=tip, **({'quality': q} if tip == 'jpeg' else {}))


def list_kadrov(kk, f, sirina=5):
    """kk = [(подпись, jpeg)]: сложить в один лист."""
    from PIL import Image, ImageDraw, ImageFont
    im = [(t, Image.open(io.BytesIO(b)).convert('RGB')) for t, b in kk]
    w, h = im[0][1].size
    n = min(sirina, len(im))
    L = Image.new('RGB', (n * (w + 8), -(-len(im) // n) * (h + 38)), '#444')
    d = ImageDraw.Draw(L)
    for i, (t, k) in enumerate(im):
        x, y = i % n * (w + 8), i // n * (h + 38)
        L.paste(k, (x, y + 34))
        d.text((x + 6, y + 3), t, fill='#fff', font=ImageFont.load_default(24))
    L.save(f, quality=90)
    print('Лист кадров:', Path(f).as_posix())


def cmd_kadry(R, *sek):
    R, D = zagruzit(R)
    with brauzer() as b:
        p = stranica(b, R, D, .4)
        if sek:
            v = [float(s.replace(',', '.')) for s in sek]
        else:
            v = [0]
            for s in p.evaluate('nabor.sobytiya()'):
                v += [s['a'] + (s['b'] - s['a']) * .45, s['b'] - .28]
        list_kadrov([(f'{t:.2f}', snyat(p, t)) for t in v], R / 'kadry.jpg')


# ---------- оценка движения ----------
VERH, NIZ, LEVO, PRAVO, PRAVO_NIZ = 250, 1500, 50, 1010, 910          # где Инстаграм ничего не закрывает


def nalozhenie(a, b):
    return max(0, min(a['x'] + a['w'], b['x'] + b['w']) - max(a['x'], b['x'])) * max(0, min(a['y'] + a['h'], b['y'] + b['h']) - max(a['y'], b['y']))


def razobrat(sc, dlina, vidno, dvizh, W, golova):
    """8 проверок. Каждая: (название, прошла ли, что нашли). Без браузера, чтобы можно было проверить тестами."""
    I = []
    sob = sorted((e['t'], e['krup'], s['n']) for s in sc for e in s['sob'])
    pervoe = sob[0][0] if sob else 9
    skoro = [e for e in sob if e[0] <= 1.5]
    I.append(('Хук', pervoe <= .4 and len(skoro) >= (1 if golova else 2), [] if pervoe <= .4 and len(skoro) >= (1 if golova else 2) else [f'0.0-1.5 с: мало событий ({len(skoro)}), первое на {pervoe:.1f} с. Начни со сцены vopros или veer']))
    predel, prom, t0 = (4.2 if golova else 1.7), [], 0
    for t in [e[0] for e in sob] + [dlina - .9]:
        if t - t0 > predel:
            slova = ' '.join(w[0] for w in W if t0 <= w[1] < t)
            prom.append(f'{t0:.1f}-{t:.1f} с: {t - t0:.1f} с ничего нового, звучит «{slova}». Добавь сюда предмет, бирку или раздели сцену')
        t0 = max(t0, t)
    I.append(('Темп', not prom, prom))
    net = [f'сцена {s["n"]} ({s["vid"]}): в речи сцены нет слов ' + ', '.join(f'«{w}»' for w in s['net_slov']) for s in sc if s['net_slov']]
    I.append(('Попадание в слово', not net, net))
    dolgo = [f'сцена {s["n"]} ({s["vid"]}) идёт {s["b"] - s["a"]:.1f} с: раздели на две' for s in sc if s['b'] - s['a'] > (9 if golova else 7.5)]
    dolgo += [f'сцены {a["n"]} и {b["n"]} одного вида ({a["vid"]}): возьми другую' for a, b in zip(sc, sc[1:]) if a['vid'] == b['vid'] and a['vid'] != 'lico']
    dolgo += [f'сцена {s["n"]} ({s["vid"]}) всего {s["b"] - s["a"]:.1f} с: не успеть рассмотреть' for s in sc if s['b'] - s['a'] < 1.1]
    I.append(('Разные сцены', not dolgo, dolgo))
    kray, nal, melko = {}, {}, {}
    for t, el in vidno:
        tx = [e for e in el if e['tip'] != 'предмет']
        for e in el:
            zapas = 45 if e['tip'] == 'предмет' else 0
            pr = PRAVO_NIZ + 50 if e['y'] + e['h'] > 1080 and e['tip'] != 'предмет' else PRAVO
            if e['x'] < LEVO - zapas or e['x'] + e['w'] > pr + zapas or e['y'] < VERH - 5 or e['y'] + e['h'] > NIZ + zapas:
                kray.setdefault((e['tip'], e['imya']), f'{t:.1f} с: {e["tip"]} «{e["imya"]}» выходит за край: x {e["x"]:.0f}-{e["x"] + e["w"]:.0f}, y {e["y"]:.0f}-{e["y"] + e["h"]:.0f}. Сократи текст или уменьши предмет')
            if e.get('f') and e['f'] < 31:
                melko.setdefault(e['imya'], f'{t:.1f} с: мелкий текст «{e["imya"]}», {e["f"]:.0f} точек')
        for i, a in enumerate(tx):
            for b in el if a['tip'] == 'субтитр' else ():
                verh, niz = max(a['y'], b['y']), min(a['y'] + a['h'], b['y'] + b['h'])
                if b['tip'] == 'предмет' and niz - verh > 26 and nalozhenie(a, b) > 1500:
                    nal.setdefault((b['imya'],), f'{t:.1f} с: предмет «{b["imya"]}» закрывает субтитр «{a["imya"]}». Поставь ему меньший "r" или возьми другую сцену')
            for b in tx[i + 1:]:
                if nalozhenie(a, b) > 900 and a['imya'].strip() and b['imya'].strip():
                    nal.setdefault((a['imya'], b['imya']), f'{t:.1f} с: «{a["imya"]}» налезает на «{b["imya"]}»')
    I.append(('Границы Инстаграма', not kray, list(kray.values())[:6]))
    I.append(('Текст читается', not nal and not melko, (list(nal.values()) + list(melko.values()))[:6]))
    stoit, a = [], None
    for t, d in dvizh + [(dlina, 9)]:
        if d < .05 and a is None:
            a = t
        if d >= .05 and a is not None:
            if t - a > .5 and a < dlina - 1.2:
                stoit.append(f'{a:.1f}-{t:.1f} с: картинка стоит')
            a = None
    I.append(('Картинка живая', not stoit, stoit))
    slog = len(re.findall('[аеёиоуыэюя]', ' '.join(w[0] for w in W).lower())) / max(.1, W[-1][2] - W[0][1])
    rech = ([f'{slog:.1f} слога в секунду: быстро, сократи текст'] if slog > 7.6 else []) + ([f'{slog:.1f} слога в секунду: медленно'] if slog < 3.2 else []) + ([f'ролик {dlina:.0f} с: сократи до 60'] if dlina > 75 else [])
    dyry = [f'{x[2]:.1f}-{y[1]:.1f} с: тишина {y[1] - x[2]:.1f} с' for x, y in zip(W, W[1:]) if y[1] - x[2] > .9]
    I.append(('Речь', not rech and not dyry, rech + dyry))
    return I


def cmd_ocenka(R):
    import numpy as np
    from PIL import Image
    R, D = zagruzit(R)
    golova = D.get('stil') == 'golova'
    with brauzer() as b:
        p = stranica(b, R, D, .2)
        sc, vidno, dvizh, bylo = p.evaluate('nabor.sobytiya()'), [], [], None
        n = int(D['dlina'] * 6)
        for i in range(n):
            t = i / 6
            a = np.asarray(Image.open(io.BytesIO(snyat(p, t, q=80))).convert('L'), np.float32)
            if bylo is not None:
                dvizh.append((t, float(np.abs(a - bylo).mean())))
            bylo = a
            if i % 2:
                vidno.append((t, p.evaluate('t=>nabor.chtoVidno(t)', t)))
    I = razobrat(sc, D['dlina'], vidno, dvizh, D['slova'], golova)
    horosho = sum(x[1] for x in I)
    print(f'ОЦЕНКА {horosho}/8, ролик {D["dlina"]:.1f} с, сцен {len(sc)}, событий {sum(len(s["sob"]) for s in sc)}')
    for imya, ok, chto in I:
        print('ХОРОШО ' if ok else 'СЛАБО  ', imya)
        for q in chto:
            print('        ', q)
    save(R / 'ocenka.json', dict(ocenka=horosho, slabye=[q for x in I for q in x[2]]))
    print('Проверки пройдены. Теперь посмотри кадры: программа не видит, понятна ли картинка' if horosho == 8 else 'Поправь rolik.json и повтори оценку')


# ---------- сборка ----------
def kusok(a):
    """Отдельный процесс: нарисовать кадры a..b и сжать их в свой файл."""
    R, n, s, e = Path(a[0]), int(a[1]), int(a[2]), int(a[3])
    _, D = zagruzit(R)
    f = R / f'kusok_{n}.mp4'
    with brauzer() as b:
        p = stranica(b, R, D)
        v = subprocess.Popen([ffmpeg()[0], '-v', 'error', '-y', '-f', 'image2pipe', '-c:v', 'mjpeg', '-r', str(FPS), '-i', '-', '-vf', 'scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p', '-c:v', 'libx264', '-preset', 'fast', '-crf', '17', '-threads', '2',
                              '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', str(f)], stdin=subprocess.PIPE)
        for i in range(s, e):
            v.stdin.write(snyat(p, i / FPS, q=95))
            if (i - s) % 60 == 0:
                print(f'часть {n + 1}: {i - s} из {e - s}', flush=True)
        v.stdin.close()
        if v.wait():
            raise Beda('не сжалась часть видео')


def cmd_kusok(*a):
    kusok(a)


def cmd_sobrat(R):
    R, D = zagruzit(R)
    vsego = round(D['dlina'] * FPS)
    n = max(1, min(4, (os.cpu_count() or 2) // 2, vsego // 90))
    gr = [round(vsego * i / n) for i in range(n + 1)]
    with ThreadPoolExecutor(n) as ex:
        kod = list(ex.map(lambda i: subprocess.call([sys.executable, __file__, 'kusok', str(R), str(i), str(gr[i]), str(gr[i + 1])]), range(n)))
    if any(kod):
        raise Beda('часть кадров не нарисовалась, причина выше')
    (R / 'spisok.txt').write_text(''.join(f"file 'kusok_{i}.mp4'\n" for i in range(n)), 'utf-8')
    G = Path('gotovo')
    G.mkdir(exist_ok=True)
    o, k = G / f'{R.name}.mp4', 2
    while o.exists():
        o, k = G / f'{R.name}_{k}.mp4', k + 1
    ff('-v', 'error', '-y', '-f', 'concat', '-safe', 0, '-i', 'spisok.txt', '-i', 'golos.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-af', f'aformat=channel_layouts=stereo,loudnorm=I=-14:TP=-1.5:LRA=9,aformat=sample_rates=48000:channel_layouts=stereo,apad,atrim=0:{vsego / FPS:.4f}',
       '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', 'sobrano.mp4', cwd=R)
    (R / 'sobrano.mp4').replace(o)
    for i in range(n):
        (R / f'kusok_{i}.mp4').unlink()
    i, ok = info(o), True
    for c, t in ((kadrov(o) == vsego, f'кадров {kadrov(o)} из {vsego}'), ((i['w'], i['h']) == (1080, 1920), f'кадр {i["w"]}x{i["h"]}'), (not chernye(o), 'чёрных кадров нет' if not chernye(o) else 'есть чёрные кадры: ' + ', '.join(chernye(o)))):
        print('ХОРОШО ' if c else 'ПЛОХО  ', t)
        ok = ok and c
    print(f'{"Готово" if ok else "Собрано с замечаниями"}: {o.resolve()}, {i["dl"]:.1f} с, {o.stat().st_size / 1e6:.1f} МБ')


KOMANDY = dict(golos=cmd_golos, svoy=cmd_svoy, kadry=cmd_kadry, ocenka=cmd_ocenka, sobrat=cmd_sobrat, kusok=cmd_kusok)

if __name__ == '__main__':
    zapusk(KOMANDY, __doc__)
