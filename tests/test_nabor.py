"""Быстрые тесты без браузера и интернета. Запуск: python3 -m unittest discover -s tests"""
import json, re, sys, tempfile, unittest
from pathlib import Path

NAVYK = Path(__file__).resolve().parents[1] / 'skills' / 'nabor'
sys.path.insert(0, str(NAVYK))
import logika as L
import nabor as N
from osnova import Beda


def scena(n, vid, a, b, t, net=()):
    return dict(n=n, vid=vid, a=a, b=b, sob=[dict(t=x, imya='x', krup=True) for x in t], net_slov=list(net))


W = [[w, i * .4, i * .4 + .35] for i, w in enumerate('почему молоко стоит в самом конце магазина а не у входа'.split())]


def ocenka(sc, dl=4.5, vidno=(), dvizh=()):
    return {i: (ok, t) for i, ok, t in N.razobrat(sc, dl, list(vidno), list(dvizh), W, False)}


class Slova(unittest.TestCase):
    def test_vse_sovpalo(self):
        self.assertEqual(N.sovmestit(['Раз,', 'два'], [['раз', 0, .3], ['два', .4, .8]], 1), [['Раз,', 0, .3], ['два', .4, .8]])

    def test_nerasslyshannoe_slovo_poluchaet_vremya(self):
        r = N.sovmestit(['раз', 'два', 'три'], [['раз', 0, .3], ['три', .9, 1.2]], 1.2)
        self.assertEqual(r[1], ['два', .3, .9])

    def test_proiznoshenie_menyaet_tolko_golos(self):
        e, v = N.tekst_rolika(dict(sceny=[dict(rech='Снимаю рилс, и всё.')], chitat={'рилс': 'рилз'}))
        self.assertEqual((e, v[1]), ('Снимаю рилс, и всё.', 'рилз,'))

    def test_pustaya_rech(self):
        with self.assertRaises(Beda):
            N.tekst_rolika(dict(sceny=[dict(rech=' ')]))


class Ocenka(unittest.TestCase):
    def test_horoshiy_rolik(self):
        r = ocenka([scena(1, 'vopros', 0, 2.2, [.05, .6, 1.4]), scena(2, 'ryad', 2.2, 4.5, [2.3, 3, 3.6])])
        self.assertTrue(all(ok for ok, _ in r.values()), r)
        self.assertEqual(len(r), 8)

    def test_pustoe_mesto(self):
        r = ocenka([scena(1, 'vopros', 0, 2.2, [.05, .3]), scena(2, 'ryad', 2.2, 4.5, [3.5])])
        self.assertFalse(r['Темп'][0])
        self.assertIn('0.3-3.5', r['Темп'][1][0])

    def test_slova_net_v_rechi(self):
        self.assertFalse(ocenka([scena(1, 'vopros', 0, 4.5, [.1, 1, 2, 3], ['сыр'])])['Попадание в слово'][0])

    def test_kray_i_nalozhenie(self):
        a = dict(tip='субтитр', imya='слово', x=90, y=300, w=500, h=80)
        r = ocenka([scena(1, 'vopros', 0, 4.5, [.1, 1, 2, 3])], vidno=[(1, [a, dict(tip='предмет', imya='кот', x=300, y=340, w=300, h=300), dict(tip='текст', imya='край', x=800, y=900, w=300, h=80, f=50)])])
        self.assertFalse(r['Границы Инстаграма'][0])
        self.assertFalse(r['Текст читается'][0])

    def test_kartinka_stoit(self):
        self.assertFalse(ocenka([scena(1, 'vopros', 0, 4.5, [.1, 1, 2, 3])], dvizh=[(i / 6, 0 if 6 < i < 14 else 2) for i in range(27)])['Картинка живая'][0])


class Fayly(unittest.TestCase):
    def test_golova_sceny_podryad(self):
        with tempfile.TemporaryDirectory() as d:
            R = Path(d)
            (R / 'vremya.json').write_text(json.dumps(dict(slova=W, dlina=4.5, kadrov=135)), 'utf-8')
            for ot, ok in (([0, 5], True), ([1, 5], False)):
                (R / 'rolik.json').write_text(json.dumps(dict(stil='golova', sceny=[dict(vid='lico', slova=ot), dict(vid='ryad', slova=[6, 10])])), 'utf-8')
                if ok:
                    self.assertEqual(N.zagruzit(R)[1]['sceny'][1]['nachalo'], W[6][1])
                else:
                    self.assertRaises(Beda, N.zagruzit, R)

    def test_instrukciya_sovpadaet_s_dvizhkom(self):
        doc = (NAVYK / 'sceny.md').read_text('utf-8')
        js = (NAVYK / 'dvizhok/sceny.js').read_text('utf-8')
        sceny = set(re.findall(r'^  (\w+)\(S, d\)', js, re.M))
        self.assertEqual(len(sceny - {'lico'}), 12)
        for s in sceny:
            self.assertIn(f'`{s}`', doc)
        pr = (NAVYK / 'dvizhok/predmety.js').read_text('utf-8').split('export const PREDMETY')[1]
        spisok = doc.split('## Готовые предметы')[1].split('## Свой предмет')[0]
        for imya in ' '.join(re.findall('`([^`]+)`', spisok)).split():
            self.assertRegex(pr, rf'\b{imya}: ')

    def test_vyrezka(self):
        self.assertEqual(L.ostavit([(5, 6), (2, 3)], 10), [(0, 2), (3, 5), (6, 10)])


if __name__ == '__main__':
    unittest.main()
