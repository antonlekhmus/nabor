#!/usr/bin/env python3
"""Монтаж своей съёмки. Запуск из папки человека:
  montazh.py slova [видео]               распознать речь, найти паузы, «э-э» и повторы
  montazh.py kadry rabota/ИМЯ видео С-ДО [С-ДО ...]   картинка с кадрами на каждый отрезок
  montazh.py plan  rabota/ИМЯ            уточнить резы по plan.json и показать план
  montazh.py rezat rabota/ИМЯ            вырезать, склеить, подготовить слова и кадры для сцен
"""
import re, shutil, sys, wave
from pathlib import Path
from logika import FILL, dolgoe, norm, ostalis, ostavit, podognat, povtory, slova_rolika, tihoe_mesto, zadevaet
from osnova import DOM, Beda, VIDEO, ff, info, load, save, sha, svet, zapusk

SR, HOP = 16000, 320            # громкость считаем каждые 20 мс
MODEL = 'small'
SVOYA = DOM / 'model-small'                       # запасное место модели, см. ustanovka.py
_m = None


# ---------- звук ----------
def wav(src, dst):
    ff('-v', 'error', '-y', '-i', src, '-map', '0:a:0', '-af', 'aresample=async=1:first_pts=0', '-ac', 1, '-ar', SR, dst)


def pcm(p):
    import numpy as np
    with wave.open(str(p)) as w:
        return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768


def level(x):
    import numpy as np
    n = len(x) // HOP
    if n < 5:
        raise Beda('в видео почти нет звука')
    db = 20 * np.log10(np.sqrt((x[:n * HOP].reshape(n, HOP) ** 2).mean(1) + 1e-10))
    lo, hi = np.percentile(db, 5), np.percentile(db, 95)
    return db, float(min(max(lo + 6, hi - 22), hi - 12))


def runs(mask, minlen):
    out, s = [], None
    for i, v in enumerate(list(mask) + [False]):
        if v and s is None:
            s = i
        if not v and s is not None:
            if (i - s) * HOP / SR >= minlen:
                out.append((s * HOP / SR, i * HOP / SR))
            s = None
    return out


def silences(x, minlen=.5):
    db, thr = level(x)
    loud = db > thr
    for a, b in runs(loud, 0):                       # щелчок короче 60 мс паузу не прерывает
        if b - a < .06:
            loud[round(a * SR / HOP):round(b * SR / HOP)] = False
    return runs(~loud, minlen)


def steady(x):
    """Ровный тянущийся звук от 0,24 с: так звучит «э-э» и «м-м»."""
    import numpy as np
    db, thr = level(x)
    n, W = len(db), 512
    V, F = np.zeros(n), np.zeros((n, 20))
    win = np.hanning(W)
    edges = np.geomspace(150, 4000, 21) * W / SR
    for i in range(n):
        f = x[i * HOP:i * HOP + W]
        if len(f) < W:
            f = np.pad(f, (0, W - len(f)))
        P = np.abs(np.fft.rfft(f * win)) ** 2
        for k in range(20):
            a = int(edges[k])
            F[i, k] = P[a:max(a + 1, int(edges[k + 1]))].mean()
        g = x[max(0, i * HOP - HOP // 2):(i + 2) * HOP]
        g = g - g.mean()
        ac = np.correlate(g, g, 'full')[len(g) - 1:]
        V[i] = ac[40:230].max() / (ac[0] + 1e-9) if len(ac) > 230 else 0     # голос, а не шум
    F = np.log(F + 1e-7)
    F -= F.mean(1, keepdims=True)
    F = np.array([F[max(0, i - 1):i + 2].mean(0) for i in range(n)])
    d = np.array([np.sqrt(((F[max(0, i - 3)] - F[min(n - 1, i + 3)]) ** 2).mean()) for i in range(n)])
    return runs((d < 1.4) & (db > thr + 4) & (V > .5), .24)


def asr(audio, prompt=None, tokenov=None):
    """Слова с временем. Всё считается на этом компьютере."""
    global _m
    if _m is None:
        from faster_whisper import WhisperModel
        _m = WhisperModel(str(SVOYA) if (SVOYA / 'model.bin').exists() else MODEL, device='cpu', compute_type='int8')
    dop = dict(temperature=0.0, max_new_tokens=tokenov) if tokenov else {}
    try:
        seg = list(_m.transcribe(audio, language='ru', word_timestamps=True, beam_size=5,
                                 condition_on_previous_text=False, initial_prompt=prompt, **dop)[0])
    except TypeError as e:
        if 'metadata_errors' in str(e):
            raise Beda('библиотека av слишком новая. Запусти ustanovka.py --postavit, она поставит av ниже 19')
        raise
    out = []
    for g in seg:
        for w in g.words or []:
            t = w.word.strip()
            if t.startswith('-') and out:            # «во» + «-первых» = одно слово
                out[-1]['t'] += t
                out[-1]['do'] = round(float(w.end), 2)
            elif t:
                out.append(dict(s=round(float(w.start), 2), do=round(float(w.end), 2), t=t, p=round(float(w.probability), 2)))
    return out


def listen(x, a, b):
    """Послушать короткое место отдельно, с подсказкой, что там могут быть «э-э»."""
    a, b = max(0, a - .6), min(len(x) / SR, b + .6)
    return [dict(w, s=round(w['s'] + a, 2), do=round(w['do'] + a, 2)) for w in
            asr(x[int(a * SR):int(b * SR)], 'Э-э, ну, м-м, э-э, вот, э-э, значит, эм, э-э.', 60)]


def raspoznat(x):
    """Вся речь по частям между паузами: целиком модель пропускает похожие дубли и работает дольше."""
    tiho, dl, rech, p, ws = silences(x), len(x) / SR, [], 0.0, []
    for a, b in tiho + [(dl, dl)]:
        if a - p > .1:
            if rech and p - rech[-1][1] < 1 and a - rech[-1][0] < 20:
                rech[-1][1] = a
            else:
                rech.append([p, a])
        p = b
    for a, b in rech:
        s0 = max(0, a - .3)
        ws += [dict(w, s=round(w['s'] + s0, 2), do=round(w['do'] + s0, 2)) for w in
               asr(x[int(s0 * SR):int((b + .3) * SR)], None, None if b - a > 25 else 60 + int(6 * (b - a)))]
    return podognat(ws, tiho)


def doslushat(x, ws):
    """Места, где говорят, а слов нет: распознать отдельно. Вернуть то, что так и не разобрали."""
    import numpy as np
    db, thr = level(x)
    cov = np.zeros(len(db), bool)
    for w in ws:
        cov[int(w['s'] * SR / HOP):int(w['do'] * SR / HOP) + 1] = True
    holes, neyasno = [], []
    for a, b in runs((db > thr) & ~cov, 0):
        if holes and a - holes[-1][1] < .3:
            holes[-1][1] = b
        else:
            holes.append([a, b])
    for a, b in holes:
        if b - a < .4:
            continue
        s0, add = max(0, a - .3), []
        for w in asr(x[int(s0 * SR):int((b + .3) * SR)], None, None if b - a > 25 else 60 + int(6 * (b - a))):
            w = dict(w, s=round(w['s'] + s0, 2), do=round(w['do'] + s0, 2), povtorno=True)
            dup = any(norm(q['t']).endswith(norm(w['t'])) and abs(q['do'] - w['s']) < .6 for q in ws)
            if a <= (w['s'] + w['do']) / 2 <= b and w['p'] >= .4 and norm(w['t']) and not dup:
                add.append(w)
        if add:
            ws += add
        else:
            neyasno.append((a, b))
    ws.sort(key=lambda w: w['s'])
    return neyasno


# ---------- команды ----------
def near(ws, a, b):
    l = [w['t'] for w in ws if w['do'] <= a + .1][-3:]
    r = [w['t'] for w in ws if w['s'] >= b - .1][:3]
    return ' '.join(l) + ' [...] ' + ' '.join(r)


def cmd_slova(f=None):
    for d in ('video', 'gotovo'):
        Path(d).mkdir(exist_ok=True)
    if not f:
        c = [p for p in Path('video').iterdir() if p.suffix.lower() in VIDEO and not p.name.startswith('.')]
        if not c:
            raise Beda(f'в папке video нет видео. Положи съёмку сюда: {Path("video").resolve()}')
        f = max(c, key=lambda p: p.stat().st_mtime)
    f = Path(f)
    if not f.is_file():
        raise Beda(f'нет такого видео: {f}')
    summa, R, n = sha(f), Path('rabota') / f.stem, 2
    while (R / 'slova.json').exists() and load(R / 'slova.json')['sha256'] != summa:     # другое видео с тем же именем
        R, n = Path('rabota') / f'{f.stem}_{n}', n + 1
    if (R / 'razbor.txt').exists():
        print((R / 'razbor.txt').read_text('utf-8'))
        return
    i = info(f)
    R.mkdir(parents=True, exist_ok=True)
    wav(f, R / 'zvuk.wav')
    x = pcm(R / 'zvuk.wav')
    ws = raspoznat(x)
    neyasno = doslushat(x, ws)
    for n, w in enumerate(ws):
        w['n'] = n
    ste, merged = steady(x), []
    for a, b in sorted(neyasno + ste + [(w['s'], w['do']) for w in ws if dolgoe(w)]):
        if merged and a <= merged[-1][1]:
            merged[-1][1] = max(b, merged[-1][1])
        else:
            merged.append([a, b])
    heard = []
    for a, b in merged:
        g = listen(x, a, b)
        heard.append((a, b, g))
        for w in ws:                                  # уточнить время слова, если оно было растянуто на «э-э»
            if not dolgoe(w):
                continue
            for q in g:
                if norm(q['t']) == norm(w['t']) and .05 < q['do'] - q['s'] < .6 * (w['do'] - w['s']) \
                        and w['s'] - .1 <= q['s'] and q['do'] <= w['do'] + .1:
                    w.update(bylo=[w['s'], w['do']], s=q['s'], do=q['do'])
                    break
    T = [f'Видео: {f}  длина {i["dl"]:.1f} с, кадр {i["w"]}x{i["h"]}, {i["fps"]} к/с',
         f'Рабочая папка: {R.as_posix()}', '', 'СЛОВА (номер, с, до, слово; ? = распознано неуверенно, + = найдено повторно)']
    T += [f'{w["n"]:4} {w["s"]:7.2f} {w["do"]:7.2f}  {w["t"]}{" ?" if w["p"] < .5 else ""}{" +" if w.get("povtorno") else ""}' for w in ws]
    T += ['', 'ПАУЗЫ ПО ЗВУКУ длиннее 0,5 с (в скобках готовые границы вырезки, у слов оставлено 0,12 с)']
    T += [f'  {a:.2f}-{b:.2f}  ({a + .12 if a > .05 else 0:.2f}-{b - .12 if b < i["dl"] - .1 else i["dl"]:.2f})  {near(ws, a, b)}' for a, b in silences(x)]
    T += ['', 'ВОЗМОЖНО «Э-Э»: ровный тянущийся звук. Бывает и протяжной гласной, сверь со словами']
    for a, b in ste:
        ins = ' '.join(w['t'] for w in ws if w['s'] < b - .05 and w['do'] > a + .05)
        T.append(f'  {a:.2f}-{b:.2f}  внутри слов: {ins or "НЕТ СЛОВ, почти наверняка «э-э»"}  | {near(ws, a, b)}')
    T += ['', 'ПОДОЗРИТЕЛЬНЫЕ МЕСТА, прослушанные отдельно (с подсказкой про «э-э»; крайние слова бывают неточными)']
    for a, b, g in heard:
        T.append(f'  {a:.2f}-{b:.2f}: ' + ' '.join((f'<<{w["t"]}>>' if FILL.match(norm(w['t'])) else w['t']) + f'[{w["s"]:.2f}]' for w in g))
    T += ['', 'ВРЕМЯ СЛОВА УТОЧНЕНО (рядом пауза или «э-э»)']
    T += [f'  {w["t"]}: было {w["bylo"][0]}-{w["bylo"][1]}, стало {w["s"]}-{w["do"]}' for w in ws if 'bylo' in w]
    T += ['', 'ГРОМКО, НО СЛОВ НЕТ и повторно не распознано']
    T += [f'  {a:.2f}-{b:.2f}  {near(ws, a, b)}' for a, b in neyasno]
    T += ['', 'ПОВТОРЫ ПОДРЯД (только дословные)']
    T += [f'  «{" ".join(w["t"] for w in p)}»: {p[0]["s"]:.2f}-{p[-1]["do"]:.2f} и {q[0]["s"]:.2f}-{q[-1]["do"]:.2f}' for p, q in povtory(ws)]
    save(R / 'slova.json', dict(video=str(f.resolve()), sha256=summa, info=i, slova=ws))
    (R / 'razbor.txt').write_text('\n'.join(T) + '\n', 'utf-8')
    print('\n'.join(T))


def cmd_plan(R):
    R = Path(R)
    S, P = load(R / 'slova.json'), load(R / 'plan.json')
    db, _ = level(pcm(R / 'zvuk.wav'))
    ws, dl, vnim = S['slova'], S['info']['dl'], []
    for n, (a, b) in P.get('vremya', {}).items():
        ws[int(n)].update(s=a, do=b)
    save(R / 'slova.json', S)
    V = sorted(P.get('vyrezat', []), key=lambda v: v['s'])
    for v, q in zip(V, V[1:]):
        if q['s'] < v['do']:
            vnim.append(f'вырезки {v["s"]} и {q["s"]} пересекаются')
    for v in V:
        a, b = v['tochno'] = [tihoe_mesto(db, v['s'], dl, HOP / SR), tihoe_mesto(db, v['do'], dl, HOP / SR)]
        if b <= a:
            raise Beda(f'вырезка {v["s"]}-{v["do"]} пустая')
        v['slova'] = ' '.join(w['t'] for w in ostalis(ws, [(a, b)]))
        vnim += [f'{a:.2f}-{b:.2f} задевает слово «{w["t"]}» ({w["s"]}-{w["do"]}): проверь' for w in zadevaet(ws, a, b)]
    K = ostavit([v['tochno'] for v in V], dl)
    if not K:
        raise Beda('по этому плану вырезается весь ролик')
    P.update(vyrezat=V, ostavit=K)
    P.pop('kuski', None)
    save(R / 'plan.json', P)
    print('| С | До | Что | Почему |\n|---|---|---|---|')
    for v in V:
        print(f'| {v["tochno"][0]:.1f} | {v["tochno"][1]:.1f} | {v["chto"]} | {v["pochemu"]} |')
    print(f'\nБыло {dl:.1f} с, станет примерно {sum(b - a for a, b in K):.1f} с.')
    for v in V:
        print(f'Вырезка {v["tochno"][0]:.2f}-{v["tochno"][1]:.2f}, пропадут слова: {v["slova"] or "никаких"}')
    print('Останется текст:', ' '.join(w['t'] for w in ostalis(ws, K)))
    for w in vnim:
        print('ВНИМАНИЕ:', w)


def original_cel(S):
    if not Path(S['video']).is_file():
        raise Beda(f'не нахожу съёмку {S["video"]}. Верни её на место')
    if sha(S['video']) != S['sha256']:
        raise Beda('съёмка изменилась после плана, начни с команды slova')


def narezat(R, S, P, kartinka, zvuk=True):
    """Нарезать по одному куску, чтобы хватало памяти. kartinka(начало куска в ролике, длина) -> фильтры."""
    fps, parts, pos = S['info']['fps'], [], 0.0
    for o in R.glob('kusok_*.mkv'):
        o.unlink()
    for n, (a, b) in enumerate(P['ostavit']):
        fr = max(1, round((b - a) * fps))
        d = fr / fps
        au = ['-map', '0:a:0', '-c:a', 'pcm_s16le', '-ac', 2, '-af',
              f'aresample=48000:async=1:first_pts=0,apad,atrim=0:{d:.5f},afade=t=in:d=0.01,afade=t=out:st={max(0, d - .01):.5f}:d=0.01']
        ff('-v', 'error', '-y', '-threads', 2, '-ss', f'{a:.3f}', '-i', S['video'], '-map', '0:v:0', *(au if zvuk else ['-an']),
           '-vf', f'fps={fps},' + kartinka(pos, d) + ',setsar=1,format=yuv420p,tpad=stop_mode=clone:stop_duration=1', '-frames:v', fr,
           '-c:v', 'libx264', '-preset', 'veryfast', '-crf', 14, '-threads', 2, R / f'kusok_{n:03}.mkv')
        parts.append(dict(iz=[a, b], v=round(pos, 4), dl=d))
        pos += d
        print(f'кусок {n + 1} из {len(P["ostavit"])}: {a:.2f}-{b:.2f}', flush=True)
    (R / 'spisok.txt').write_text(''.join(f"file 'kusok_{n:03}.mkv'\n" for n in range(len(parts))), 'utf-8')
    return parts


def lenta(R, f, a, b, n=8):
    K = Path(R) / 'kadry'
    K.mkdir(exist_ok=True)
    o, c = K / f'{Path(f).stem}_{a:.1f}-{b:.1f}.jpg', min(n, 4)
    ff('-v', 'error', '-y', '-threads', 2, '-ss', a, '-t', b - a, '-i', f, '-vf',
       f'fps={n / (b - a):.5f},scale=-2:480,tile={c}x{-(-n // c)}', '-frames:v', 1, o)
    print('Кадры:', o.as_posix())


def cmd_kadry(R, f, *otrezki):
    for q in otrezki:
        m = re.fullmatch(r'([\d.]+)-([\d.]+)', q)
        if not m or float(m.group(2)) <= float(m.group(1)):
            raise Beda(f'отрезок «{q}» не понял, нужно так: 5.0-8.5')
        lenta(R, f, float(m.group(1)), float(m.group(2)))


def cmd_rezat(R):
    R = Path(R)
    S, P = load(R / 'slova.json'), load(R / 'plan.json')
    original_cel(S)
    if 'ostavit' not in P:
        raise Beda('сначала команда plan')
    S['info'] = dict(S['info'], fps=30)
    P['kuski'] = narezat(R, S, P, lambda v, d: f'{svet(S["info"])}scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920')
    ff('-v', 'error', '-y', '-f', 'concat', '-safe', 0, '-i', 'spisok.txt', '-c:v', 'copy', '-c:a', 'pcm_s16le', 'chisto.mkv', cwd=R)
    for o in R.glob('kusok_*.mkv'):
        o.unlink()
    K = R / 'video'
    shutil.rmtree(K, ignore_errors=True)
    K.mkdir()
    ff('-v', 'error', '-y', '-i', R / 'chisto.mkv', '-map', '0:v:0', '-q:v', 3, K / '%06d.jpg', '-map', '0:a:0', '-ar', 48000, R / 'golos.wav')
    (R / 'chisto.mkv').unlink()
    ws, dl = slova_rolika(S['slova'], P), sum(p['dl'] for p in P['kuski'])
    save(R / 'vremya.json', dict(slova=[[w['t'], round(w['s'], 3), round(w['do'], 3)] for w in ws], dlina=round(dl, 3), kadrov=len(list(K.iterdir()))))
    save(R / 'plan.json', P)
    print(f'Готово: {dl:.1f} с. Слова в новом времени (номер, секунда, слово):')
    print('  '.join(f'{n}:{w["s"]:.1f} {w["t"]}' for n, w in enumerate(ws)))


KOMANDY = dict(slova=cmd_slova, kadry=cmd_kadry, plan=cmd_plan, rezat=cmd_rezat)

if __name__ == '__main__':
    zapusk(KOMANDY, __doc__)
