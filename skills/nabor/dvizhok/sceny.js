// Библиотека из 12 сцен. Поле сцены: x от -4 до 4, y от -4.4 до 4.4 (единица = 100 точек кадра). S это помощник из dvizhok.js.
// S.t(na, i, n) время события: слово из речи или, если слова нет, ровный шаг. S.sob(t, имя, крупное?) записать событие для проверки.
const arr = x => Array.isArray(x) ? x : x ? [x] : [];
const punkt = q => typeof q === 'string' ? { predmet: q } : q;
const POV = { pov: .35 };

export const SCENY = {
  // Хук: предмет падает в кадр сразу, вокруг выскакивает остальное
  vopros(S, d) {
    const h = S.predmet(d.predmet, { x: 0, y: -.5, r: 5.4 }).poyav(S.pervaya ? -.16 : .04, 'verh', .3); S.sob(.06, 'предмет', 1); S.kolco(0, -.5, .3, 6.4);
    const v = arr(d.vokrug ?? ['vopros', 'vopros']).map(punkt), mesta = [[-3.1, 2.7], [3.1, 2.9], [3.2, -3], [-3.2, -2.9], [0, 3.6]];
    v.slice(0, 5).forEach((q, i) => { const t = S.t(q.na, i, v.length, .35); S.predmet(q.predmet, { x: mesta[i][0], y: mesta[i][1], r: q.r ?? 1.9, rz: i % 2 ? -.2 : .2 }).poyav(t, 'centr'); S.sob(t, q.predmet); h.udar(t, .1); });
    if (d.tekst) { const t = S.t(d.na, 1, 2); S.tekst(d.tekst, { x: 0, y: -4, klass: 'karta yark' }).poyav(t, 'udar'); S.sob(t, 'плашка', 1); h.udar(t, .12); }
    h.krutit(S.t(d.na, 1, 2) + .2, 6.283, .8);
  },
  // Хук: из коробки веером вылетает всё сразу
  veer(S, d) {
    const k = S.predmet(d.iz || 'korobka', { x: 0, y: -3.1, r: 3 }).poyav(S.pervaya ? -.16 : .03, 'verh', .28); S.sob(.05, 'коробка', 1);
    const v = arr(d.chto).map(punkt).slice(0, 7), n = v.length;
    v.forEach((q, i) => { const t = q.na ? S.t(q.na, i, n) : .32 + i * .13, a = n > 1 ? (i / (n - 1) - .5) : 0;
      S.predmet(q.predmet, { x: a * 6.6, y: 1.9 - Math.abs(a) * 3 + (i % 2 ? .9 : 0), r: n > 5 ? 2 : 2.4, rz: -a * .5 }).poyav(t, [0, -2.4]); S.sob(t, q.predmet, 1); k.udar(t, .16); });
    if (d.tekst) { const t = S.t(d.na, 2, 3); S.tekst(d.tekst, { x: 0, y: -1.1, klass: 'karta yark' }).poyav(t, 'udar'); S.sob(t, 'плашка', 1); }
  },
  // Один предмет крупно, к нему по словам прилетают бирки
  predmet(S, d) {
    const b = arr(d.birki).slice(0, 4), h = S.predmet(d.predmet, { x: 0, y: b.length ? -.2 : -.3, r: d.r ?? 5 }).poyav(.05, 'pravo', .34); S.sob(.08, 'предмет', 1); h.krutit(.1, 6.283, 1);
    const m = [[-1.6, 3.6], [1.5, -3.1], [-1.6, -4.1], [1.7, 2.7]];
    b.forEach((q, i) => { const t = S.t(q.na, i, b.length, .3); S.tekst(q.tekst, { x: m[i][0], y: m[i][1], klass: 'karta' + (q.yarko ? ' yark' : ''), rz: i % 2 ? .035 : -.04 }).poyav(t, i % 2 ? 'pravo' : 'levo'); S.sob(t, q.tekst, 1); h.udar(t, .13); h.krutit(t, i % 2 ? -.7 : .7, .5); });
    if (!b.length) { const t = S.dl * .5; h.krutit(t, 6.283, .8); S.sob(t, 'поворот'); }
  },
  // Дорога от входа до цели: кто-то идёт, по пути выскакивают остановки
  put(S, d) {
    const T = [[-2.9, -3.6], [2.5, -2.9], [2.5, -1.1], [-2.4, -.3], [-2.4, 1.5], [.9, 2.3]], o = arr(d.ostanovki).map(punkt).slice(0, 4);
    const doroga = S.doroga(T, .06, .5); S.sob(.06, 'дорога', 1);
    const cel = S.predmet(d.kuda, { x: 2.75, y: 2.7, r: d.r ?? 2.3 }).poyav(.22, 'verh'); S.sob(.25, 'цель', 1);
    const f = S.t(d.na, 1, 1) || S.dl - .5, konec = Math.min(Math.max(f, 1.2), S.dl - .25), nach = .45, dt = konec - nach;
    const kto = S.predmet(d.kto || 'chelovek', { x: T[0][0], y: T[0][1] + .7, r: 1.65, z: 2 }).poyav(.12, 'levo'); S.sob(.15, 'герой');
    o.forEach((q, i) => { const u = (i + .7) / (o.length + .3) * .86, t = q.na ? S.t(q.na, i, o.length) : nach + dt * u, p = doroga.tochka(u);
      const s = S.predmet(q.predmet, { x: p[0] + (p[0] > 0 ? -.2 : .2), y: p[1] + 1.05, r: q.r ?? 1.5 }).poyav(t, 'niz'); S.sob(t, q.predmet, 1); kto.udar(t, .16);
      if (q.tekst) S.tekst(q.tekst, { x: p[0] + (p[0] > 0 ? -.5 : .5), y: p[1] - .35, klass: 'karta', m: .72 }).poyav(t + .08, 'udar'); });
    kto.fn((s, t) => { const u = S.plavno((t - nach) / dt), p = doroga.tochka(u * .985), q = doroga.tochka(Math.min(1, u * .985 + .01)); s.x = p[0]; s.y = p[1] + .7 + (u > 0 && u < 1 ? Math.abs(Math.sin(t * 9)) * .16 : 0); s.ry = q[0] > p[0] + .001 ? .7 : q[0] < p[0] - .001 ? -.7 : 0; });
    cel.udar(konec, .3); S.sob(konec, 'дошёл', 1); S.kolco(2.75, 2.7, konec, 3);
    if (d.tekst) S.tekst(d.tekst, { x: 1.4, y: .95, klass: 'karta yark' }).poyav(konec, 'udar');
  },
  // Двое рядом, один побеждает
  sravnenie(S, d) {
    const A = [['levo', -2.05], ['pravo', 2.05]].map(([k, x], i) => { const q = punkt(d[k]), t = S.t(q.na, i, 2, .06); S.tumba(x, -2.6, 3.4, .55).poyav(.04 + i * .08, 'niz');
      const p = S.predmet(q.predmet, { x, y: -.7, z: 1, r: q.r ?? 3.2 }).poyav(t, 'verh'); S.sob(t, q.predmet, 1); S.tekst(q.tekst || '', { x, y: 2.3, klass: 'karta', m: .92 }).poyav(t + .1, 'udar'); return p; });
    S.sob(.05, 'подставки');
    if (d.pobeda) { const t = S.t(d.na, 2, 2), w = d.pobeda === 'levo' ? 0 : 1, x = [-2.05, 2.05];
      A[w].k(t, .4, { y: -.2, s: 1.25 }).krutit(t, 6.283, .8); A[1 - w].k(t, .4, { s: .74, y: -1.05 }); S.predmet('galochka', { x: x[w] + 1.1, y: 1.25, r: 1.3, z: 3 }).poyav(t + .1, 'udar'); S.predmet('krest', { x: x[1 - w], y: -.95, r: 1.5, z: 4 }).poyav(t + .22, 'udar'); S.sob(t, 'победа', 1); S.kolco(x[w], -.3, t, 4.6); }
  },
  // Число крутится до нужного, рядом растёт гора предметов
  schet(S, d) {
    const t = S.t(d.na, 0, 1, .15), v = +d.do, z = Number.isInteger(v) ? 0 : (String(v).split('.')[1] || '').length, dl = .75;
    const n = S.tekst('', { x: 0, y: 2.7, klass: 'chislo', yarkiy: 1 }).poyav(Math.max(.03, t - .3), 'niz'); S.sob(Math.max(.05, t - .3), 'счётчик', 1);
    n.html(q => (d.do_chisla ? d.do_chisla : '') + (+(v * S.vyhod((q - t) / dl)).toFixed(z)).toLocaleString('ru-RU', { minimumFractionDigits: z }) + (d.ed ? `<span class="ed"> ${d.ed}</span>` : '')); n.udar(t + dl, .2); S.sob(t + dl, 'число', 1); S.kolco(0, 2.6, t + dl, 6);
    const k = Math.min(d.kolvo ?? 12, 15), r = 1.5;
    for (let i = 0; i < k; i++) { const e = Math.floor(i / 5), x = (i % 5 - 2) * 1.55 + (e % 2 ? .2 : 0), tt = t + i / k * dl * 1.3; S.predmet(d.predmet || 'moneta', { x, y: -3.5 + e * 1.55, r, z: -e * .3 }).poyav(tt, 'verh', .3); if (i % 3 === 0) S.sob(tt, 'растёт'); }
    if (d.tekst) { const q = S.t(d.na_tekst, 1, 1) || t + dl + .3; S.tekst(d.tekst, { x: 0, y: 1.05, klass: 'karta yark' }).poyav(q, 'udar'); S.sob(q, 'подпись', 1); }
  },
  // Перечисление: предмет появляется ровно на своём слове
  ryad(S, d) {
    const v = arr(d.chto).map(punkt).slice(0, 6), n = v.length, st = n <= 3 ? 1 : 2, r = n <= 3 ? 2.6 : n <= 4 ? 3 : 2.2, rows = Math.ceil(n / st), sh = n <= 3 ? 3 : n <= 4 ? 4.2 : 3;
    v.forEach((q, i) => { const e = Math.floor(i / st), k = i % st, odin = st === 1, posl = st === 2 && n % 2 && i === n - 1, x = odin ? -1.9 : posl ? 0 : k ? 2 : -2, y = (rows - 1) / 2 * sh - e * sh + (odin ? 0 : n <= 4 ? .45 : .35), t = S.t(q.na, i, n, .05);
      const p = S.predmet(q.predmet, { x, y, r: q.r ?? r }).poyav(t, i % 2 ? 'pravo' : 'levo'); p.krutit(t, 6.283, .7); S.sob(t, q.predmet, 1); if (q.tekst) S.tekst(q.tekst, { x: odin ? 1.7 : x, y: odin ? y : y - (n <= 4 ? 1.85 : 1.4), klass: 'karta', m: odin ? 1 : .78 }).poyav(t + .07, odin ? 'pravo' : 'udar'); S.vse('udar', t, .07, p); });
  },
  // Как все думают → перечёркнуто → как на самом деле
  mif(S, d) {
    const t0 = S.t(d.na_mif, 0, 2, .05), t1 = S.t(d.na_pravda, 1, 2);
    const a = S.tekst(d.mif, { x: 0, y: 3.2, klass: 'karta mn', w: 780, m: 1.05 }).poyav(t0, 'verh'); S.sob(t0, 'миф', 1);
    const p = d.predmet && S.predmet(d.predmet, { x: 0, y: -.1, r: 3.8 }).poyav(d.na_predmet ? S.t(d.na_predmet) : t0 + .2, 'niz'); if (p) S.sob(d.na_predmet ? S.t(d.na_predmet) : t0 + .2, d.predmet, 1);
    a.cherta(t1 - .16, .22); a.k(t1, .3, { s: .86 }); S.sob(t1 - .16, 'зачёркнуто', 1); if (p) p.krutit(t1, 6.283, .7);
    S.predmet('krest', { x: 3.1, y: 2.3, r: 1.5, z: 3 }).poyav(t1 - .05, 'udar');
    S.tekst(d.pravda, { x: 0, y: -3.2, klass: 'karta mn yark', w: 780, m: 1.05 }).poyav(t1 + .08, 'niz'); S.sob(t1 + .08, 'правда', 1); S.kolco(0, -3.2, t1 + .1, 6);
  },
  // Список с галочками
  shagi(S, d) {
    const v = arr(d.punkty).map(q => typeof q === 'string' ? { tekst: q } : q).slice(0, 4), n = v.length, p = d.predmet && S.predmet(d.predmet, { x: 0, y: 2.7, r: 3.2 }).poyav(.05, 'verh'); S.sob(.05, 'список', 1);
    v.forEach((q, i) => { const t = S.t(q.na, i, n, .05), y = p ? .1 - i * 1.42 : (n - 1) * .85 - i * 1.7, a = S.tekst(`<span class="gal">${i + 1}</span><span>${S.chisto(q.tekst)}</span>`, { x: 0, y, klass: 'karta punkt', gotovo: 1 }).poyav(t, i % 2 ? 'pravo' : 'levo'); S.sob(t, q.tekst, 1); a.udar(t + .3, .05); if (p) p.udar(t, .2).krutit(t, i % 2 ? -.7 : .7, .4); });
  },
  // Переписка
  chat(S, d) {
    const v = arr(d.soobshcheniya).slice(0, 5), n = v.length; S.sob(.05, 'переписка');
    const p = d.predmet && S.predmet(d.predmet, { x: 0, y: -3.3, r: 2.1 }).poyav(.05, 'niz');
    v.forEach((q, i) => { const t = S.t(q.na, i, n, .06), ya = q.kto === 'ya'; S.tekst(q.tekst, { x: ya ? .7 : -.7, y: 3.6 - i * 1.65, klass: 'karta mn' + (ya ? ' yark' : ''), w: 640 }).poyav(t, ya ? 'pravo' : 'levo'); S.sob(t, 'сообщение', 1); if (p) p.udar(t, .2); });
  },
  // Предмет раздвигается на части, видно, что внутри
  razbor(S, d) {
    const h = S.predmet(d.predmet, { x: -.9, y: -.1, r: 4.2 }).poyav(.05, 'verh'); S.sob(.07, 'предмет', 1); const t0 = Math.max(.6, S.t(d.na, 0, 3)); h.razobrat(t0, d.razmah ?? .75); S.sob(t0, 'разобрался', 1); h.krutit(t0, 6.283, 1.4);
    const v = arr(d.chasti).slice(0, 4), n = v.length; v.forEach((q, i) => { const t = S.t(q.na, i + 1, n + 1); S.tekst(q.tekst, { x: 1.9, y: 3 - i * (6 / Math.max(1, n - 1)), klass: 'karta' + (q.yarko ? ' yark' : ''), m: .9 }).poyav(t, 'pravo'); S.sob(t, q.tekst, 1); h.udar(t, .1); });
  },
  // Концовка: слово печатается в комментарии, вылетает подарок
  final(S, d) {
    const t = S.t(d.na || d.slovo, 0, 2, .12), sl = d.slovo ? String(d.slovo) : '', g = S.predmet(d.predmet || 'podarok', { x: 0, y: sl ? -1.9 : -1, r: sl ? 4 : 5.4 });
    S.sob(.05, 'концовка', 1);
    if (sl) { const k = S.tekst('', { x: 0, y: 3, klass: 'karta pole' }).poyav(.03, 'verh'); k.html(q => { const n = Math.max(0, Math.min(sl.length, Math.floor((q - t) / .06))); return `<span class="gal" style="width:70px;height:70px"></span><span>${n ? S.chisto(sl.slice(0, n)) : '<span style="opacity:.4">Комментарий…</span>'}${(q * 2 % 1) < .5 ? '|' : ''}</span>`; }); S.sob(t, 'слово', 1); k.udar(t + sl.length * .06, .12); }
    const tp = Math.min(sl ? t + sl.length * .06 + .1 : .1, S.dl - .4); g.poyav(tp, 'udar'); g.krutit(tp, 6.283, .9); S.sob(tp, 'подарок', 1); S.kolco(0, sl ? -1.9 : -1, tp + .1, 7); S.konfetti(0, sl ? -1.9 : -1, tp + .1);
    if (d.tekst) { const q = Math.min(S.t(d.na_tekst, 1, 2), S.dl - .7); S.tekst(d.tekst, { x: 0, y: sl ? 1.15 : 3.1, klass: 'karta yark' }).poyav(q, 'udar'); S.sob(q, 'подпись', 1); }
    g.udar(tp + .9, .18); 
  },
  // Только человек в кадре, для вида «голова»
  lico(S, d) { S.sob(.02, 'лицо', 1); arr(d.plashki).slice(0, 3).forEach((q, i, v) => { const t = S.t(q.na, i, v.length); S.tekst(q.tekst, { x: q.x ?? 0, y: 4.9 - i * 1.4, klass: 'karta yark' }).poyav(t, i % 2 ? 'pravo' : 'levo'); S.sob(t, q.tekst, 1); }); },
};
