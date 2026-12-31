// Четыре вида: печать, 3d, игрушки, голова. Цвета по ролям: g главный, 2 и 3 дополнительные, b белый, c чернила, s серый.
import * as T from './three.module.min.js';
import { RoundedBoxGeometry } from './RoundedBoxGeometry.js';

export const VIDY = {
  pechat: { klass: 'pechat', shrift: 'Onest', ves: 800, sub: 78, ugol: 16,
    c: { g: '#EB4616', 2: '#F5B82E', 3: '#3550C8', b: '#FAF6F0', c: '#1B1A17', s: '#B9B5AA', fon: '#EBEBE4', temno: '#10100D' } },
  '3d': { klass: 'obyom', shrift: 'Unbounded', ves: 700, sub: 56, ugol: 26,
    c: { g: '#FF5A2B', 2: '#FFC44D', 3: '#4C7DFF', b: '#F4F2EE', c: '#22232B', s: '#8C90A3', fon: '#15161D', temno: '#0A0B10' } },
  igrushki: { klass: 'igrushki', shrift: 'Rubik', ves: 800, sub: 78, ugol: 34,
    c: { g: '#F2542D', 2: '#FFC93C', 3: '#2F9BFF', b: '#FFFDF6', c: '#3A2E39', s: '#A9C2C9', fon: '#BFE6E0', temno: '#FFD98A' } },
};
VIDY.golova = { ...VIDY.pechat };

const lum = h => { const c = new T.Color(h); return .2126 * c.r + .7152 * c.g + .0722 * c.b; };
export const naCvete = h => lum(h) > .32 ? '#10100D' : '#FFFFFF';
export const temnyy = h => lum(h) < .2;

export function cveta(vid, svoi = {}) {
  const c = { ...VIDY[vid].c }, k = { glavnyy: 'g', vtoroy: '2', tretiy: '3', fon: 'fon', temnyy: 'temno', chernila: 'c', belyy: 'b' };
  for (const [a, b] of Object.entries(svoi)) if (k[a]) c[k[a]] = b;
  return c;
}

// ---------- материалы ----------
const kesh = new Map();
export const obshchee = { tochka: { value: 1 }, chern: { value: new T.Color('#10100D') }, tolshina: { value: .05 } };
const PV = `varying vec3 vN; varying vec3 vP; void main(){ vN=normalize(normalMatrix*normal); vec4 p=modelViewMatrix*vec4(position,1.); vP=p.xyz; gl_Position=projectionMatrix*p; }`;
const PF = `uniform vec3 cvet; uniform vec3 chern; uniform float tochka; varying vec3 vN; varying vec3 vP;
void main(){ vec3 n=normalize(vN); float l=dot(n,normalize(vec3(-.45,.75,.62)));
 float ten=smoothstep(.62,-.25,l); vec2 g=gl_FragCoord.xy/tochka; float a=.785; g=mat2(cos(a),-sin(a),sin(a),cos(a))*g/9.;
 float d=length(fract(g)-.5); float r=ten*.62; float m=step(d,r)*step(.08,ten);
 vec3 c=mix(cvet,chern,m*.86); if(l>.93) c=mix(c,vec3(1.),.35); gl_FragColor=vec4(c,1.); 
 #include <colorspace_fragment>
}`;
const kontur = new T.ShaderMaterial({ side: T.BackSide, uniforms: { chern: obshchee.chern, w: obshchee.tolshina },
  vertexShader: `uniform float w; void main(){ vec3 n=normalize(normalMatrix*normal); vec4 p=modelViewMatrix*vec4(position,1.); p.xyz+=n*w; gl_Position=projectionMatrix*p; }`,
  fragmentShader: `uniform vec3 chern; void main(){ gl_FragColor=vec4(chern,1.);
 #include <colorspace_fragment>
}` });

export function material(vid, hex, dop = {}) {
  const key = vid + hex + JSON.stringify(dop);
  if (kesh.has(key)) return kesh.get(key);
  let m;
  if (vid === 'pechat' || vid === 'golova') m = new T.ShaderMaterial({ vertexShader: PV, fragmentShader: PF, uniforms: { cvet: { value: new T.Color(hex) }, chern: obshchee.chern, tochka: obshchee.tochka } });
  else if (vid === '3d') m = new T.MeshPhysicalMaterial({ color: hex, roughness: dop.blesk ? .12 : .34, metalness: dop.metall ? .85 : .06, clearcoat: .55, clearcoatRoughness: .25, envMapIntensity: .75,
    emissive: dop.svet ? hex : '#000', emissiveIntensity: dop.svet ? 1.6 : 0 });
  else m = new T.MeshPhysicalMaterial({ color: hex, roughness: .42, clearcoat: .8, clearcoatRoughness: .3, envMapIntensity: .8, emissive: dop.svet ? hex : '#000', emissiveIntensity: dop.svet ? .5 : 0 });
  kesh.set(key, m);
  return m;
}

// ---------- формы со скруглёнными краями ----------
function tochyonaya(rn, rv, h, r) {            // цилиндр или конус с мягкими краями
  r = Math.min(r, h / 2 * .95, Math.max(rn, rv) * .9);
  const p = [new T.Vector2(.0001, -h / 2)], n = 5;
  const a = Math.min(r, rn * .9), b = Math.min(r, rv * .9);
  for (let i = 0; i <= n; i++) { const u = i / n * Math.PI / 2; p.push(new T.Vector2(Math.max(.0001, rn - a + a * Math.sin(u)), -h / 2 + a - a * Math.cos(u))); }
  for (let i = 0; i <= n; i++) { const u = i / n * Math.PI / 2; p.push(new T.Vector2(Math.max(.0001, rv - b + b * Math.cos(u)), h / 2 - b + b * Math.sin(u))); }
  p.push(new T.Vector2(.0001, h / 2));
  return new T.LatheGeometry(p, 40);
}
function forma(t, gl, r) {
  const s = new T.Shape(t.map(q => new T.Vector2(q[0], q[1])));
  const g = new T.ExtrudeGeometry(s, { depth: gl, bevelEnabled: true, bevelSize: r, bevelThickness: r, bevelSegments: 3, curveSegments: 8 });
  g.translate(0, 0, -gl / 2);
  return g;
}
function nadpis(tekst, w, h, cvet, shrift, ves) {
  const c = document.createElement('canvas'), k = 512 / Math.max(w, h); c.width = w * k; c.height = h * k;
  const x = c.getContext('2d'); x.fillStyle = cvet; x.textAlign = 'center'; x.textBaseline = 'middle';
  let f = c.height * .86; x.font = `${ves} ${f}px ${shrift}`;
  f = Math.min(f, f * c.width * .94 / x.measureText(tekst).width); x.font = `${ves} ${f}px ${shrift}`;
  x.fillText(tekst, c.width / 2, c.height / 2 + f * .05);
  const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; t.anisotropy = 4;
  return new T.Mesh(new T.PlaneGeometry(w, h), new T.MeshBasicMaterial({ map: t, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2 }));
}

/** Собрать предмет из частей и вписать в куб со стороной 1. chast = [вид, цвет, место, размер, {pov, r, tekst, gl, svet, metall}] */
export function sobrat(chasti, vid, cv) {
  const G = new T.Group(), V = VIDY[vid], hex = c => cv[c] || c;
  for (const [tip, c, m = [0, 0, 0], z = [1, 1, 1], o = {}] of chasti) {
    let g, q = Array.isArray(z) ? z : [z, z, z];
    if (tip === 'korobka') g = new RoundedBoxGeometry(q[0], q[1], q[2] ?? q[0], 4, Math.min(o.r ?? .07, Math.min(q[0], q[1], q[2] ?? q[0]) * .48));
    else if (tip === 'cilindr') g = tochyonaya(q[0] / 2, q[0] / 2, q[1], o.r ?? .05);
    else if (tip === 'konus') g = tochyonaya(q[0] / 2, q[1] / 2, q[2], o.r ?? .05);
    else if (tip === 'shar') { g = new T.SphereGeometry(.5, 40, 28); g.scale(q[0], q[1] ?? q[0], q[2] ?? q[0]); }
    else if (tip === 'tor') g = new T.TorusGeometry(q[0] / 2, q[1] / 2, 18, 48, o.duga ? o.duga * Math.PI * 2 : Math.PI * 2);
    else if (tip === 'forma') g = forma(z, o.gl ?? .25, o.r ?? .04);
    else if (tip === 'nadpis') { const n = nadpis(o.tekst || '', q[0], q[1], hex(c), V.shrift, 900); n.position.set(...m); if (o.pov) n.rotation.set(...o.pov); n.userData.nadpis = 1; G.add(n); continue; }
    else throw Error(`не знаю часть «${tip}»: есть korobka, cilindr, konus, shar, tor, forma, nadpis`);
    const u = new T.Group(), a = new T.Mesh(g, material(vid, hex(c), { svet: o.svet, metall: o.metall, blesk: o.blesk }));
    u.add(a); a.castShadow = a.receiveShadow = true;
    if (vid === 'pechat' || vid === 'golova') u.add(new T.Mesh(g, kontur));
    u.position.set(...m); if (o.pov) u.rotation.set(...o.pov);
    G.add(u);
  }
  const b = new T.Box3().setFromObject(G), s = b.getSize(new T.Vector3()), e = b.getCenter(new T.Vector3()), k = 1 / Math.max(s.x, s.y, s.z * .6);
  const W = new T.Group(); G.scale.setScalar(k); G.position.copy(e).multiplyScalar(-k); W.add(G);
  W.userData = { vys: s.y * k, shir: s.x * k, chasti: G.children };
  return W;
}

export function ten(vid) {                    // тень под предметом: точки у печати, мягкая у остальных
  const c = document.createElement('canvas'); c.width = c.height = 256; const x = c.getContext('2d');
  if (vid === 'pechat' || vid === 'golova') { x.fillStyle = '#10100D'; for (let i = 0; i < 26; i++) for (let j = 0; j < 26; j++) { const d = Math.hypot(i - 12.5, j - 12.5) / 13, r = 4.6 * Math.max(0, 1 - d ** 2.4); if (r > .7) { x.beginPath(); x.arc(i * 10 + 3, j * 10 + 3, r, 0, 7); x.fill(); } } }
  else { const g = x.createRadialGradient(128, 128, 0, 128, 128, 126); g.addColorStop(0, `rgba(0,0,0,${vid === '3d' ? .62 : .34})`); g.addColorStop(1, 'rgba(0,0,0,0)'); x.fillStyle = g; x.fillRect(0, 0, 256, 256); }
  const m = new T.Mesh(new T.PlaneGeometry(1, 1), new T.MeshBasicMaterial({ map: new T.CanvasTexture(c), transparent: true, depthWrite: false }));
  m.rotation.x = -Math.PI / 2; m.renderOrder = -1;
  return m;
}
