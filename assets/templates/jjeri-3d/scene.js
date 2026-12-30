import * as THREE from 'three';
import { COUNTS, LABELS, CX, CUP, G, FPS, DUR, rnd, shape } from './common.js';
import { createJJ, poseAt } from './jj.js';
import { createAct2 } from './act2.js';

const W = 1080, H = 1920, V = THREE.Vector3, Q = THREE.Quaternion;
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const prog = (t, a, b) => clamp((t - a) / (b - a));
const inOut = (x) => x * x * x * (x * (x * 6 - 15) + 10);
const smooth = (x) => x * x * (3 - 2 * x);

const bytes = Uint8Array.from(atob(window.__BAKE.b64), (c) => c.charCodeAt(0));
const data = new Float32Array(bytes.buffer), N = window.__BAKE.n, FR = window.__BAKE.frames;
const GR = Math.cbrt(G.a * G.b * G.c);   // 같은 부피의 구 반지름

let act2, jjCtx, jj, inner, plates = [], renderer, scene, camera, mesh, hero, heroScene, core, flakes, motes, shell, glow, aoAttr, rts = {}, quad, quadCam, mats = {}, heroIdx, heroP0, heroQ0;
const sectors = [], born = [];
let lastTm = -1;

// 남은 부피 비율: 100 -> 45(0.2초 멈춤) -> 39(0.2초 멈춤) -> 23 (8.6초 도착)
const volAt = (t) => 1 - 0.55 * smooth(prog(t, 7.15, 7.62)) - 0.06 * smooth(prog(t, 7.82, 8.02)) - 0.16 * smooth(prog(t, 8.22, 8.6));
const roundAt = () => 0;   // 깎여도 길쭉한 쌀알 비율(1:1.7)을 지킨다

function grainGeometry(wSeg, hSeg, notch = 1) {
  const geo = new THREE.SphereGeometry(1, wSeg, hSeg);
  const p = geo.attributes.position, round = new Float32Array(p.count * 3);
  for (let i = 0; i < p.count; i++) {
    const [x, y, z] = [p.getX(i), p.getY(i), p.getZ(i)];
    const s = shape(x, y, z, notch);
    p.setXYZ(i, s[0] * G.a, s[1] * G.b, s[2] * G.c);
    round.set([x * GR, y * GR, z * GR], i * 3);
  }
  const weld = (g) => { // 구의 이음매 법선 합치기
    g.computeVertexNormals();
    const q = g.attributes.position, n = g.attributes.normal, seam = new Map();
    const key = (i) => [q.getX(i), q.getY(i), q.getZ(i)].map((v) => v.toFixed(4)).join();
    for (let i = 0; i < q.count; i++) { const k = key(i); const a = seam.get(k) || [0, 0, 0]; a[0] += n.getX(i); a[1] += n.getY(i); a[2] += n.getZ(i); seam.set(k, a); }
    for (let i = 0; i < q.count; i++) { const a = seam.get(key(i)); const l = Math.hypot(...a) || 1; n.setXYZ(i, a[0] / l, a[1] / l, a[2] / l); }
  };
  weld(geo);
  const sg = new THREE.BufferGeometry(); sg.setIndex(geo.index); sg.setAttribute('position', new THREE.BufferAttribute(round, 3)); weld(sg);
  geo.morphAttributes.position = [sg.attributes.position]; geo.morphAttributes.normal = [sg.attributes.normal];
  return geo;
}

// 차가운 반투명 흰색 + 가운데 불투명한 흰 심백 + 가장자리 비침(가짜 subsurface)
function riceMaterial({ fine = false } = {}) {
  const m = new THREE.MeshPhysicalMaterial({ color: 0xffffff, roughness: fine ? 0.48 : 0.36, metalness: 0, specularIntensity: 0.7, envMapIntensity: fine ? 0.6 : 0.55, clearcoat: fine ? 0.12 : 0.1, clearcoatRoughness: fine ? 0.4 : 0.3 });
  m.userData.u = { uBran: { value: 0 } };
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, m.userData.u);
    sh.vertexShader = sh.vertexShader.replace('#include <common>', `#include <common>
      varying vec3 vObj; varying float vOcc, vSeed;
      #ifdef USE_INSTANCING
      attribute vec4 aAO;
      #endif`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>
      vObj = position / vec3(${G.a},${G.b},${G.c}); vOcc = 1.0; vSeed = 0.5;
      #ifdef USE_INSTANCING
      vec3 wn = normalize(mat3(instanceMatrix) * objectNormal);
      vOcc = clamp(1.0 - 0.06*aAO.w - 0.42*max(0.0, dot(wn, aAO.xyz)), 0.07, 1.0);
      vSeed = fract(sin(float(gl_InstanceID)*12.9898)*43758.5453);
      #endif`);
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
      varying vec3 vObj; varying float vOcc, vSeed; uniform float uBran;`)
      .replace('#include <map_fragment>', `#include <map_fragment>
        float core = 1.0 - smoothstep(${fine ? '0.12, 0.92' : '0.55, 0.85'}, length(vec2((vObj.x+0.08)/0.82, (vObj.y-0.08)/0.72)));
        float germ = 1.0 - smoothstep(0.22, 0.42, length(vec3(vObj.x-0.74, vObj.y+0.48, vObj.z*0.7)));
        core *= ${fine ? '0.9' : '0.7 + 0.45*vSeed'};
        vec3 clear = ${fine ? 'vec3(0.36,0.45,0.53)' : 'mix(vec3(0.68,0.67,0.61), vec3(0.86,0.85,0.79), fract(vSeed*7.3))'};
        vec3 col = mix(clear, vec3(1.18,1.16,1.10), clamp(core, 0.0, 1.0));
        col = mix(col, vec3(0.97,0.95,0.84), ${fine ? '0.0' : 'germ*0.8'});
        ${fine ? 'col *= 0.93 + 0.14*fract(sin(dot(floor(vObj*vec3(150.0,90.0,90.0)), vec3(12.9898,78.233,37.719)))*43758.5453);' : ''}
        ${fine ? `float ang = atan(vObj.z, vObj.y + 0.001);
        float groove = pow(0.5 + 0.5*cos(ang*9.0 + 0.25*sin(vObj.x*7.0)), 8.0) * (1.0 - smoothstep(0.6, 0.98, abs(vObj.x)));
        col *= 1.0 - 0.13*groove;` : ''}
        col = mix(col, vec3(0.64,0.45,0.20), uBran);
        diffuseColor.rgb *= col * vOcc;`)
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
        float fres = pow(1.0 - abs(dot(normal, normalize(vViewPosition))), 2.5);
        vec3 lk = normalize((viewMatrix * vec4(-0.5, 0.75, 0.45, 0.0)).xyz);
        float wrap = clamp((dot(normal, lk) + 0.8) / 1.8, 0.0, 1.0);
        vec3 glowCol = mix(vec3(1.0,0.97,0.90), vec3(0.95,0.72,0.40), uBran);
        totalEmissiveRadiance += glowCol * vOcc * vOcc * (0.10 + 0.20*wrap + 0.75*fres*wrap + 0.20*core*core);`);
  };
  m.customProgramCacheKey = () => 'rice' + fine;
  return m;
}

function canvasTex(w, h, draw) {
  const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
}

const woodTex = () => canvasTex(2048, 2048, (g, w, h) => {
  g.fillStyle = '#6E371F'; g.fillRect(0, 0, w, h);
  const planks = 7, ph = h / planks;
  for (let p = 0; p < planks; p++) {
    const y0 = p * ph, tone = rnd(p, 1);
    g.fillStyle = `rgba(${tone > 0.5 ? '255,190,130' : '40,10,0'},${Math.abs(tone - 0.5) * 0.22})`; g.fillRect(0, y0, w, ph);
    for (let i = 0; i < 70; i++) {
      const y = y0 + rnd(p * 100 + i, 2) * ph, amp = 3 + rnd(p * 100 + i, 3) * 12, f = 0.002 + rnd(p, 4) * 0.003, off = rnd(p * 100 + i, 5) * 9;
      g.strokeStyle = rnd(p * 100 + i, 6) > 0.3 ? `rgba(48,16,4,${0.1 + rnd(i, p) * 0.25})` : 'rgba(230,150,90,0.14)';
      g.lineWidth = 1 + rnd(p * 100 + i, 7) * 3.5; g.beginPath();
      for (let x = 0; x <= w; x += 24) { const yy = y + Math.sin(x * f + p * 2 + off * 0.2) * amp + Math.sin(x * 0.011 + off) * 1.5; x ? g.lineTo(x, yy) : g.moveTo(x, yy); }
      g.stroke();
    }
    g.fillStyle = 'rgba(20,6,0,0.55)'; g.fillRect(0, y0, w, 4);
  }
});

function envTexture() {
  const s = new THREE.Scene(); s.background = new THREE.Color(0x0b1024);
  const panel = (color, k, w, h, pos) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(color).multiplyScalar(k), side: THREE.DoubleSide }));
    m.position.set(...pos); m.lookAt(0, 0, 0); s.add(m);
  };
  panel(0xf4f7ff, 4.0, 5, 7, [-7, 6, 4]);
  panel(0xc4d6ff, 2.4, 1.4, 10, [8, 3, -3]);
  panel(0xbdd2ff, 1.6, 1.0, 9, [-8, 1, -4]);
  panel(0xffffff, 1.3, 9, 3, [0, 10, 0]);
  panel(0x4a4448, 0.8, 16, 8, [0, -6, 6]);
  const pm = new THREE.PMREMGenerator(renderer);
  return pm.fromScene(s, 0.03).texture;
}

function cupGeometry() {
  const { h, rBot, rTop, floor } = CUP, t = 0.06, v = (x, y) => new THREE.Vector2(x, y), pts = [];
  pts.push(v(0.001, 0.012), v(rBot + t - 0.07, 0.012), v(rBot + t, 0.09));
  pts.push(v(rTop + t, h));
  for (let i = 1; i < 8; i++) { const a = (i / 8) * Math.PI; pts.push(v(rTop + t / 2 + Math.cos(a) * t / 2, h + Math.sin(a) * t / 2)); }
  pts.push(v(rTop, h), v(rBot, floor + 0.08), v(rBot - 0.08, floor), v(0.001, floor));
  return new THREE.LatheGeometry(pts, 96);
}

// 지구 단면도: 통통한 쌀알 전체에서 앞쪽 1/4(x>0, z>0)을 도려낸다. 안쪽 심은 바깥을 닮은 흰 쌀.
const CUT = 0.8, KCORE = 0.62;   // 확대 쌀알 크기, 심/전체 비
const surfPt = (v, ph, rho = 1) => { const s = shape(Math.cos(v) * Math.cos(ph), Math.sin(v), Math.cos(v) * Math.sin(ph), 0.35); return [s[0] * G.a * 1.06 * rho, s[1] * G.b * 1.02 * rho, s[2] * G.c * 1.05 * rho]; };
const drops = [];
const S23 = Math.cbrt(0.23), M23 = 0;   // 8.6초에 남는 쌀의 크기·둥근 정도
const corePt = (v, ph) => { const u = [Math.cos(v) * Math.cos(ph), Math.sin(v), Math.cos(v) * Math.sin(ph)], s = shape(...u, 0.35), r = Math.cbrt(G.a * G.b * G.c);
  return [G.a, G.b, G.c].map((g, k) => (s[k] * g * (1 - M23) + u[k] * r * M23) * S23); };
const cutPt = (v, ph, rho) => { const c = corePt(v, ph); if (rho <= KCORE) return c.map((x) => x * rho / KCORE);
  const o = surfPt(v, ph), w = (rho - KCORE) / (1 - KCORE); return c.map((x, k) => x + (o[k] - x) * w); };
function patch(nu, nv, fn, mat) {
  const pos = [], idx = [];
  for (let i = 0; i <= nu; i++) for (let j = 0; j <= nv; j++) pos.push(...fn(i / nu, j / nv));
  for (let i = 0; i < nu; i++) for (let j = 0; j < nv; j++) { const a = i * (nv + 1) + j, b = a + nv + 1; idx.push(a, b, a + 1, b, b + 1, a + 1); }
  const geo = new THREE.BufferGeometry(); geo.setIndex(idx); geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); geo.computeVertexNormals();
  return new THREE.Mesh(geo, mat);
}
function buildShell() {
  const g = new THREE.Group(), mats_ = [];
  const mat = (o, basic) => { const m = new (basic ? THREE.MeshBasicMaterial : THREE.MeshStandardMaterial)({ transparent: true, side: THREE.DoubleSide, ...o }); mats_.push(m); return m; };
  const skin = mat({ color: 0xc9a262, roughness: 0.6, emissive: 0x3a2a10 });
  const bran = [mat({ color: 0xe6c98c }, true), mat({ color: 0xcfae72 }, true)];
  const husk = mat({ color: 0x8f6430 }, true);
  const white = [mat({ vertexColors: true }, true), mat({ vertexColors: true }, true)];
  const fade = (m, f) => { const n = 9, c = new Float32Array(m.geometry.attributes.position.count * 3), hi = new THREE.Color(1.75, 1.7, 1.6).multiplyScalar(f ? 0.84 : 1), lo = new THREE.Color(f ? 0xcfae72 : 0xe6c98c), k = new THREE.Color();
    for (let i = 0; i < c.length / 3; i++) { const w = (i % n) / (n - 1); k.copy(hi).lerp(lo, smooth(clamp((w - 0.35) / 0.65))).toArray(c, i * 3); }
    m.geometry.setAttribute('color', new THREE.BufferAttribute(c, 3)); return m; };
  const protein = mat({ color: 0xf2761c, emissive: 0x6a2a00, roughness: 0.55 }), fat = mat({ color: 0xffd21f, emissive: 0x5a4200, roughness: 0.15 });
  const dotGeo = new THREE.IcosahedronGeometry(1, 1), fatGeo = new THREE.SphereGeometry(1, 16, 12);
  const add = (...meshes) => {
    const piece = new THREE.Group(); piece.add(...meshes);
    const mid = new THREE.Box3().setFromObject(piece).getCenter(new V());
    piece.userData = { mid, dir: mid.clone().normalize() }; sectors.push(piece); g.add(piece); return piece;
  };
  // 바깥면: 남은 3/4
  for (let i = 0; i < 5; i++) for (let j = 0; j < 4; j++)
    add(patch(12, 10, (u, v) => surfPt((j + v) / 4 * Math.PI - Math.PI / 2, Math.PI / 2 + (i + u) / 5 * Math.PI * 1.5), skin));
  // 단면 두 장(z=0: 긴 면, x=0: 짧은 면)
  [0, Math.PI / 2].forEach((ph, f) => {
    const n = [0, 0, 0]; n[f ? 0 : 2] = 1;
    const at = (v, rho, lift = 0) => cutPt(v, ph, rho).map((c, k) => c + n[k] * lift);
    const NS = 6;
    for (let s = 0; s < NS; s++) {
      const v0 = s / NS * Math.PI - Math.PI / 2, dv = Math.PI / NS;
      const piece = add(patch(10, 6, (u, w) => at(v0 + dv * u, KCORE + (1 - KCORE) * w), bran[f]),
        patch(10, 1, (u, w) => at(v0 + dv * u, 0.95 + 0.05 * w, 0.0006), husk));
      for (let i = 0; i < 9; i++) {
        const r = (k) => rnd(f * 1000 + s * 20 + i, k), isFat = i % 3 === 2;
        const d = new THREE.Mesh(isFat ? fatGeo : dotGeo, isFat ? fat : protein);
        const v = v0 + dv * ((i % 5) / 5 + 0.1 + 0.08 * r(40)), rho = KCORE + (1 - KCORE) * (i < 5 ? 0.24 : 0.66) + 0.03 * (r(41) - 0.5);
        d.position.fromArray(at(v, rho, 0.0015));
        const size = (isFat ? 0.0052 : 0.0046) * (0.75 + 0.5 * r(42));
        d.userData = { p: d.position.clone(), size, ph: r(43) * 6.28, z: isFat ? 0.7 : 0.55 };
        drops.push(d); piece.add(d);
      }
    }
    add(fade(patch(40, 8, (u, w) => at(u * Math.PI - Math.PI / 2, KCORE * w), white[f]), f)).userData.core = true;
  });
  g.userData = { mats: mats_, protein, fat };
  return g;
}

const spriteTex = () => canvasTex(256, 256, (g) => { const r = g.createRadialGradient(128, 128, 0, 128, 128, 128); r.addColorStop(0, 'rgba(255,255,255,1)'); r.addColorStop(0.45, 'rgba(200,220,255,.45)'); r.addColorStop(1, 'rgba(160,190,255,0)'); g.fillStyle = r; g.fillRect(0, 0, 256, 256); });

function build() {
  const canvas = document.getElementById('gl');
  renderer = new THREE.WebGLRenderer({ canvas, antialias: false, alpha: true, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(1); renderer.setSize(W, H, false);
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap;
  scene = new THREE.Scene(); heroScene = new THREE.Scene();
  camera = new THREE.PerspectiveCamera(30, W / H, 0.1, 200);
  const env = envTexture(); scene.environment = env; heroScene.environment = env;
  scene.environmentIntensity = 0.45; heroScene.environmentIntensity = 0.55;

  const lights = (s, shadow) => {
    const key = new THREE.DirectionalLight(0xfffbf4, 2.6); key.position.set(-6, 9, 5.5); s.add(key);
    if (shadow) {
      key.castShadow = true; key.shadow.mapSize.set(4096, 4096); key.shadow.radius = 3;
      Object.assign(key.shadow.camera, { left: -6, right: 6, top: 8, bottom: -7, near: 1, far: 30 });
      key.shadow.bias = -0.0004; key.shadow.normalBias = 0.012;
    }
    const rim = new THREE.DirectionalLight(0xa9c2ff, 1.1); rim.position.set(6, 5, -7); s.add(rim);
    s.add(new THREE.HemisphereLight(0xd0d8ee, 0x3a2a22, 0.45));
  };
  lights(scene, true); lights(heroScene, false);

  const sky = new THREE.Mesh(new THREE.SphereGeometry(90, 32, 16), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false,
    vertexShader: 'varying vec3 p; void main(){ p=position; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0); }',
    fragmentShader: 'varying vec3 p; void main(){ vec3 d=normalize(p); float g=exp(-pow((d.y+0.02)*5.0,2.0))*exp(-d.x*d.x*9.0); gl_FragColor=vec4(vec3(0.006,0.009,0.022)+vec3(0.018,0.028,0.07)*g,1.0); }' }));
  scene.add(sky);

  const table = new THREE.Mesh(new THREE.BoxGeometry(26, 0.6, 24), new THREE.MeshStandardMaterial({ map: woodTex(), roughness: 0.5, envMapIntensity: 0.3 }));
  table.position.set(0, -0.3, 4); table.receiveShadow = true; scene.add(table);

  const glass = new THREE.MeshPhysicalMaterial({ color: 0xffffff, transmission: 1, thickness: 0.06, ior: 1.3, roughness: 0.02, envMapIntensity: 1.6, specularIntensity: 1, attenuationColor: new THREE.Color(0xdcebff), attenuationDistance: 3 });
  const cupGeo = cupGeometry();
  const rimMat = new THREE.MeshBasicMaterial({ color: 0xaac4f0, transparent: true, opacity: 0.6 });
  CX.forEach((x, c) => {
    const cup = new THREE.Mesh(cupGeo, glass); cup.position.x = x; cup.renderOrder = 2; scene.add(cup);
    const rim = new THREE.Mesh(new THREE.TorusGeometry(CUP.rTop + 0.03, 0.018, 8, 96), rimMat); rim.rotation.x = Math.PI / 2; rim.position.set(x, CUP.h + 0.03, 0); scene.add(rim);
    const foot = new THREE.Mesh(new THREE.TorusGeometry(CUP.rBot + 0.04, 0.018, 8, 96), rimMat); foot.rotation.x = Math.PI / 2; foot.position.set(x, 0.05, 0); scene.add(foot);
    // 숫자 팻말: 넘친 쌀에 묻히지 않게 깊이 검사 없이 컵 앞에 그린다
    const face = (lit) => canvasTex(640, 230, (g, w, h) => {
      g.fillStyle = lit ? '#F28C28' : '#10172c'; g.fillRect(0, 0, w, h); g.strokeStyle = lit ? '#fff7e8' : c === 2 ? '#F28C28' : '#d9cdb4'; g.lineWidth = 14; g.strokeRect(10, 10, w - 20, h - 20);
      g.fillStyle = lit ? '#10172c' : c === 2 ? '#F28C28' : '#fff7e8'; g.font = '800 128px WS'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('닷사이 ' + LABELS[c], w / 2, h / 2 + 8);
    });
    const plate = new THREE.Mesh(new THREE.PlaneGeometry(1.72, 0.62), new THREE.MeshBasicMaterial({ map: face(false), transparent: true, depthTest: false, toneMapped: false }));
    plate.userData = { off: plate.material.map, on: face(true) };
    plate.position.set(x, 0.9, CUP.rTop + 0.15); plate.renderOrder = 5; scene.add(plate); plates[c] = plate;
  });

  const geo = grainGeometry(16, 12);
  delete geo.morphAttributes.position; delete geo.morphAttributes.normal;
  aoAttr = new THREE.InstancedBufferAttribute(new Float32Array(N * 4), 4); geo.setAttribute('aAO', aoAttr);
  mesh = new THREE.InstancedMesh(geo, riceMaterial(), N); mesh.castShadow = true;   // 낱알끼리의 딱딱한 그림자는 플라스틱처럼 보여 AO 로 대신한다
   mesh.frustumCulled = false;
  const col = new THREE.Color();
  for (let i = 0; i < N; i++) { const k = 0.88 + rnd(i, 20) * 0.17; mesh.setColorAt(i, col.setRGB(k, k * 0.99, k * 0.955)); }
  scene.add(mesh);

  // 주인공 쌀알: 23 컵 더미 위, 앞쪽의 한 알
  let best = -1e9; const start = N - COUNTS[2], f0 = Math.round(5.2 * FPS);
  for (let j = start; j < N; j++) {
    const o = (f0 * N + j) * 7, x = data[o] - CX[2], y = data[o + 1], z = data[o + 2];
    if (Math.hypot(x, z) > 0.9 || y < CUP.h - 0.3 || y > 5) continue;
    const s = y + 0.7 * z - 0.25 * Math.abs(x);
    if (s > best) { best = s; heroIdx = j; }
  }
  const o = (f0 * N + heroIdx) * 7; heroP0 = new V().fromArray(data, o); heroQ0 = new Q().fromArray(data, o + 3);

  hero = new THREE.Group();
  core = new THREE.Mesh(grainGeometry(160, 112, 0.35), riceMaterial({ fine: true })); hero.add(core);
  heroScene.add(hero);
  shell = buildShell(); heroScene.add(shell);
  inner = new THREE.Mesh(grainGeometry(160, 112, 0.35), riceMaterial({ fine: true })); inner.morphTargetInfluences[0] = M23; heroScene.add(inner);
  jj = createJJ();
  glow = new THREE.Sprite(new THREE.SpriteMaterial({ map: spriteTex(), transparent: true, opacity: 0, depthWrite: false, depthTest: true, blending: THREE.AdditiveBlending })); heroScene.add(glow);

  // 깎인 가루: 깎이는 부피만큼 나온다
  const NF = 1800;
  for (let i = 0, tt = 7.15; i < NF; i++) { while (tt < 8.6 && 1 - volAt(tt) < 0.77 * (i + 0.5) / NF) tt += 0.002; born.push(tt); }
  flakes = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(1, 1), new THREE.MeshStandardMaterial({ color: 0xf0ddb4, roughness: 0.8, emissive: 0x6a5836, transparent: true, opacity: 0.85 }), NF);
  flakes.frustumCulled = false; heroScene.add(flakes);
  motes = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(1, 0), new THREE.MeshBasicMaterial({ color: 0x8fa6d8, transparent: true, opacity: 0.32 }), 90);
  motes.frustumCulled = false; heroScene.add(motes);

  const rt = (w, h, samples) => new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, samples });
  rts = { act2: rt(W, H, 4), bg: rt(W, H, 4), hero: rt(W, H, 4), a: rt(W / 4, H / 4, 0), b: rt(W / 4, H / 4, 0), half: rt(W / 2, H / 2, 0), jj: rt(W, H, 4) };
  quadCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  const vs = 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=vec4(position.xy,0.0,1.0); }';
  mats.blur = new THREE.ShaderMaterial({ vertexShader: vs, uniforms: { tex: { value: null }, dir: { value: new THREE.Vector2() } }, depthTest: false, depthWrite: false,
    fragmentShader: 'uniform sampler2D tex; uniform vec2 dir; varying vec2 vUv; void main(){ vec3 s=vec3(0.0); float ws=0.0; for(int i=-8;i<=8;i++){ float w=exp(-float(i*i)/28.0); s+=texture2D(tex,vUv+dir*float(i)).rgb*w; ws+=w; } gl_FragColor=vec4(s/ws,1.0); }' });
  mats.comp = new THREE.ShaderMaterial({ vertexShader: vs, depthTest: false, depthWrite: false,
    uniforms: { bg: { value: null }, soft: { value: null }, blurred: { value: null }, fg: { value: null }, k: { value: 0 }, next: { value: null }, push: { value: 0 }, zoom: { value: 0 }, center: { value: new THREE.Vector2(0.5, 0.5) } },
    fragmentShader: `uniform sampler2D bg, soft, blurred, fg; uniform sampler2D next; uniform float k, zoom, push; uniform vec2 center; varying vec2 vUv;
      vec3 scenePx(vec2 uv){ vec3 c = texture2D(bg,uv).rgb;
        c = mix(c, texture2D(soft,uv).rgb, clamp(k*3.0,0.0,1.0)); c = mix(c, texture2D(blurred,uv).rgb, clamp(k*1.5-0.5,0.0,1.0));
        vec3 navy = vec3(0.004,0.007,0.018);
        c = mix(c, vec3(0.008,0.012,0.030), smoothstep(0.752,0.792,uv.y));   // 위쪽: 쌀줄기가 제목 아래에서 나타남
        c = mix(c, navy, 0.985*smoothstep(0.0,1.0,k));
        vec4 f = texture2D(fg,uv); return c*(1.0-f.a) + f.rgb; }
      void main(){
        vec3 c = vec3(0.0);
        if (zoom > 0.0005) { for(int i=0;i<9;i++) c += scenePx(center + (vUv-center)*(1.0 - zoom*float(i)/8.0)); c /= 9.0; } else c = scenePx(vUv);
        if (push > 0.0) {   // 1막은 왼쪽으로 밀려나고 2막이 들어온다
          c = vec3(0.0);
          if (vUv.x + push < 1.0) c = scenePx(vUv + vec2(push, 0.0)); else c = texture2D(next, vUv - vec2(1.0 - push, 0.0)).rgb;
        }
        vec2 d = vUv-0.5; c *= 1.0 - 0.35*smoothstep(0.25,0.75,length(d*vec2(1.0,1.2)));
        gl_FragColor = vec4(c,1.0);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }` });
  mats.jj = new THREE.ShaderMaterial({ vertexShader: vs, depthTest: false, depthWrite: false, transparent: true, uniforms: { tex: { value: null } },
    fragmentShader: `uniform sampler2D tex; varying vec2 vUv; void main(){ vec4 c=texture2D(tex,vUv); if(c.a<0.004) discard; gl_FragColor=vec4(c.rgb/c.a,c.a);
      #include <colorspace_fragment>
    }` });
  quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), mats.comp);
  renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.0;
}

// 낱알 주변 이웃으로 만든 간이 AO: 방향(xyz) + 개수(w)
const cells = new Map(), pos = new Float32Array(N * 3), alive = new Uint8Array(N);
function updateAO() {
  const R = 0.3, key = (x, y, z) => (x + 100) * 1000000 + (y + 100) * 1000 + (z + 100);
  cells.clear();
  for (let j = 0; j < N; j++) if (alive[j]) { const k = key(Math.floor(pos[j * 3] / R), Math.floor(pos[j * 3 + 1] / R), Math.floor(pos[j * 3 + 2] / R)); let c = cells.get(k); if (!c) cells.set(k, c = []); c.push(j); }
  const ao = aoAttr.array;
  for (let j = 0; j < N; j++) {
    let ax = 0, ay = 0, az = 0, n = 0;
    if (alive[j]) {
      const x = pos[j * 3], y = pos[j * 3 + 1], z = pos[j * 3 + 2], cx = Math.floor(x / R), cy = Math.floor(y / R), cz = Math.floor(z / R);
      for (let a = -1; a <= 1; a++) for (let b = -1; b <= 1; b++) for (let c = -1; c <= 1; c++) for (const i of cells.get(key(cx + a, cy + b, cz + c)) || []) {
        if (i === j) continue;
        const dx = pos[i * 3] - x, dy = pos[i * 3 + 1] - y, dz = pos[i * 3 + 2] - z, d = Math.hypot(dx, dy, dz);
        if (d >= R || d < 1e-5) continue;
        const w = clamp((R - d) / 0.13); ax += dx / d * w; ay += dy / d * w; az += dz / d * w; n += w;
      }
      if (y < 0.22) { const w = clamp((0.22 - y) / 0.12) * 1.6; ay -= w; n += w; }   // 테이블 접촉
    }
    const l = Math.max(1, Math.hypot(ax, ay, az) / 1.6);
    ao[j * 4] = ax / l; ao[j * 4 + 1] = ay / l; ao[j * 4 + 2] = az / l; ao[j * 4 + 3] = Math.min(n, 12);
  }
  aoAttr.needsUpdate = true;
}

const pass = (mat, target) => { quad.material = mat; renderer.setRenderTarget(target); renderer.render(quad, quadCam); };
const dummy = new THREE.Object3D(), pa = new V(), pb = new V(), qa = new Q(), qb = new Q();
const ACT1 = 13.5;
const HERO_END = new V(1.4, CUP.h + 1.9, 1.5);
const Q_END = new Q().setFromEuler(new THREE.Euler(0.04, -0.1, 1.5, 'ZXY'));
const Y = new V(0, 1, 0);

const diveAt = (t) => inOut(prog(t, 5.25, 6.95));

function cameraAt(t, heroPos) {
  const d = diveAt(t);
  const wideTarget = new V(0, 1.8, 0.5), wideDist = 22.6 - 0.9 * prog(t, 0, 5.65);
  const endDist = 1.46 - 0.08 * prog(t, 6.95, ACT1);
  const target = wideTarget.clone().lerp(heroPos, inOut(prog(t, 5.25, 6.45)));
  const dist = Math.exp(Math.log(wideDist) * (1 - d) + Math.log(endDist) * d);
  const elev = THREE.MathUtils.degToRad(27 - 12 * d);
  camera.position.set(target.x, target.y + Math.sin(elev) * dist, target.z + Math.cos(elev) * dist);
  camera.lookAt(target);
  camera.setViewOffset(W, H, 0, 118 + 152 * d - 70 * smooth(prog(t, 8.7, 9.1)), W, H); // 끝에서 쌀알 중심을 y=690, 단면부터는 헤더 아래 y=760
  camera.updateMatrixWorld();
}

function renderAt(t) {
  const tm = Math.min(t, 7), ff = clamp(tm * FPS, 0, FR - 1.001), i0 = Math.floor(ff), a = ff - i0;   // 7초 뒤 배경도 시각만으로 정해지게
  const lift = inOut(prog(t, 5.25, 6.45)), separate = t >= 5.65;
  if (tm !== lastTm) { lastTm = tm;
    for (let j = 0; j < N; j++) {
      const o0 = (i0 * N + j) * 7, o1 = o0 + N * 7;
      const on = data[o0 + 1] !== 0;
      pa.fromArray(data, o0); pb.fromArray(data, o1); qa.fromArray(data, o0 + 3); qb.fromArray(data, o1 + 3);
      dummy.position.copy(pa).lerp(pb, a); dummy.quaternion.copy(qa).slerp(qb, a);
      alive[j] = on ? 1 : 0; dummy.position.toArray(pos, j * 3);
      dummy.scale.setScalar(on && !(j === heroIdx && t >= 5.25) ? 1 : 0);
      dummy.updateMatrix(); mesh.setMatrixAt(j, dummy.matrix);
    }
    updateAO();
  }
  const hp = heroP0.clone().lerp(HERO_END, lift); hp.y += Math.sin(Math.PI * lift) * 0.35;
  const hq = heroQ0.clone().slerp(Q_END, lift);
  hq.premultiply(qa.setFromAxisAngle(Y, 0.11 * Math.max(0, t - 6.45) - 0.3 * prog(t, 8.85, ACT1)));
  if (t >= 5.25 && !separate) { dummy.position.copy(hp); dummy.quaternion.copy(hq); dummy.scale.setScalar(1); dummy.updateMatrix(); mesh.setMatrixAt(heroIdx, dummy.matrix); }
  mesh.instanceMatrix.needsUpdate = true;
  cameraAt(t, t < 5.25 ? heroP0 : hp);

  const vol = volAt(t), s = Math.cbrt(vol), m = roundAt(vol);
  hero.visible = flakes.visible = motes.visible = separate;
  hero.position.copy(hp); hero.quaternion.copy(hq);
  core.scale.setScalar(s * CUT); core.morphTargetInfluences[0] = m; core.visible = t < 9.15;
  core.material.userData.u.uBran.value = 0.75 * smooth(prog(t, 5.95, 6.95)) * clamp((vol - 0.55) / 0.45);

  // 가루
  const toWorld = new THREE.Matrix4().compose(hp, hq, new V(1, 1, 1));
  for (let i = 0; i < born.length; i++) {
    const age = t - born[i];
    let size = 0;
    if (age > 0 && age < 0.8) {
      const u = rnd(i, 30) * 2 - 1, th = rnd(i, 31) * Math.PI * 2, r = Math.sqrt(1 - u * u);
      const sp = shape(u, r * Math.cos(th), r * Math.sin(th));
      pa.set(sp[0] * G.a, sp[1] * G.b, sp[2] * G.c).multiplyScalar(CUT * Math.cbrt(volAt(born[i]))).applyMatrix4(toWorld);
      pb.copy(pa).sub(hp).normalize();
      const v = 0.08 + rnd(i, 32) * 0.14, drag = (1 - Math.exp(-2.6 * age)) / 2.6;
      pa.addScaledVector(pb, v * drag * 1.6); pa.x += 0.05 * age * age; pa.y -= 0.12 * age * age;
      size = (0.0005 + 0.0022 * Math.pow(rnd(i, 33), 3)) * (1 - age / 0.8);
    }
    dummy.position.copy(pa); dummy.rotation.set(i + age * 7, i * 2 + age * 5, 0); dummy.scale.set(size, size * 0.62, size * 0.8); dummy.updateMatrix(); flakes.setMatrixAt(i, dummy.matrix);
  }
  flakes.instanceMatrix.needsUpdate = true;
  // 떠다니는 먼지: 화면이 완전히 멈추지 않게
  for (let i = 0; i < 90; i++) {
    const ph = rnd(i, 50) * 6.28;
    dummy.position.set(hp.x + (rnd(i, 51) - 0.5) * 0.7 + 0.015 * Math.sin(t * 0.9 + ph), hp.y + ((rnd(i, 52) + t * (0.012 + 0.02 * rnd(i, 53))) % 1 - 0.5) * 0.9, hp.z - 0.1 - rnd(i, 54) * 0.5);
    dummy.rotation.set(0, 0, 0); dummy.scale.setScalar(0.0008 + 0.0018 * rnd(i, 55)); dummy.updateMatrix(); motes.setMatrixAt(i, dummy.matrix);
  }
  motes.instanceMatrix.needsUpdate = true;

  // 단면도: 8.85초에 조각이 모여 통쌀이 되고 12.10초에 부서진다
  const gather = 1 - smooth(prog(t, 8.85, 9.3)), burst = prog(t, 12.1, 13.0);
  shell.visible = t >= 8.85 && burst < 1;
  shell.position.copy(hp);
  const turnY = -0.6 + 0.28 * prog(t, 9.0, 12.1);
  shell.quaternion.copy(camera.quaternion).multiply(qa.setFromEuler(new THREE.Euler(0.08 + 0.05 * Math.sin(t * 1.7), turnY, 1.5, 'ZXY')));
  shell.scale.setScalar(CUT);
  const u0 = shell.userData, fade = smooth(prog(t, 8.85, 9.15)) * (1 - smooth(prog(burst, 0.35, 1)));
  u0.mats.forEach((mm) => { mm.opacity = fade; mm.depthWrite = fade > 0.98; });
  const lit = smooth(prog(t, 10.86, 11.1));
  u0.protein.emissiveIntensity = 1 + lit * (1.2 + 1.0 * Math.sin(t * 9)); u0.fat.emissiveIntensity = 1 + lit * (1.2 + 1.0 * Math.sin(t * 9 + 2));
  drops.forEach((d) => {
    const q = d.userData, beat = lit * Math.sin(t * 11 + q.ph);
    d.scale.set(q.size * (1 + 0.28 * beat), q.size * (1 - 0.2 * beat), q.size * q.z);
    d.position.copy(q.p); d.position.x += 0.0016 * lit * Math.sin(t * 7 + q.ph); d.position.y += 0.0016 * lit * Math.cos(t * 8 + q.ph);
  });
  sectors.forEach((p, i) => {
    const out = 0.09 * gather * (0.6 + rnd(i, 60)) + (1 - Math.pow(1 - burst, 3)) * (0.06 + 0.1 * rnd(i, 61));
    const ang = (rnd(i, 62) - 0.5) * (6 * burst + 2 * gather), axis = pb.set(rnd(i, 63) - 0.5, rnd(i, 64) - 0.5, rnd(i, 65) - 0.5).normalize();
    p.quaternion.setFromAxisAngle(axis, ang);
    p.position.copy(p.userData.mid).applyQuaternion(p.quaternion).negate().add(p.userData.mid).addScaledVector(p.userData.dir, out);
    p.position.y -= 0.07 * burst * burst;
    p.visible = !(p.userData.core && burst > 0);
  });
  // 부서진 뒤 남는 맑은 흰 쌀
  inner.visible = t >= 12.1;
  inner.position.copy(hp); inner.quaternion.copy(shell.quaternion);
  inner.scale.setScalar(S23).multiplyScalar(CUT * (1 + 0.16 * smooth(burst) + 0.05 * Math.sin(Math.PI * prog(t, 12.1, 12.4))));
  inner.rotateY(0.5 * prog(t, 12.1, ACT1));
  glow.position.copy(hp).addScaledVector(pa.copy(camera.position).sub(hp).normalize(), -0.15);
  glow.scale.setScalar(0.34 + 0.012 * Math.sin(t * 3));
  glow.material.opacity = 0.14 * smooth(prog(t, 8.6, 8.85)) + 0.34 * smooth(prog(t, 12.15, 12.65));

  plates.forEach((p, c) => {
    const [a, b] = c === 2 ? [0.42, 1.5] : c === 0 ? [1.82, 2.8] : [99, 99];
    p.material.map = t >= a && t < b ? p.userData.on : p.userData.off;
    p.scale.setScalar(1 + (t >= a && t < b ? 0.14 : 0) + 0.3 * Math.sin(Math.PI * prog(t, a, a + 0.3)));
    p.renderOrder = t >= a && t < b ? 6 : 5;
  });
  const k = smooth(prog(t, 5.4, 6.35));
  // 째리: 전용 장면·고정 카메라. 휴대폰(HTML) 위에도 올라가야 하므로 별도 2D 캔버스로 옮긴다.
  const half = G.b * CUT * Math.cbrt(vol) * 2523;
  jjCtx.pose = poseAt(t, { env: window.__BAKE.env, sandEdge: [540 - half - 38, 760], tapPoint: [352, 870], sackTo: act2.sackTo, sackK: act2.sackK });
  jj.update(jjCtx.pose, t);
  renderer.setRenderTarget(rts.jj); renderer.setClearColor(0x000000, 0); renderer.clear(); renderer.render(jj.scene, jj.camera);
  mats.jj.uniforms.tex.value = rts.jj.texture;
  renderer.setRenderTarget(null); renderer.clear(); pass(mats.jj, null);
  jjCtx.clearRect(0, 0, W, H); jjCtx.drawImage(renderer.domElement, 0, 0);

  const push = inOut(prog(t, 13.05, 13.45)), u = mats.comp.uniforms;
  if (push < 1) {
    renderer.setRenderTarget(rts.bg); renderer.setClearColor(0x000000, 1); renderer.render(scene, camera);
    renderer.setRenderTarget(rts.hero); renderer.setClearColor(0x000000, 0); renderer.clear(); heroScene.visible = separate; renderer.render(heroScene, camera);
    if (k > 0) {
    const blur = (src, dst, x, y) => { mats.blur.uniforms.tex.value = src.texture; mats.blur.uniforms.dir.value.set(x, y); pass(mats.blur, dst); };
    blur(rts.bg, rts.half, 1.2 / W, 0); blur(rts.half, rts.a, 0, 1.4 / H);
    blur(rts.a, rts.b, 5 / W, 0); blur(rts.b, rts.a, 0, 5 / H); blur(rts.a, rts.b, 3 / W, 0); blur(rts.b, rts.a, 0, 3 / H);
    blur(rts.bg, rts.b, 3 / W, 0); blur(rts.b, rts.half, 0, 3 / H);
  }
  }
  if (push > 0) { act2.update(t); renderer.setRenderTarget(rts.act2); renderer.setClearColor(0x000000, 1); renderer.clear(); renderer.render(act2.scene, act2.camera); }
  u.bg.value = rts.bg.texture; u.soft.value = rts.half.texture; u.blurred.value = rts.a.texture; u.fg.value = rts.hero.texture; u.next.value = rts.act2.texture;
  u.k.value = k; u.push.value = push;
  u.zoom.value = push > 0 ? 0 : Math.min(0.022, (diveAt(t + 0.02) - diveAt(t - 0.02)) / 0.04 * 0.015);
  pass(mats.comp, null);
  overlay(t, vol, jjCtx.pose);
}

const $ = (id) => document.getElementById(id);
function project(v) { const p = v.clone().project(camera); return [(p.x + 1) / 2 * W, (1 - p.y) / 2 * H]; }
const show = (id, o) => { $(id).style.opacity = o; };
const span = (t, a, b, f = 0.15) => prog(t, a, a + f) * (1 - prog(t, b - f, b));
const pop = (id, t, a, b, extra = '') => { show(id, span(t, a, b, 0.08)); $(id).style.transform = `${extra} scale(${popIn(t, a)})`; };
const lerp = (a, b, u) => a + (b - a) * u;

// 휴대폰: 캡처 원본(1079px)을 CSS 크기로만 확대해 선명하게 둔다
function phone(t) {
  const el = $('phonewrap'); el.style.opacity = t >= 40.85 ? 1 : 0;
  if (t < 40.85) { $('cta').style.opacity = 0; $('tap').style.opacity = 0; return; }
  const tap1 = 41.9, tap2 = 44.1;
  let img, w, left, top, sy, h;
  if (t < 42.86) { img = 0; w = 580; left = 362; top = 448; h = 664; sy = 40 * inOut(prog(t, 41.3, 42.86)); }
  else if (t < 44.38) { img = 1; const u = inOut(prog(t, 42.86, 43.4)); w = lerp(600, 750, u); left = lerp(340, 226, u); top = 448; h = 664; sy = lerp(0, 205, u) + 25 * prog(t, 43.4, 44.38); }
  else { img = 2; const u = inOut(prog(t, 44.38, 44.75)), v = inOut(prog(t, 46.45, 46.95));
    w = lerp(lerp(620, 880, u), 430, v); left = lerp(lerp(230, 100, u), 325, v); top = lerp(448, 438, v); h = lerp(664, 448, v);
    sy = lerp(lerp(1290, 1335, u), 1875, inOut(prog(t, 45.5, 46.35))); sy = lerp(sy, 1335, v); }
  const s = w / 1079, rise = (1 - inOut(prog(t, 40.95, 41.35))) * 820, swap = Math.max(1 - prog(t, 42.86, 43.0), 0);
  const ph = $('phone'), bez = 14 * Math.min(1, w / 600);
  Object.assign(ph.style, { left: `${left - bez}px`, top: `${top - bez + rise - 420}px`, width: `${w + bez * 2}px`, height: `${h + bez * 2}px`, padding: `${bez}px`, borderRadius: `${54 * Math.min(1, w / 600)}px` });
  // 기울기: 들어올 때 크게, 읽을 때는 거의 바로 세운다
  const tilt = lerp(-3, -0.6, inOut(prog(t, 42.86, 43.4))) + 0.25 * Math.sin(t * 2.2) * prog(t, 46.9, 47.2);
  ph.style.transform = `rotate(${tilt}deg)`;
  $('screen').style.width = `${w}px`; $('screen').style.height = `${h}px`; $('screen').style.borderRadius = `${40 * Math.min(1, w / 600)}px`;
  ['s0', 's1', 's2'].forEach((id, k) => { const m = $(id); m.style.display = k === img ? 'block' : 'none'; m.style.width = `${w}px`; m.style.top = `${-sy * s}px`; });
  const box = (id, on, x0, y0, x1, y1) => { const b = $(id); b.style.opacity = on; Object.assign(b.style, { left: `${x0 * s}px`, top: `${(y0 - sy) * s}px`, width: `${(x1 - x0) * s}px`, height: `${(y1 - y0) * s}px` }); };
  // 검색창 / 후나바쿠미 줄 테두리
  if (img === 0) box('hl', prog(t, 41.5, 41.7), 40, 543, 1037, 715);
  else if (img === 1) box('hl', prog(t, 43.2, 43.4), 44, 262, 1036, 686);
  else box('hl', 0, 0, 0, 1, 1);
  const ROWS = [[1546, 1690], [1691, 1836], [1837, 2017], [2019, 2162], [2164, 2309], [2568, 2709]];
  const at = [44.85, 45.1, 45.35, 45.6, 45.85, 46.1];
  let r = -1; at.forEach((a, k) => { if (t >= a) r = k; });
  if (img === 2 && r >= 0 && t < 46.45) box('row', 1, 30, ROWS[r][0], 1049, ROWS[r][1]); else box('row', 0, 0, 0, 1, 1);
  // 손가락 터치 물결
  const tp = [[tap1, 412, 790], [tap2, 372, 752]].find(([a]) => t >= a && t < a + 0.45), rp = $('tap');
  rp.style.opacity = tp ? 1 - (t - tp[0]) / 0.45 : 0;
  if (tp) { const d = 40 + 420 * (t - tp[0]); Object.assign(rp.style, { left: `${tp[1] - d / 2}px`, top: `${tp[2] - d / 2}px`, width: `${d}px`, height: `${d}px` }); }
  pop('cta', t, 46.9, 99);
}

function overlay2(t, pose) {
  // 헤더 제목
  const title = t < 24.62 ? '맛도 <b>2배</b> 더 좋을까?' : t < 41 ? '2배가 아니라, <b>다른 맛</b>!' : '파는 곳마다 <b>다른 가격</b>';
  const t1 = $('t1'); if (t1.dataset.v !== title) { t1.dataset.v = title; t1.innerHTML = title; t1.style.fontSize = t < 24.62 ? '112px' : '96px'; }
  t1.style.transform = t >= 41 ? `scale(${0.7 + 0.3 * popIn(t, 41)})` : t >= 24.62 ? `scale(${0.6 + 0.4 * popIn(t, 24.62)})` : 'none';
  $('names').style.display = t < 41 ? 'flex' : 'none';
  show('logo', t >= 41 ? prog(t, 41, 41.15) : 0);
  pop('xmark', t, 5.9, 7.15);
  pop('price45', t, 19.16, 20.12); pop('price23', t, 19.22, 20.12);
  show('note4', span(t, 16.2, 19.98)); show('note8', span(t, 37.7, 40.95)); show('note9', span(t, 42.86, 51));
  // 맛 지도
  show('map', span(t, 26.1, 40.95, 0.2));
  [['m45', 26.2], ['m39', 30.25], ['m23', 33.25]].forEach(([id, a]) => { const el = $(id); el.classList.toggle('on', t >= a); el.style.transform = `translate(-50%,0) scale(${1 + 0.35 * hop(t, a, a + 0.35) + (t > 37.4 ? 0.2 * hop(t, 37.4, 37.75) : 0)})`; });
  $('map').classList.toggle('full', t >= 37.4);
  phone(t);
}

const hop = (t, a, b) => Math.sin(Math.PI * prog(t, a, b));

// [시작, 문구] — 다음 자막이 시작할 때까지 보인다
const SUBS = [[0, '<b>닷사이 23!</b>'], [1.58, '<b>닷사이 45</b>보다'], [2.8, '<b>2배 넘게</b><br>비싼데'], [4.02, '맛도 <b>2배</b><br>더 좋을까요?'],
  [5.5, '이 숫자는<br><b>맛 점수</b>가 아니라'], [7.28, '쌀을 <b>깎고</b><br><b>남긴 비율</b>이에요'], [8.85, '<b>왜</b> 깎냐고요?'], [9.84, '쌀 바깥쪽에<br>많은'],
  [10.86, '<b>단백질이랑</b><br><b>지방</b>이'], [12.1, '<b>잡맛</b>을<br>내거든요'],
  [13.25, '많이 깎을수록<br>맛은 <b>맑아져요</b>'], [15.5, '대신 <b>닷사이 23</b>은'], [17.02, '쌀이 닷사이 45의<br><b>두 배 가까이</b> 들어서'], [19.16, '<b>더 비싸고요</b>'],
  [20.05, '근데 <b>너무 깎으면</b>'], [21.4, '맛이 <b>허전해지기도</b><br>한대요'], [23.02, '그래서 <b>2배 더</b><br><b>맛있는 게</b> 아니라'], [24.62, '맛이 <b>다른</b> 거예요'],
  [26.08, '<b>닷사이 45</b>는<br>제일 <b>진해요</b>'], [27.9, '과일 향에,<br><b>묵직한 감칠맛</b>'], [30.17, '<b>닷사이 39</b>는<br>그 <b>중간</b>'], [31.82, '<b>부드럽고</b><br><b>가벼워요</b>'],
  [33.15, '<b>닷사이 23</b>은<br>제일 <b>맑아요</b>'], [35.66, '<b>깨끗한 단맛</b>이<br>오래 남고요'], [37.56, '여러분은<br><b>진한 45</b>, <b>맑은 23</b>'], [39.88, '<b>어느 쪽</b>이에요?'],
  [41.0, '가격도<br><b>파는 곳마다</b> 달라요'], [42.86, '<b>닷사이 39</b><br><b>후나바쿠미</b>도'], [44.38, '판매처 7곳<br>가격이 <b>한눈에</b>'], [46.49, '사기 전에, <b>술째리고</b><br>앱에서 비교!']];
const popIn = (t, a) => { const x = prog(t, a, a + 0.22); return 1 + 2.4 * (x - 1) ** 3 + 1.4 * (x - 1) ** 2; };
function overlay(t, vol, pose) {
  let i = 0; while (i < SUBS.length - 1 && SUBS[i + 1][0] <= t) i++;
  const sub = $('sub');
  if (sub.dataset.i !== String(i)) {
    sub.dataset.i = i; const el = $('subt'); el.innerHTML = SUBS[i][1];
    // 한 줄 84~78, 두 줄 72~66 안에서 말풍선에 맞춘다
    let size = SUBS[i][1].includes('<br>') ? 72 : 84; const min = size - 6;
    el.style.fontSize = `${size}px`;
    while (size > min && el.offsetWidth > 600) el.style.fontSize = `${--size}px`;
  }
  // 0초 프레임에도 첫 자막이 보이게 첫 자막은 튀지 않는다
  sub.style.transform = `scale(${i ? 0.6 + 0.4 * popIn(t, SUBS[i][0]) : 1 + 0.08 * hop(t, 0.3, 0.55)})`;
  // 꼬리는 째리 머리를 따라간다
  const jc = [172 + pose.at[0], 1530 + pose.at[1] - 231 - pose.lift * 0.586];
  const bx = Math.max(318, Math.min(950, jc[0])), by = Math.max(1332, Math.min(1540, jc[1]));
  const onTop = jc[1] < 1300 && jc[0] > 300;
  const base = onTop ? [Math.max(380, Math.min(890, bx)), 1334] : [320, Math.max(1374, Math.min(1496, by))];
  const dx = jc[0] - base[0], dy = jc[1] - base[1], L = Math.hypot(dx, dy) || 1, reach = Math.max(34, Math.min(onTop ? 130 : 62, L - 146));
  const tip = [base[0] + dx / L * reach, base[1] + dy / L * reach], n = [-dy / L * 26, dx / L * 26];
  $('tail').setAttribute('d', `M${base[0] + n[0]} ${base[1] + n[1]}L${tip}L${base[0] - n[0]} ${base[1] - n[1]}Z`);
  show('note', prog(t, 1.6, 1.75) * (1 - prog(t, 5.05, 5.2)));
  overlay2(t, pose);
  [['p45', 0, 2.86], ['p23', 2, 3.02]].forEach(([id, c, at]) => {
    const [x, y] = project(new V(CX[c], CUP.h + (c === 2 ? 1.0 : 0.55), 0.6)), el = $(id);
    el.style.left = `${x}px`; el.style.top = `${Math.max(478, y)}px`;
    el.style.transform = `translate(-50%,-50%) scale(${popIn(t, at)})`; el.style.opacity = t >= at ? 1 - prog(t, 3.95, 4.05) : 0;
  });
  const num = 1 - prog(t, 8.7, 8.85);
  show('pct', prog(t, 7.05, 7.2) * num);
  $('pctn').textContent = Math.round(vol * 100) + '%';
  show('slots', prog(t, 7.05, 7.2) * num);
  [['s45', 7.62], ['s39', 8.02], ['s23', 8.6]].forEach(([id, at]) => {
    $(id).classList.toggle('on', t >= at); $(id).style.transform = `scale(${1 + 0.14 * hop(t, at, at + 0.25)})`; });
  // 이름표: 긴 단면의 바깥층을 가리킨다
  const o = prog(t, 10.86, 11.05);
  shell.updateMatrixWorld();
  const to = project(new V(...cutPt(1.0, 0, 0.81)).applyMatrix4(shell.matrixWorld));
  const l = $('l1'), dot = $('l1d'), lo = o * (1 - prog(t, 12.1, 12.3));
  l.setAttribute('x1', 250); l.setAttribute('y1', 492); l.setAttribute('x2', to[0]); l.setAttribute('y2', to[1]); l.style.opacity = lo;
  dot.setAttribute('cx', to[0]); dot.setAttribute('cy', to[1]); dot.style.opacity = lo;
  show('tag1', o * (1 - prog(t, 13.05, 13.15)));
  $('taste').style.display = t >= 12.1 ? 'inline' : 'none';
  $('tag1').style.transform = `scale(${1 + 0.1 * hop(t, 12.1, 12.35)})`;
}

let built = false;
window.addEventListener('hf-seek', (e) => { if (built) renderAt(e.detail.time); else e.detail.waitUntil?.(ready.then(() => renderAt(e.detail.time))); });
const ready = (async () => {
  const f = new FontFace('WS', 'url(fonts/WantedSans-ExtraBold.otf)', { weight: '800' }); document.fonts.add(await f.load());
  build(); jjCtx = document.getElementById('jjc').getContext('2d'); act2 = createAct2(renderer);
  await Promise.all([...document.images].map((m) => m.decode()));
  built = true; renderAt(0);
  window.__debug = { heroIdx, counts: COUNTS };
})();
window.__hf = window.__hf || {}; window.__hf.buildReady = window.__hf.buildReady || {}; window.__hf.buildReady.scene = ready;
