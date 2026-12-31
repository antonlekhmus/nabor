// Движок: по времени t рисует один и тот же кадр сколько угодно раз. Запускает его nabor.py.
import * as T from './three.module.min.js';
import { RoomEnvironment } from './RoomEnvironment.js';
import { VIDY, cveta, naCvete, temnyy, material, sobrat, ten, obshchee } from './stili.js';
import { PREDMETY } from './predmety.js';
import { SCENY } from './sceny.js';

const $ = s => document.querySelector(s), FPS = 30, CX = 495, CY = 940;            // центр сцены в точках кадра
const kl = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), plavno = p => { p = kl(p); return p * p * (3 - 2 * p); }, vyhod = p => 1 - (1 - kl(p)) ** 3;
const zabeg = p => { p = kl(p); const c = 1.9; return 1 + (c + 1) * (p - 1) ** 3 + c * (p - 1) ** 2; };
const zvon = x => x < 0 ? 0 : Math.exp(-6.5 * x) * Math.sin(20 * x);
const norm = s => String(s).toLowerCase().replace(/ё/g, 'е').replace(/[^а-яa-z0-9]/g, '');
const chisto = s => String(s).replace(/[&<>]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' }[c]));
let D, V, cv, vid, R, mir, kam, STs, dekor, FR, sost = [];

async function nachalo() {
  D = await (await fetch('/rolik.json')).json();
  vid = D.stil || 'pechat'; if (!VIDY[vid]) throw Error(`нет вида «${vid}», есть: ${Object.keys(VIDY).join(', ')}`);
  V = VIDY[vid]; cv = cveta(vid, D.cveta);
  const e = document.documentElement.style, K = $('#kadr'); K.className = V.klass + (vid === 'golova' ? ' golova' : '');
  for (const [a, b] of Object.entries({ '--shrift': V.shrift, '--ves': V.ves, '--sub': V.sub + 'px', '--ugol': V.ugol + 'px', '--glavnyy': cv.g, '--naglavnom': naCvete(cv.g), '--bumaga': cv.b, '--chern2': naCvete(cv.b) })) e.setProperty(a, b);
  await Promise.all(['Onest', 'Unbounded', 'Rubik'].map(f => document.fonts.load(`800 40px ${f}`, 'Аб12'))); await document.fonts.load('italic 700 40px Playfair', 'Аб12');
  const dpr = window.devicePixelRatio || 1;
  R = new T.WebGLRenderer({ canvas: $('#mir'), alpha: true, antialias: true, preserveDrawingBuffer: true }); R.setPixelRatio(dpr); R.setSize(1080, 1920, false); obshchee.tochka.value = dpr;
  mir = new T.Scene(); kam = new T.PerspectiveCamera(30, 1080 / 1920, 1, 120); kam.position.z = 9.6 / Math.tan(Math.PI / 12);
  if (vid === '3d' || vid === 'igrushki') {
    mir.environment = new T.PMREMGenerator(R).fromScene(new RoomEnvironment(), .04).texture; mir.environmentIntensity = vid === '3d' ? .45 : .55;
    const s = new T.DirectionalLight('#fff', vid === '3d' ? 2.2 : 2); s.position.set(-6, 14, 16); s.castShadow = true; s.shadow.mapSize.set(1024, 1024); Object.assign(s.shadow.camera, { left: -9, right: 9, top: 11, bottom: -11, far: 60 }); s.shadow.bias = -.0006; s.shadow.normalBias = .04; mir.add(s);
    R.shadowMap.enabled = true; R.shadowMap.type = T.PCFSoftShadowMap; R.toneMapping = T.NeutralToneMapping; R.toneMappingExposure = vid === '3d' ? .95 : .92;
    if (vid === '3d') { const a = new T.PointLight(cv.g, 420, 60); a.position.set(9, 4, -4); const b = new T.PointLight(cv['3'], 420, 60); b.position.set(-9, -2, -4); mir.add(a, b); }
  }
  dekor = sdelatDekor(); if (dekor) mir.add(dekor);
  D.sceny.forEach((s, i) => { s.a = i ? s.nachalo - .1 : 0; s.b = i + 1 < D.sceny.length ? D.sceny[i + 1].nachalo - .1 : D.dlina; });
  D.sceny.forEach(s => { s.fonCvet = s.fon === 'temnyy' ? cv.temno : s.fon === 'yarkiy' ? cv.g : s.fon === 'vtoroy' ? cv['2'] : s.fon && s.fon[0] === '#' ? s.fon : cv.fon; });
  STs = D.sceny.map(stroit); FR = sdelatSubtitry();
  if (vid === 'golova') $('#video').style.display = 'block';
  return { dlina: D.dlina, kadrov: Math.round(D.dlina * FPS) };
}

function sdelatDekor() {
  const g = new T.Group();
  if (vid === 'igrushki') {                    // внутри коробки с игрушками: стенка, пол и кубики по краям
    const st = new T.Mesh(new T.PlaneGeometry(60, 60), new T.MeshStandardMaterial({ roughness: .9 })); st.position.z = -7; st.receiveShadow = true; g.add(st); g.userData.stena = st;
    const pol = new T.Mesh(new T.BoxGeometry(40, 1, 22), material(vid, '#E9B777')); pol.position.set(0, -7.6, 0); pol.receiveShadow = true; g.add(pol);
    [['korobka', 'g', -4.2, -6, 1, 2.1, .3], ['shar', '2', -1.9, -6.2, 2, 1.7, 0], ['korobka', '3', .2, -6.2, .6, 1.7, -.4], ['konus', '3', 2.1, -6.1, 2, 1.8, 0], ['korobka', '2', 4.2, -6, .8, 2.2, .2], ['tor', 'g', 3.1, -6.3, 3.4, 1.4, .5], ['korobka', 'b', -3.2, -6.4, 3.4, 1.3, .7]].forEach(([k, c, x, y, z, r, ry]) => {
      const o = sobrat([[k, c, [0, 0, 0], k === 'konus' ? [1, .1, 1] : k === 'tor' ? [1, .34] : [1, 1, 1], { r: .16 }]], vid, cv); o.scale.setScalar(r); o.position.set(x, y, z); o.rotation.y = ry; g.add(o); });
  } else if (vid === '3d') {
    const c = document.createElement('canvas'); c.width = c.height = 512; const x = c.getContext('2d'), q = x.createRadialGradient(256, 256, 20, 256, 256, 256); q.addColorStop(0, cv.g + '66'); q.addColorStop(.5, cv.g + '14'); q.addColorStop(1, cv.g + '00'); x.fillStyle = q; x.fillRect(0, 0, 512, 512);
    const m = new T.Mesh(new T.PlaneGeometry(26, 26), new T.MeshBasicMaterial({ map: new T.CanvasTexture(c), transparent: true, depthWrite: false })); m.position.set(0, 0, -9); g.add(m);
    const disk = new T.Mesh(new T.CylinderGeometry(6.2, 6.4, .5, 80), material(vid, '#14151D')); disk.position.set(-.45, -5.6, -1); disk.rotation.x = .22; disk.receiveShadow = true; g.add(disk);
    const ob = new T.Mesh(new T.TorusGeometry(6.32, .05, 10, 100), material(vid, cv.g, { svet: 1 })); ob.position.set(-.45, -5.37, -.95); ob.rotation.x = Math.PI / 2 + .22; g.add(ob);
    for (let i = 0; i < 46; i++) { const p = new T.Mesh(new T.SphereGeometry(.03 + (i * 7 % 5) * .012, 8, 6), new T.MeshBasicMaterial({ color: i % 3 ? '#fff' : cv.g, transparent: true, opacity: .35 })); p.userData = { x: (i * 37 % 100) / 100 * 12 - 6, y: (i * 61 % 100) / 100 * 19 - 9.5, f: i }; p.position.z = -3 - i % 4; g.add(p); }
    g.userData.pyl = g.children.filter(p => p.userData.f !== undefined);
  } else return null;
  return g;
}

// ---------- один предмет или текст на сцене ----------
class Shtuka {
  constructor(S, el, b) { this.S = S; this.el = el; this.b = { x: 0, y: 0, z: 0, s: 1, rx: 0, ry: 0, rz: 0, o: 1, sx: 1, sy: 1, ...b }; this.f = []; this.t0 = 0; }
  fn(f) { this.f.push(f); return this; }
  poyav(t0, ot = 'tochka', d = .36) {
    this.t0 = t0; const b = this.b, sd = { verh: [0, 5], niz: [0, -4], levo: [-5, .5], pravo: [5, .5], centr: null, udar: [0, 0], tochka: [0, 0] }[ot];
    const p0 = Array.isArray(ot) ? [ot[0] - b.x, ot[1] - b.y] : ot === 'centr' ? [-b.x * .8, -.5 - b.y] : sd;
    return this.fn((s, t) => { const p = (t - t0) / d; if (p <= 0) { s.s = 0; s.o = 0; return; } if (p >= 1.6) return;
      const e = zabeg(p); s.x += p0[0] * (1 - vyhod(p)); s.y += p0[1] * (1 - vyhod(p)); s.o *= kl(p * 5);
      s.s *= ot === 'udar' ? 1 + .9 * (1 - vyhod(p * 1.3)) : .25 + .75 * e; s.rz += (ot === 'levo' ? -.5 : ot === 'pravo' ? .5 : 0) * (1 - vyhod(p));
      if (ot === 'verh') { const q = zvon(t - t0 - d * .75) * .28; s.sy *= 1 - q; s.sx *= 1 + q; } });
  }
  udar(t0, a = .15) { return this.fn((s, t) => { const q = zvon(t - t0) * a; s.s *= 1 + q; }); }
  krutit(t0, u, d = .6) { return this.fn((s, t) => { s.ry += u * plavno((t - t0) / d); }); }
  k(t0, d, k) { return this.fn((s, t) => { const p = plavno((t - t0) / d); for (const q in k) s[q] = q === 's' ? s.s * (1 + (k.s - 1) * p) : s[q] + (k[q] - this.b[q]) * p; }); }
  sost(t) { const s = { ...this.b }; for (const f of this.f) f(s, t); return s; }
}
class Predmet extends Shtuka {
  razobrat(t0, a) { const c = this.el.userData.telo.userData.chasti, b = c.map(q => q.position.clone()); let n = 0, sr = b.reduce((x, q) => x.add(q), new T.Vector3()).divideScalar(b.length);
    this.risovat = t => { const p = zabeg((t - t0) / .55); c.forEach((q, i) => { const v = b[i].clone().sub(sr); q.position.copy(b[i]).addScaledVector(v, t > t0 ? a * 1.6 * p : 0); }); }; return this; }
  kadr(t) { const s = this.sost(t), o = this.el, i = this.i; o.visible = s.s > .004; if (!o.visible) return; const zhiv = t - this.t0;
    const zh = this.tiho ? 0 : 1; o.position.set(s.x, s.y + Math.sin(zhiv * 1.7 + i) * .05 * zh, s.z); o.scale.set(s.s * s.r * s.sx, s.s * s.r * s.sy, s.s * s.r); const q = o.userData.telo; q.rotation.set(.2, s.ry - .38 + Math.sin(zhiv * 1.1 + i) * .2 * zh, s.rz + Math.sin(zhiv * 1.4 + i * 2) * .025 * zh); if (this.risovat) this.risovat(t); }
}
class Tekst extends Shtuka {
  html(f) { this.hf = f; return this; }
  cherta(t0, d) { const c = document.createElement('div'); c.className = 'zacherk'; this.el.append(c); const w = this.el.offsetWidth, h = this.el.offsetHeight; Object.assign(c.style, { left: w * .05 + 'px', width: w * .9 + 'px', top: h / 2 - 6 + 'px' }); this.ch = t => { c.style.transform = `rotate(-2deg) scaleX(${vyhod((t - t0) / d)})`; }; return this; }
  kadr(t) { const s = this.sost(t), e = this.el; e.style.visibility = s.s > .01 && s.o > .01 ? 'visible' : 'hidden'; if (this.hf) { const h = this.hf(t); if (h !== this.h) { e.innerHTML = h; this.h = h; } } if (this.ch) this.ch(t);
    e.style.left = CX + s.x * 100 + 'px'; e.style.top = CY - s.y * 100 + 'px'; e.style.opacity = s.o; e.style.transform = `translate(-50%,-50%) scale(${s.s * s.m * s.sx},${s.s * s.m * s.sy}) rotate(${-s.rz}rad)`; }
}

function stroit(d, ns) {
  const g = new T.Group(), dom = document.createElement('div'), sht = [], sob = [], dop = [], dl = d.b - d.a, svoi = d.slova_vremya || [], ozh = [];
  g.visible = false; dom.style.display = 'none'; mir.add(g); $('#scena').append(dom); g.position.set((CX - 540) / 100, (960 - CY) / 100, 0);
  const cvS = temnyy(d.fonCvet) && V.klass === 'pechat' ? { ...cv, c: '#6B675E' } : cv;
  const S = { dl, pervaya: ns === 0, plavno, vyhod, chisto, vid,
    t(na, i = 0, n = 1, ran) {
      if (na !== undefined && na !== '') { const [w, k] = String(na).split('#'), c = w.trim().split(/\s+/).map(norm).filter(Boolean); let m = +(k || 1);
        for (let j = 0; j < svoi.length; j++) if (c.every((q, z) => svoi[j + z] && norm(svoi[j + z][0]) === q) && !--m) return Math.max(.03, svoi[j][1] - d.a - .06);
        ozh.push(String(na)); }
      if (ran !== undefined && i === 0) return ran; return ran === undefined ? dl * (i + .5) / (n + .3) : ran + (dl - ran - .5) * i / Math.max(1, n); },
    sob(t, imya, krup = 0) { sob.push({ t: d.a + t, imya, krup: !!krup }); },
    predmet(imya, b) { const ch = (D.predmety || {})[imya] || PREDMETY[imya]; if (!ch) throw Error(`нет предмета «${imya}». Готовые: ${Object.keys(PREDMETY).join(', ')}. Свой опиши в "predmety"`);
      const telo = sobrat(ch, vid, cvS), o = new T.Group(); o.add(telo); o.userData.telo = telo; const tn = ten(vid); tn.position.set(0, -telo.userData.vys / 2 - .03, 0); tn.rotation.x = -Math.PI / 2 + .3; tn.scale.setScalar(Math.max(.75, telo.userData.shir * 1.25)); o.add(tn); g.add(o);
      const p = new Predmet(S, o, { r: 2, ...b }); p.i = sht.length; p.imya = imya; sht.push(p); return p; },
    tekst(h, b) { const e = document.createElement('div'); e.className = 't ' + (b.klass || ''); if (b.w) { e.style.width = 'max-content'; e.style.maxWidth = b.w + 'px'; } e.innerHTML = b.gotovo ? h : chisto(h); if (b.yarkiy) e.style.color = d.fon === 'yarkiy' ? 'inherit' : cv.g; dom.append(e); const p = new Tekst(S, e, { m: 1, ...b }); if (!h && !b.klass?.match(/pole|chislo/)) e.remove(); p.imya = h; sht.push(p); return p; },
    tumba(x, y, w, h) { const o = new T.Group(), telo = sobrat([['korobka', x < 0 ? '3' : d.fon === 'yarkiy' ? '2' : 'g', [0, 0, 0], [w, h, 2], { r: .16 }]], vid, cv); o.add(telo); o.userData.telo = telo; g.add(o); const p = new Predmet(S, o, { x, y, r: w }); p.i = 0; p.tiho = 1; p.fn(s => { s.ry += .38; }); p.imya = 'подставка'; sht.push(p); return p; },
    kolco(x, y, t0, r) { const e = document.createElement('div'); e.className = 'kolco'; dom.append(e); dop.push(t => { const p = (t - t0) / .55; e.style.display = p > 0 && p < 1 ? 'block' : 'none'; const q = (r * .5 + r * .9 * vyhod(p)) * 100; Object.assign(e.style, { width: q + 'px', height: q + 'px', left: CX + x * 100 - q / 2 + 'px', top: CY - y * 100 - q / 2 + 'px', opacity: 1 - kl(p), borderWidth: 14 * (1 - kl(p)) + 1 + 'px' }); }); },
    konfetti(x, y, t0) { const c = [cv.g, cv['2'], cv['3'], cv.b], v = Array.from({ length: 34 }, (_, i) => { const e = document.createElement('div'); Object.assign(e.style, { position: 'absolute', width: 16 + i % 3 * 8 + 'px', height: 16 + i % 2 * 10 + 'px', background: c[i % 4], borderRadius: i % 2 ? '50%' : '4px' }); dom.append(e); return e; });
      dop.push(t => { const q = t - t0; v.forEach((e, i) => { e.style.display = q > 0 && q < 1.7 ? 'block' : 'none'; const a = i * 2.4, k = 420 + i * 53 % 420; e.style.left = CX + x * 100 + Math.cos(a) * k * vyhod(q / .9) + 'px'; e.style.top = CY - y * 100 + Math.sin(a) * k * .8 * vyhod(q / .9) + 620 * q * q - 120 * q + 'px'; e.style.transform = `rotate(${q * 400 + i * 40}deg)`; e.style.opacity = kl(3 - q * 1.9); }); }); },
    vse(m, t, a, krome) { sht.forEach(q => { if (q !== krome && q.t0 < t - .2) q[m](t, a); }); },
    doroga(T0, t0, dlit) { const kr = new T.CatmullRomCurve3(T0.map(q => new T.Vector3(q[0], q[1], 0)), false, 'catmullrom', .35), n = 26, tl = kr.getSpacedPoints(n - 1); const v = tl.map((p, i) => { const o = sobrat([['cilindr', i % 2 ? 'b' : 'g', [0, 0, 0], [1, .22], { r: .08 }]], vid, cv); const u = new T.Group(); u.add(o); u.position.set(p.x, p.y, -1); u.rotation.x = .75; g.add(u); return u; });
      dop.push(t => v.forEach((u, i) => { const p = zabeg((t - t0 - i / n * dlit) / .22); u.visible = t > t0 + i / n * dlit; u.scale.setScalar(Math.max(.001, .52 * p)); })); return { tochka: u => { const p = kr.getPointAt(kl(u)); return [p.x, p.y]; } }; },
  };
  if (!SCENY[d.vid]) throw Error(`нет сцены «${d.vid}», есть: ${Object.keys(SCENY).join(', ')}`);
  dom.style.display = 'block'; SCENY[d.vid](S, d); dom.style.display = 'none';
  return { d, g, dom, sht, sob, dop, dl, ozh };
}

// ---------- субтитры: слово встаёт вместе с голосом ----------
function sdelatSubtitry() {
  const K = $('#subtitry'), gol = vid === 'golova', out = []; let fr = null;
  const novaya = () => { const e = document.createElement('div'); e.className = 'fr'; K.append(e); fr = { e, w: [], a: 0, b: 0, sc: 0 }; out.push(fr); };
  const vyd = new Set((D.vydelit || []).flatMap(q => String(q).split(/\s+/)).map(norm)), vysota = gol ? 2.4 * 95 : 2.75 * V.sub;
  const dob = w => { const e = document.createElement('span'), v = vyd.has(norm(w[0])); e.className = 'w' + (v ? ' v' : ''); e.textContent = gol ? w[0].replace(/[,.;:]+$/, '') : w[0]; fr.sc = w[3]; fr.e.append(e, ' '); fr.w.push({ e, a: w[1], b: w[2] }); };
  const vlez = ws => { novaya(); ws.forEach(dob); const h = fr.e.offsetHeight; fr.e.remove(); out.pop(); return h <= vysota && (!gol || ws.length <= 4); };
  const fraza = ws => { for (let k = 1; k <= ws.length; k++) {                    // поровну на k частей, рвать лучше после запятой
    const L = ws.map(w => w[0].length + 1), vsego = L.reduce((x, y) => x + y), gr = [0]; let ok = true;
    for (let j = 1; j < k; j++) { let luch = 1e9, m = gr.at(-1) + 1, s = 0; ws.forEach((w, i) => { s += L[i]; if (i + 1 <= gr.at(-1) || i + 1 > ws.length - (k - j)) return; const c = Math.abs(s - vsego * j / k) - (/[,;–—-]$/.test(w[0]) ? 9 : 0) + (norm(w[0]).length < 4 ? 6 : 0); if (c < luch) { luch = c; m = i + 1; } }); gr.push(m); }
    gr.push(ws.length); for (let j = 0; j < k; j++) if (!vlez(ws.slice(gr[j], gr[j + 1]))) { ok = false; break; }
    if (ok || k === ws.length) { for (let j = 0; j < k; j++) { novaya(); ws.slice(gr[j], gr[j + 1]).forEach(dob); } return; } } };
  let kus = [];
  D.slova.forEach((w, i) => { const n = D.slova[i + 1]; kus.push(w); if (!n || n[3] !== w[3] || /[.!?…:]["»)]?$/.test(w[0]) || n[1] - w[2] > .6) { fraza(kus); kus = []; } });
  out.forEach((f, i) => { f.a = f.w[0].a - .05; f.b = i + 1 < out.length ? Math.min(out[i + 1].w[0].a - .05, f.w.at(-1).b + .9) : D.dlina; f.b = Math.min(f.b, D.sceny[f.sc].b); });
  return out;
}

function shtorka(t) {
  const c = $('#shtorka'), x = c.getContext('2d'); x.clearRect(0, 0, 1080, 1920);
  const i = D.sceny.findIndex(s => t >= s.a && t < s.b), s = D.sceny[i], n = D.sceny[i + 1]; if (vid === 'golova' || !s) return;
  const vh = (p, cvet, sh, obr) => { x.fillStyle = cvet; for (let a = 0; a * sh < 1080 + sh; a++) for (let b = 0; b * sh < 1920 + sh; b++) { const q = kl(p * 2 - (a * sh + b * sh) / 3000), r = q * sh * .75; if (r > .5) { x.beginPath(); x.arc(a * sh, b * sh, r, 0, 7); x.fill(); } } };
  if (n && n.fonCvet !== s.fonCvet && t > n.a - .24) {
    const p = (t - n.a + .24) / .24; if (vid === '3d') { x.fillStyle = n.fonCvet; x.globalAlpha = plavno(p); x.fillRect(0, 0, 1080, 1920); x.globalAlpha = 1; } else vh(p, n.fonCvet, vid === 'pechat' ? 30 : 250); }
}

const uglyBox = new T.Box3(), v3 = new T.Vector3();
async function kadr(t) {
  const ns = kl(D.sceny.findIndex(s => t >= s.a && t < s.b), 0, 99), s = t >= D.dlina ? STs.length - 1 : ns; sost = [];
  const S = STs[s], d = S.d, u = t - d.a, pol = vid === 'golova' && d.vid !== 'lico';
  STs.forEach((q, i) => { q.g.visible = i === s; q.dom.style.display = i === s ? 'block' : 'none'; });
  const tem = temnyy(d.fonCvet); document.documentElement.style.setProperty('--chernila', naCvete(d.fonCvet)); document.documentElement.style.setProperty('--tochki', tem ? cv.g : '#10100D'); $('#kadr').classList.toggle('nayarkom', ['yarkiy', 'vtoroy'].includes(d.fon));
  const f = $('#fon').style, tk = tem ? 'rgba(255,255,255,.09)' : 'rgba(16,16,13,.1)', tn = d.fon === 'yarkiy' ? 'rgba(16,16,13,.55)' : tem ? cv.g : 'rgba(16,16,13,.5)';
  if (V.klass === 'pechat') { f.background = `radial-gradient(circle,${tk} 1.8px,transparent 2.3px) 0 0/22px 22px,${d.fonCvet}`; if (!$('#fon').firstChild) { const n = document.createElement('div'); n.style.cssText = 'position:absolute;left:0;right:0;bottom:0;height:430px'; $('#fon').append(n); let h = ''; for (let i = 0; i < 18; i++) for (let j = 0; j < 45; j++) h += `<circle cx="${j * 24 + 12}" cy="${430 - i * 24}" r="${Math.max(0, 10.5 - i * .62 + Math.sin(j * .5) * 1.2).toFixed(1)}"/>`; n.innerHTML = `<svg width="1080" height="430">${h}</svg>`; } $('#fon svg').style.fill = tn; $('#fon svg').style.transform = `translateY(${30 + Math.sin(t * .9) * 14}px)`; }
  else if (vid === '3d') f.background = `radial-gradient(ellipse 90% 60% at 46% 46%,color-mix(in srgb,${d.fonCvet} 78%,#fff 9%),${d.fonCvet} 60%,color-mix(in srgb,${d.fonCvet} 62%,#000))`;
  else f.background = d.fonCvet;
  if (dekor?.userData.stena) dekor.userData.stena.material.color.set(d.fonCvet);
  dekor?.userData.pyl?.forEach(p => { const q = p.userData; p.position.x = q.x + Math.sin(t * .5 + q.f) * .3; p.position.y = (q.y + t * .22 + 9.5) % 19 - 9.5; });
  const uh = s < STs.length - 1 ? 1 - vyhod((u - S.dl + .16) / .16) * .999 : 1, naezd = 1 + .035 * plavno(u / S.dl) + (d.naezd ? .12 * plavno((u - S.dl * .45) / .5) : 0);
  const m = pol ? .66 : 1, sx = pol ? 500 : CX, sy = pol ? 555 : CY;
  S.g.position.set((sx - 540) / 100, (960 - sy) / 100, 0); S.g.scale.setScalar(naezd * m * Math.max(.001, uh)); $('#scena').style.transform = `translate(${sx - CX}px,${sy - CY}px) scale(${naezd * m * uh})`;
  S.sht.forEach(q => q.kadr(u)); S.dop.forEach(q => q(u));
  if (vid === 'golova') {                       // человек: целиком, наездом или в нижней половине
    const e = $('#video').style, z = d.vid === 'lico' ? 1 + .05 * plavno(u / S.dl) + (d.naezd ? .16 * vyhod((u - .02) / .16) : 0) : 1.04, l = D.lico || { x: .5, y: .4 };
    if (pol) { const k = 1.02, ty = 1440 - 1920 * l.y; e.clipPath = `inset(${Math.max(0, 960 - ty)}px 0 0 0)`; e.transform = `translateY(${Math.max(0, ty)}px) scale(${k})`; e.transformOrigin = '50% 0'; } else { e.clipPath = 'none'; e.transform = `scale(${z})`; e.transformOrigin = `${l.x * 100}% ${l.y * 100}%`; }
    const n = Math.min(D.kadrov_video, Math.floor(t * FPS + .001) + 1), im = $('#video'), src = `/video/${String(n).padStart(6, '0')}.jpg`; if (im.dataset.n !== src) { im.src = src; im.dataset.n = src; await im.decode(); }
    $('#subtitry').style.top = pol ? '872px' : (l.sub ?? 1230) + 'px';
  }
  FR.forEach(q => { const v = t >= q.a && t < q.b; q.e.style.display = v ? 'block' : 'none'; if (v) q.w.forEach(w => { const p = kl((t - w.a + .05) / .13); w.e.style.opacity = vid === 'golova' ? (p > 0 ? 1 : 0) : p; w.e.style.transform = `translateY(${(1 - vyhod(p)) * 22}px) scale(${vid === 'golova' ? 1 + .12 * (1 - vyhod(p)) : 1})`; }); });
  shtorka(t); R.render(mir, kam);
}

/** Что сейчас на экране: рамки текстов и предметов. Для проверки границ и наложений. */
function chtoVidno(t) {
  const s = STs.find(q => t >= q.d.a && t < q.d.b) || STs.at(-1), out = [], u = t - s.d.a; if (u > s.dl - .2 && s !== STs.at(-1)) return out;
  s.sht.forEach(q => { const st = q.sost(u); if (st.s < .5 || u < q.t0 + .45) return;
    if (q instanceof Tekst) { if (!q.el.isConnected) return; const r = q.el.getBoundingClientRect(); out.push({ tip: 'текст', imya: q.el.textContent.slice(0, 40), x: r.left, y: r.top, w: r.width, h: r.height, f: parseFloat(getComputedStyle(q.el).fontSize) * r.width / q.el.offsetWidth }); }
    else { uglyBox.setFromObject(q.el.userData.telo); let a = 1e9, b = 1e9, c = -1e9, e = -1e9; for (let i = 0; i < 8; i++) { v3.set(i & 1 ? uglyBox.max.x : uglyBox.min.x, i & 2 ? uglyBox.max.y : uglyBox.min.y, i & 4 ? uglyBox.max.z : uglyBox.min.z).project(kam); const x = (v3.x + 1) * 540, y = (1 - v3.y) * 960; a = Math.min(a, x); c = Math.max(c, x); b = Math.min(b, y); e = Math.max(e, y); } out.push({ tip: 'предмет', imya: q.imya, x: a, y: b, w: c - a, h: e - b }); } });
  FR.forEach(q => { if (t >= q.a && t < q.b) { const r = [...q.e.children].map(e => e.getBoundingClientRect()); if (r.length) { const x = Math.min(...r.map(z => z.left)), y = Math.min(...r.map(z => z.top)); out.push({ tip: 'субтитр', imya: q.e.textContent.trim(), x, y, w: Math.max(...r.map(z => z.right)) - x, h: Math.max(...r.map(z => z.bottom)) - y }); } } });
  return out;
}

window.nabor = { nachalo, kadr, chtoVidno, sobytiya: () => STs.map((q, i) => ({ n: i + 1, vid: q.d.vid, a: q.d.a, b: q.d.b, sob: q.sob.sort((x, y) => x.t - y.t), net_slov: [...new Set(q.ozh)] })) };
window.zagruzhen = true;
