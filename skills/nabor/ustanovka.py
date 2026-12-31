#!/usr/bin/env python3
"""Программы для «Набора».
  ustanovka.py                    показать, что готово (ничего не меняет)
  ustanovka.py --postavit         для роликов из одной строки: озвучка, рисование сцен, сборка видео
  ustanovka.py --postavit --rech  ещё и распознавание речи, чтобы монтировать свою съёмку"""
import os, subprocess, sys, tempfile, urllib.request
from pathlib import Path
from osnova import DOM, PY, VENV, Beda, russkiy_vyvod

OSNOVA = ['playwright', 'edge-tts>=7.2', 'imageio-ffmpeg', 'numpy', 'pillow']
RECH = ['faster-whisper', 'av<19']               # с av 19 faster-whisper падает
SREDA = dict(os.environ, PLAYWRIGHT_BROWSERS_PATH=str(DOM / 'brauzer'))
P_OSNOVA = '''
import sys; sys.path.insert(0, sys.argv[1])
import edge_tts, numpy, PIL
from nabor import brauzer
from osnova import ffmpeg
ffmpeg()
with brauzer() as b: b.new_page().close()
'''
P_RECH = '''
import sys; sys.path.insert(0, sys.argv[1])
import av, faster_whisper
from faster_whisper.utils import download_model
from montazh import MODEL, SVOYA
assert int(av.__version__.split('.')[0]) < 19
if not (SVOYA / 'model.bin').exists():
    try:
        download_model(MODEL, local_files_only=sys.argv[2] == '0')
    except Exception:                            # склад моделей ограничил запросы: берём файлы напрямую
        if sys.argv[2] == '0': raise
        import certifi, shutil, ssl, urllib.request
        SVOYA.mkdir(parents=True, exist_ok=True)
        for f in ('config.json', 'tokenizer.json', 'vocabulary.txt', 'model.bin'):
            u = f'https://huggingface.co/Systran/faster-whisper-{MODEL}/resolve/main/{f}'
            with urllib.request.urlopen(u, timeout=60, context=ssl.create_default_context(cafile=certifi.where())) as r, open(SVOYA / 'kusok', 'wb') as o:
                shutil.copyfileobj(r, o)
            if r.length: raise OSError('файл модели речи скачался не до конца, повтори установку')
            (SVOYA / 'kusok').replace(SVOYA / f)
'''


def proba(kod, stavim=False):
    if not PY.exists():
        return False, 'нет своей папки с программами'
    r = subprocess.run([str(PY), '-X', 'utf8', '-c', 'import sys\n' + kod, str(Path(__file__).resolve().parent), str(int(stavim))], capture_output=True, encoding='utf-8', errors='replace', env=SREDA)
    return r.returncode == 0, r.stderr[-900:]


def shag(imya, *a):
    print(imya, flush=True)
    r = subprocess.run([str(x) for x in a], capture_output=True, encoding='utf-8', errors='replace', env=SREDA)
    if r.returncode:
        raise Beda(f'не получилось: {imya}\n{(r.stdout + r.stderr)[-1200:]}')


def pip(*b):
    shag('Ставлю: ' + ', '.join(x.split('>')[0].split('<')[0] for x in b), PY, '-m', 'pip', 'install', '-q', '--disable-pip-version-check', '--no-cache-dir', *b)


def sozdat_python():
    DOM.mkdir(parents=True, exist_ok=True)
    try:
        shag('Готовлю место для программ', sys.executable, '-m', 'venv', '--clear', VENV)
    except Beda:                                 # на Linux часто нет ensurepip
        shag('Готовлю место, второй способ', sys.executable, '-m', 'venv', '--clear', '--without-pip', VENV)
        with tempfile.TemporaryDirectory() as d:
            g = Path(d) / 'get-pip.py'
            urllib.request.urlretrieve('https://bootstrap.pypa.io/get-pip.py', g)
            shag('Ставлю pip', PY, g)


def main():
    russkiy_vyvod()
    if sys.version_info < (3, 9):
        raise Beda('нужен Python 3.9 или новее: https://www.python.org/downloads/')
    stavit, rech = '--postavit' in sys.argv, '--rech' in sys.argv
    ok, _ = proba(P_OSNOVA)
    if stavit and not ok:
        if not PY.exists():
            sozdat_python()
        pip(*OSNOVA)
        ok, t = proba(P_OSNOVA)                  # вдруг на компьютере уже есть Chrome или Edge
        if not ok:
            shag('Скачиваю программу, которая рисует кадры', PY, '-m', 'playwright', 'install', '--only-shell', 'chromium')
            ok, t = proba(P_OSNOVA)
        if not ok and 'shared libraries' in t:   # чистый Linux: браузеру нужны системные библиотеки
            raise Beda(f'проверка не прошла: Linux не хватает системных библиотек. Выполни команду и повтори установку:\nsudo {PY} -m playwright install-deps chromium-headless-shell')
        if not ok:
            raise Beda('проверка не прошла\n' + t)
    okr, _ = proba(P_RECH)
    if stavit and rech and not okr:
        pip(*RECH)
        print('Скачиваю модель речи', flush=True)
        okr, t = proba(P_RECH, True)
        if not okr:
            raise Beda('ролики из одной строки уже работают, а распознавание речи не поставилось. Повтори эту же команду через несколько минут\n' + t)
    print('Ролик из одной строки:', 'ГОТОВО' if ok else 'НЕ ХВАТАЕТ ПРОГРАММ, поставить: ustanovka.py --postavit')
    print('Монтаж своей съёмки:', 'ГОТОВО' if okr and ok else 'НЕ ХВАТАЕТ ПРОГРАММ, поставить: ustanovka.py --postavit --rech')


if __name__ == '__main__':
    try:
        main()
    except (Beda, OSError) as e:
        sys.exit(f'ОШИБКА: {e}')
