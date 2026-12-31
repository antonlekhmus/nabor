"""Логика монтажа без видео и нейросетей: вырезы, фразы, субтитры. Нужен только Python."""
import re

FILL = re.compile(r'^(э+|м+|а{2,}|эм+|э+м+|гм+|хм+)$')
KONEC = re.compile(r'[.!?…]$')


def norm(t):
    return re.sub(r'[^а-яa-z0-9]', '', t.lower().replace('ё', 'е'))


def dolgoe(w):
    """Слово звучит подозрительно долго: внутри может быть «э-э» или пауза."""
    return w['do'] - w['s'] > .45 + .09 * len(w['t'])


def seredina(w):
    return (w['s'] + w['do']) / 2


def podognat(slova, tiho):
    """Распознавание часто начинает слово ещё в тишине. Сдвинуть края слов туда, где есть звук."""
    for w in slova:
        for a, b in tiho:
            if a < w['s'] < b < w['do']:
                w['s'] = round(b, 2)
            if w['s'] < a < w['do'] <= b:
                w['do'] = round(a, 2)
    return slova


def ostavit(vyrezy, dlina):
    """Куски записи, которые останутся после вырезов."""
    out, p = [], 0.0
    for a, b in sorted(vyrezy):
        if a - p > .1:
            out.append((p, a))
        p = max(p, b)
    if dlina - p > .1:
        out.append((p, dlina))
    return out


def ostalis(slova, kuski):
    return [w for w in slova if any(a <= seredina(w) < b for a, b in kuski)]


def zadevaet(slova, a, b):
    """Слова, которые вырез a–b разрезает посередине."""
    return [w for w in slova if .06 < min(b, w['do']) - max(a, w['s']) < (w['do'] - w['s']) - .06]


def tihoe_mesto(db, t, dlina, shag=.02):
    """Сдвинуть рез не дальше 0,1 с туда, где тише всего. db: громкость каждые shag секунд."""
    if t <= .05:
        return 0.0
    if t >= dlina - .05:
        return dlina
    a = max(0, int((t - .1) / shag))
    seg = [float(x) for x in db[a:int((t + .1) / shag) + 1]]
    if not seg:
        return t
    cena = []
    for i in range(len(seg)):
        okno = seg[max(0, i - 1):i + 2]
        cena.append(sum(okno) / len(okno) + abs(i - len(seg) / 2) * .3)
    return round((a + cena.index(min(cena)) + .5) * shag, 3)


def povtory(slova):
    """Дословные повторы рядом: пары (первый раз, второй раз), каждая из двух списков слов."""
    k, out = [norm(w['t']) for w in slova], []
    for n in range(len(k)):
        for m in range(n + 1, min(n + 13, len(k))):
            if not k[n] or k[n] != k[m] or (n and k[n - 1] == k[m - 1]):
                continue
            d = 1
            while m + d < len(k) and n + d < m and k[n + d] == k[m + d]:
                d += 1
            if d > 1 or m == n + 1:
                out.append((slova[n:n + d], slova[m:m + d]))
    return out


def slova_rolika(slova, plan):
    """Слова со временем в готовом ролике и с исправлениями из плана."""
    fix = {int(a): b for a, b in plan.get('ispravit', {}).items()}
    out = []
    for w in slova:
        for p in plan['kuski']:
            a, b = p['iz']
            if a <= seredina(w) < b:
                s = p['v'] + max(0, w['s'] - a)
                e = p['v'] + min(p['dl'], w['do'] - a)
                t = fix.get(w['n'], w['t'])
                if t:
                    out.append(dict(n=w['n'], t=t, s=s, do=max(e, s + .05)))
                elif out:
                    out[-1]['do'] = max(out[-1]['do'], e)
                break
    return out
