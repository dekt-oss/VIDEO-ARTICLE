// 13초 뒤의 3D 무대. 한 세계에 자리 넷(맑은 쌀 · 저울 · 휑한 상 · 잔)을 x 로 늘어놓고 카메라가 옮겨 다닌다.
// 모든 것은 시각 t 만으로 정해진다.
import * as THREE from 'three';
import { G, rnd, shape } from './common.js';
import { makeSack } from './sack.js';

const W = 1080, H = 1920, V = THREE.Vector3, TAU = Math.PI * 2;
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const prog = (t, a, b) => clamp((t - a) / (b - a));
const ease = (x) => x * x * x * (x * (x * 6 - 15) + 10);
const back = (x) => 1 + 2.4 * (x - 1) ** 3 + 1.4 * (x - 1) ** 2;
const lerp = (a, b, u) => a + (b - a) * u;
const hop = (t, a, b) => Math.sin(Math.PI * prog(t, a, b));
const XA = 0, XB = 14, XC = 28, XD = 42;

function tex(w, h, draw) {
  const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
}
const plate = (lines, w, h, accent) => new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ toneMapped: false, transparent: true, depthTest: false,
  map: tex(Math.round(w * 400), Math.round(h * 400), (g, cw, ch) => {
    g.fillStyle = accent ? '#F28C28' : '#10172c'; g.fillRect(0, 0, cw, ch); g.strokeStyle = '#FFF7E8'; g.lineWidth = 12; g.strokeRect(6, 6, cw - 12, ch - 12);
    g.fillStyle = accent ? '#10172c' : '#FFF7E8'; g.textAlign = 'center'; g.textBaseline = 'middle';
    const fs = ch / (lines.length + 0.55);
    lines.forEach((s, i) => { g.font = `800 ${fs}px WS`; g.fillText(s, cw / 2, ch / 2 + (i - (lines.length - 1) / 2) * fs * 1.08 + fs * 0.06); });
  }) }));
const soft = () => tex(256, 256, (g) => { const r = g.createRadialGradient(128, 128, 0, 128, 128, 128); r.addColorStop(0, 'rgba(255,255,255,1)'); r.addColorStop(0.4, 'rgba(255,255,255,.35)'); r.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = r; g.fillRect(0, 0, 256, 256); });
const addMat = (color, opacity) => new THREE.MeshBasicMaterial({ color, transparent: true, opacity, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, toneMapped: false });
// 유리·술: 가장자리(프레넬)만 진해지는 거의 투명한 재질
const clear = (color, base, edge) => new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide,
  uniforms: { c: { value: new THREE.Color(color) }, a: { value: base }, e: { value: edge } },
  vertexShader: 'varying vec3 n, v; void main(){ vec4 p=modelViewMatrix*vec4(position,1.0); n=normalize(normalMatrix*normal); v=-p.xyz; gl_Position=projectionMatrix*p; }',
  fragmentShader: 'uniform vec3 c; uniform float a, e; varying vec3 n, v; void main(){ float f=pow(1.0-abs(dot(normalize(n),normalize(v))),2.2); gl_FragColor=vec4(c*(0.75+f*0.9), a+e*f); }' });

const BOWL = [[0.07, 0.62], [0.24, 0.7], [0.42, 0.86], [0.52, 1.08], [0.55, 1.3], [0.53, 1.55], [0.48, 1.8], [0.45, 1.95]];
const radiusAt = (y) => { if (y <= BOWL[0][1]) return BOWL[0][0]; for (let i = 1; i < BOWL.length; i++) if (y <= BOWL[i][1]) { const [r0, y0] = BOWL[i - 1], [r1, y1] = BOWL[i]; return lerp(r0, r1, (y - y0) / (y1 - y0)); } return BOWL.at(-1)[0]; };
const NS = 72, NR = 10, NW = 10, Y0 = 0.66, LEVEL = 1.42;

function makeGlass(name) {
  const g = new THREE.Group();
  const pts = [[0.001, 0.02], [0.42, 0.03], [0.4, 0.06], [0.07, 0.1], [0.045, 0.18], [0.045, 0.56], ...BOWL].map(([x, y]) => new THREE.Vector2(x, y));
  const shell = new THREE.Mesh(new THREE.LatheGeometry(pts, 72), clear(0xbfd8ff, 0.07, 0.7)); shell.renderOrder = 4; g.add(shell);
  const line = new THREE.MeshBasicMaterial({ color: 0xd8e8ff, transparent: true, opacity: 0.85, toneMapped: false });
  for (const [r, y] of [[0.45, 1.95], [0.42, 0.045]]) { const m = new THREE.Mesh(new THREE.TorusGeometry(r, 0.012, 8, 96), line); m.rotation.x = Math.PI / 2; m.position.y = y; g.add(m); }
  for (const [th, w] of [[-0.75, 0.035], [0.95, 0.016]]) {   // 빛줄기
    const c = new THREE.CatmullRomCurve3(BOWL.slice(2, 7).map(([r, y]) => new V(Math.sin(th) * r * 1.01, y, Math.cos(th) * r * 1.01)));
    const m = new THREE.Mesh(new THREE.TubeGeometry(c, 24, w, 6), addMat(0xffffff, 0.55)); m.renderOrder = 5; g.add(m);
  }
  const geo = () => { const b = new THREE.BufferGeometry(), idx = [];
    const rows = NW + 1 + NR;
    for (let j = 0; j < rows; j++) for (let i = 0; i < NS; i++) { const a = j * NS + i, c = j * NS + (i + 1) % NS; if (j < rows - 1) idx.push(a, c, a + NS, c, c + NS, a + NS); }
    b.setIndex(idx); b.setAttribute('position', new THREE.BufferAttribute(new Float32Array(rows * NS * 3), 3)); return b; };
  const liquid = new THREE.Mesh(geo(), clear(0xe8f2ff, 0.2, 0.5)); liquid.renderOrder = 2; liquid.frustumCulled = false; g.add(liquid);
  const surf = new THREE.Mesh(new THREE.BufferGeometry(), addMat(0xbfd6ff, 0.22)); surf.renderOrder = 3; surf.frustumCulled = false;
  { const idx = []; for (let j = 0; j < NR; j++) for (let i = 0; i < NS; i++) { const a = j * NS + i, c = j * NS + (i + 1) % NS; idx.push(a, c, a + NS, c, c + NS, a + NS); }
    surf.geometry.setIndex(idx); surf.geometry.setAttribute('position', new THREE.BufferAttribute(new Float32Array((NR + 1) * NS * 3), 3)); surf.geometry.setAttribute('color', new THREE.BufferAttribute(new Float32Array((NR + 1) * NS * 3), 3)); surf.material.vertexColors = true; }
  g.add(surf);
  const dot = new THREE.SphereGeometry(1, 8, 6), edge = new THREE.InstancedMesh(dot, new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.6, toneMapped: false }), NS * 3);
  edge.renderOrder = 6; edge.frustumCulled = false; g.add(edge);
  const label = plate(['닷사이 ' + name], 0.98, 0.3, false); label.position.set(0, 0.47, 0.62); label.renderOrder = 9; g.add(label);
  const d = new THREE.Object3D();
  // h(rho 0~1, theta) = 수면 높이 변위
  g.userData.fill = (fill, h, thick) => {
    const top = Y0 + (LEVEL - Y0) * fill, y = (rho, th) => top + h(rho, th) * Math.min(1, fill * 1.5);
    const vis = fill > 0.02; liquid.visible = surf.visible = edge.visible = vis;
    if (!vis) return;
    const lp = liquid.geometry.attributes.position, sp = surf.geometry.attributes.position, sc = surf.geometry.attributes.color;
    for (let i = 0; i < NS; i++) {
      const th = i / NS * TAU, c = Math.cos(th), s = Math.sin(th), ye = y(1, th);
      for (let j = 0; j <= NW; j++) { const yy = lerp(Y0, ye, j / NW), r = radiusAt(yy) * 0.965; lp.setXYZ(j * NS + i, c * r, yy, s * r); }
      for (let j = 0; j < NR; j++) { const rho = 1 - (j + 1) / NR, r = radiusAt(ye) * 0.965 * Math.max(0.001, rho); lp.setXYZ((NW + 1 + j) * NS + i, c * r, y(rho, th), s * r); }
      for (let j = 0; j <= NR; j++) {
        const rho = j / NR, r = radiusAt(ye) * 0.96 * Math.max(0.001, rho), yy = y(rho, th);
        sp.setXYZ(j * NS + i, c * r, yy, s * r);
        const k = clamp(0.55 + (yy - top) * 7);   // 물마루는 밝게, 골은 어둡게
        sc.setXYZ(j * NS + i, k, k, k);
      }
    }
    lp.needsUpdate = sp.needsUpdate = sc.needsUpdate = true; liquid.geometry.computeVertexNormals();
    for (let i = 0; i < NS * 3; i++) {
      const th = i / (NS * 3) * TAU, ye = y(1, th), r = radiusAt(ye) * 0.97;
      d.position.set(Math.cos(th) * r, ye, Math.sin(th) * r); d.scale.setScalar(thick); d.updateMatrix(); edge.setMatrixAt(i, d.matrix);
    }
    edge.instanceMatrix.needsUpdate = true;
  };
  return g;
}

function fruitSlice(kind) {
  const g = new THREE.Group(), std = (color, e = 0.25) => new THREE.MeshStandardMaterial({ color, roughness: 0.55, emissive: color, emissiveIntensity: e });
  const extrude = (sh, color, depth, z = 0) => { const m = new THREE.Mesh(new THREE.ExtrudeGeometry(sh, { depth, bevelThickness: 0.015, bevelSize: 0.012, bevelSegments: 2, curveSegments: 32 }), std(color)); m.position.z = z - depth / 2; g.add(m); return m; };
  if (kind === 'pear') {
    const pear = (k) => { const s = new THREE.Shape(); s.moveTo(0, -0.3 * k); s.bezierCurveTo(0.3 * k, -0.3 * k, 0.28 * k, 0.02 * k, 0.12 * k, 0.1 * k); s.bezierCurveTo(0.08 * k, 0.2 * k, 0.1 * k, 0.3 * k, 0, 0.3 * k); s.bezierCurveTo(-0.1 * k, 0.3 * k, -0.08 * k, 0.2 * k, -0.12 * k, 0.1 * k); s.bezierCurveTo(-0.28 * k, 0.02 * k, -0.3 * k, -0.3 * k, 0, -0.3 * k); return s; };
    extrude(pear(1), 0xb9c43a, 0.08); extrude(pear(0.86), 0xfff2c4, 0.1, 0.005);
    for (const x of [-0.035, 0.035]) { const m = new THREE.Mesh(new THREE.SphereGeometry(0.022, 10, 8), std(0x5a3010)); m.position.set(x, -0.08, 0.075); m.scale.y = 1.7; g.add(m); }
    const stem = new THREE.Mesh(new THREE.CylinderGeometry(0.014, 0.014, 0.13), std(0x6a4418)); stem.position.set(0.02, 0.35, 0); stem.rotation.z = -0.35; g.add(stem);
  } else {
    const half = (r) => { const s = new THREE.Shape(); s.moveTo(-r, 0); s.absarc(0, 0, r, Math.PI, TAU, false); s.lineTo(-r, 0); return s; };
    extrude(half(0.36), 0x3f9a3c, 0.1); extrude(half(0.31), 0xd9ea9a, 0.115); extrude(half(0.27), 0xffa54a, 0.13);
    g.children.forEach((m) => { m.position.y += 0.14; });
    for (let i = 0; i < 5; i++) { const m = new THREE.Mesh(new THREE.SphereGeometry(0.018, 8, 6), std(0xfff0c8)); m.position.set((i - 2) * 0.07, 0.09 - 0.02 * (2 - Math.abs(i - 2)), 0.085); m.scale.y = 1.6; g.add(m); }
  }
  return g;
}

export function createAct2(renderer) {
  const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(30, W / H, 0.1, 200);
  const amb = new THREE.HemisphereLight(0xd0d8ee, 0x3a2a22, 0.9); scene.add(amb);
  const key = new THREE.DirectionalLight(0xfffbf4, 2.0); key.position.set(-5, 8, 6); scene.add(key);
  const rimL = new THREE.DirectionalLight(0xa9c2ff, 0.9); rimL.position.set(5, 4, -6); scene.add(rimL);
  const sky = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ depthWrite: false, depthTest: false, uniforms: { glow: { value: new THREE.Color() }, t: { value: 0 } },
    vertexShader: 'varying vec2 u; void main(){ u=uv; gl_Position=vec4(position.xy,0.999,1.0); }',
    fragmentShader: `uniform vec3 glow; uniform float t; varying vec2 u;
      void main(){ vec2 d=(u-vec2(0.5,0.6))*vec2(1.0,1.45); float g=exp(-dot(d,d)*9.0);
        float ray=0.5+0.5*sin(atan(d.y,d.x)*14.0+t*0.5);
        gl_FragColor=vec4(vec3(0.004,0.007,0.018)+glow*g*(0.85+0.3*ray),1.0); }` }));
  sky.frustumCulled = false; sky.renderOrder = -10; scene.add(sky);
  const floorTex = tex(1024, 256, (g, w, h) => {
    g.fillStyle = '#4a2516'; g.fillRect(0, 0, w, h);
    for (let i = 0; i < 260; i++) { g.strokeStyle = rnd(i, 1) > 0.3 ? 'rgba(30,10,2,.35)' : 'rgba(230,150,90,.14)'; g.lineWidth = 1 + rnd(i, 2) * 3; const y = rnd(i, 3) * h; g.beginPath(); for (let x = 0; x <= w; x += 32) g.lineTo(x, y + Math.sin(x * 0.012 + i) * 5); g.stroke(); }
  });
  floorTex.wrapS = THREE.RepeatWrapping; floorTex.repeat.x = 5;
  const floor = new THREE.Mesh(new THREE.BoxGeometry(70, 0.3, 4.4), new THREE.MeshStandardMaterial({ map: floorTex, roughness: 0.55 }));
  floor.position.set(21, -0.15, -0.3); scene.add(floor);
  const std = (color, o = {}) => new THREE.MeshStandardMaterial({ color, roughness: 0.5, ...o });
  const mesh = (geo, mat, parent = scene, x = 0, y = 0, z = 0) => { const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); parent.add(m); return m; };
  const softTex = soft();
  const halo = (color, size, x, y, z, op) => { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: softTex, color, transparent: true, opacity: op, depthWrite: false, blending: THREE.AdditiveBlending })); s.position.set(x, y, z); s.scale.setScalar(size); scene.add(s); return s; };

  // ---- A. 맑아진 둥근 쌀 + 물결
  const riceGeo = new THREE.SphereGeometry(1, 128, 96);
  { const p = riceGeo.attributes.position, col = new Float32Array(p.count * 3), r = Math.cbrt(G.a * G.b * G.c);
    for (let i = 0; i < p.count; i++) {
      const u = [p.getX(i), p.getY(i), p.getZ(i)], s = shape(...u, 0.35);
      const v = [G.a, G.b, G.c].map((g, k) => s[k] * g / r);
      p.setXYZ(i, ...v);
      const groove = Math.pow(0.5 + 0.5 * Math.cos(Math.atan2(u[2], u[1]) * 9), 8) * (1 - u[0] * u[0]);
      const k = (0.9 + 0.07 * rnd(i, 3)) * (1 - 0.1 * groove); col.set([k, k, k * 0.98], i * 3);
    }
    riceGeo.setAttribute('color', new THREE.BufferAttribute(col, 3)); riceGeo.computeVertexNormals(); }
  const pearlMat = std(0xffffff, { vertexColors: true, roughness: 0.32, emissive: 0x2c3448 });
  pearlMat.onBeforeCompile = (sh) => { sh.fragmentShader = sh.fragmentShader.replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
    float f = pow(1.0 - abs(dot(normal, normalize(vViewPosition))), 2.0);
    totalEmissiveRadiance += vec3(0.25,0.5,0.95) * f * 0.9;
    diffuseColor.rgb *= mix(1.15, 0.72, f);`); };
  const pearl = mesh(riceGeo, pearlMat, scene, XA, 1.35, 0);
  const pearlHalo = halo(0x6fa8ff, 4.6, XA, 1.35, -0.6, 0.45);
  const ripples = Array.from({ length: 6 }, () => mesh(new THREE.RingGeometry(0.965, 1, 128), addMat(0xbfe0ff, 0), scene, XA, 0.03, 0));
  ripples.forEach((m) => { m.rotation.x = -Math.PI / 2; });
  const twinkle = Array.from({ length: 14 }, (_, i) => mesh(new THREE.OctahedronGeometry(1), addMat(0xffffff, 0.9)));

  // ---- B. 양팔저울
  const gold = std(0xd8a04a, { metalness: 0.55, roughness: 0.3, emissive: 0x3a2606 });
  const scale = new THREE.Group(); scale.position.x = XB; scene.add(scale);
  mesh(new THREE.CylinderGeometry(0.55, 0.65, 0.14, 48), gold, scale, 0, 0.07, -0.25);
  mesh(new THREE.CylinderGeometry(0.06, 0.09, 2.15, 24), gold, scale, 0, 1.15, -0.25);
  const beam = new THREE.Group(); beam.position.set(0, 2.22, -0.25); scale.add(beam);
  mesh(new THREE.BoxGeometry(2.56, 0.08, 0.1), gold, beam); mesh(new THREE.SphereGeometry(0.11, 20, 16), gold, beam);
  const pans = [-1, 1].map((s) => {
    const p = new THREE.Group(); scale.add(p);
    mesh(new THREE.CylinderGeometry(0.72, 0.62, 0.09, 48), gold, p);
    for (const x of [-0.64, 0.64]) { const len = Math.hypot(x, 1.3); const c = mesh(new THREE.CylinderGeometry(0.012, 0.012, len, 8), gold, p, x / 2, 0.65, 0); c.rotation.z = Math.atan2(x, 1.3); }
    const tag = plate(s < 0 ? ['닷사이 45', '쌀 100'] : ['닷사이 23', '쌀 196'], 1.2, 0.66, s > 0); tag.position.set(0, -0.37, 0.75); tag.renderOrder = 9; p.add(tag);
    return p;
  });
  const sackAt = (parent, x, y, s) => { const k = makeSack(); k.scale.setScalar(0.0056 * s); k.position.set(x, y + 72 * 0.0056 * s, 0); parent.add(k); return k; };
  sackAt(pans[0], 0, 0.05, 1);
  const right = [sackAt(pans[1], -0.14, 0.05, 1), sackAt(pans[1], 0.17, 0.62, 0.94)];
  right[1].position.z = 0.18; right[1].rotation.z = -0.16;
  const puff = Array.from({ length: 16 }, () => mesh(new THREE.SphereGeometry(1, 8, 6), addMat(0xc9a46a, 0.6)));

  // ---- C. 너무 깎으면
  const tiny = mesh(riceGeo, pearlMat, scene, XC + 0.15, 1.3, 0);
  const roller = mesh(riceGeo, pearlMat, scene);
  const wind = Array.from({ length: 9 }, (_, i) => {
    const pts = Array.from({ length: 20 }, (_, k) => new V(k / 19 * 1.3, 0.07 * Math.sin(k / 19 * 5 + i), 0));
    return mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 32, 0.012, 6), addMat(0x9fb4e0, 0.4));
  });
  const crumbs = Array.from({ length: 40 }, () => mesh(new THREE.IcosahedronGeometry(1, 0), std(0x9a90a0)));

  // ---- D. 트로피와 잔
  const trophy = new THREE.Group(); scene.add(trophy);
  const cupPts = [[0.001, 0], [0.42, 0], [0.42, 0.12], [0.14, 0.2], [0.09, 0.55], [0.3, 0.7], [0.55, 0.98], [0.62, 1.55], [0.57, 1.55], [0.5, 1.05], [0.001, 0.8]].map(([x, y]) => new THREE.Vector2(x, y));
  mesh(new THREE.LatheGeometry(cupPts, 56), gold, trophy);
  for (const s of [-1, 1]) { const h = mesh(new THREE.TorusGeometry(0.24, 0.05, 10, 32, Math.PI * 1.25), gold, trophy, s * 0.62, 1.16, 0); h.rotation.z = s > 0 ? -Math.PI * 0.62 : Math.PI * 0.37; }
  const win = plate(['2배 맛'], 1.05, 0.44, true); win.position.set(0, 1.22, 0.68); win.renderOrder = 9; trophy.add(win);
  const glasses = ['45', '39', '23'].map((n) => { const g = makeGlass(n); scene.add(g); return g; });
  const streams = [0, 1, 2].map(() => mesh(new THREE.CylinderGeometry(0.022, 0.03, 1, 12), addMat(0xdcecff, 0.75)));
  // 45: 벽에 매달려 흘러내리는 두꺼운 물결(눈물)
  const legMat = clear(0xf4f8ff, 0.55, 0.45);
  const legs = Array.from({ length: 11 }, () => { const g = new THREE.Group(); glasses[0].add(g);
    const tail = mesh(new THREE.CylinderGeometry(0.008, 0.026, 1, 10), legMat, g); const bead = mesh(new THREE.SphereGeometry(1, 16, 12), legMat, g); g.children.forEach((m) => { m.renderOrder = 7; }); return { g, tail, bead }; });
  const fruits = [['pear', -1.05, 1.62], ['melon', 1.02, 1.5], ['pear', 0.98, 0.78], ['melon', -1.02, 0.86]].map(([k, x, y]) => { const f = fruitSlice(k); scene.add(f); f.userData = { x, y }; return f; });
  const drop = mesh(new THREE.SphereGeometry(0.085, 24, 18), addMat(0xe6f4ff, 0.95)); drop.scale.y = 1.35;
  const rings = Array.from({ length: 12 }, () => { const m = mesh(new THREE.RingGeometry(0.975, 1, 160), addMat(0x9fd4ff, 0), scene); m.rotation.x = -Math.PI / 2; m.material.depthTest = false; m.renderOrder = 8; return m; });
  const feather = mesh(new THREE.PlaneGeometry(0.42, 0.84), new THREE.MeshBasicMaterial({ transparent: true, depthTest: false, side: THREE.DoubleSide, toneMapped: false, map: tex(256, 512, (g) => {
    g.lineCap = 'round';
    for (let i = 0; i < 46; i++) { const y = 60 + i * 7.4, w = 92 * Math.sin(Math.PI * Math.min(1, (i + 3) / 52)) * (i % 11 === 7 ? 0.55 : 1);
      for (const s of [-1, 1]) { g.strokeStyle = i % 3 ? '#fff7e8' : '#dfe8ff'; g.lineWidth = 8; g.beginPath(); g.moveTo(128, y + 26); g.quadraticCurveTo(128 + s * w * 0.6, y + 16, 128 + s * w, y - 24); g.stroke(); } }
    g.strokeStyle = '#c9a46a'; g.lineWidth = 7; g.beginPath(); g.moveTo(128, 40); g.quadraticCurveTo(140, 280, 122, 500); g.stroke();
  }) }));
  feather.renderOrder = 9;
  const motes = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(1, 0), addMat(0xbcd0ff, 0.35), 260); motes.frustumCulled = false; scene.add(motes);

  // ---- 카메라: [시각, x, 주시 y, 거리, 화면에서의 y]
  const CAM = [
    [13.0, XA, 1.35, 12, 740], [15.4, XA, 1.35, 11.2, 740],
    [15.8, XB, 1.3, 16.4, 712], [19.95, XB, 1.3, 16.0, 712],
    [20.35, XC, 1.15, 12, 750], [22.85, XC, 1.15, 13.6, 750],
    [23.25, XD, 1.05, 12.6, 750], [25.9, XD, 1.05, 12.2, 750],
    [26.3, XD - 3.4, 1.06, 11.1, 708], [29.95, XD - 3.4, 1.06, 10.7, 708],
    [30.4, XD, 1.06, 11.1, 708], [32.95, XD, 1.06, 10.7, 708],
    [33.4, XD + 3.4, 1.06, 11.1, 708], [37.4, XD + 3.4, 1.06, 10.7, 708],
    [37.95, XD, 1.05, 12.4, 735], [40.85, XD, 1.05, 11.9, 735], [41.3, XD, 5.5, 13, 735], [51, XD, 5.5, 13, 735],
  ];
  function cam(t) {
    let i = 0; while (i < CAM.length - 2 && CAM[i + 1][0] <= t) i++;
    const a = CAM[i], b = CAM[i + 1], u = prog(t, a[0], b[0]), k = a[1] === b[1] && a[3] !== b[3] && b[0] - a[0] > 1 ? u : ease(u);
    const [x, y, d, sy] = [1, 2, 3, 4].map((j) => lerp(a[j], b[j], k));
    const elev = 0.23;
    camera.position.set(x, y + Math.sin(elev) * d, Math.cos(elev) * d); camera.lookAt(x, y, 0);
    camera.setViewOffset(W, H, 0, 960 - sy, W, H); camera.updateProjectionMatrix(); camera.updateMatrixWorld();
    return x;
  }
  const project = (v) => { const p = v.clone().project(camera); return [(p.x + 1) / 2 * W, (1 - p.y) / 2 * H]; };

  // 저울 접시 위치(자루 착지점)는 도착 시점 카메라로 미리 구한다
  const restY = (side, ang) => 2.22 + side * Math.sin(ang) * 1.28 - 1.3;
  const restX = (side, ang) => side * Math.cos(ang) * 1.28;
  const sackTo = [[17.02, 0], [18.2, 1]].map(([t, i]) => { cam(t); const ang = i ? 0 : 0.16; return project(new V(XB + restX(1, ang) + (i ? 0.17 : -0.14), restY(1, ang) + (i ? 0.62 : 0.05) + 0.4, -0.25)); });
  const sackK = (() => { cam(17.6); const a = project(new V(XB, 1, -0.25)), b = project(new V(XB, 2, -0.25)); return (a[1] - b[1]) * 0.0056 / 0.586; })();

  const d = new THREE.Object3D(), GOLD = new THREE.Color(0.2, 0.11, 0.015), MID = new THREE.Color(0.055, 0.075, 0.11), COLD = new THREE.Color(0.01, 0.085, 0.24);
  function update(t) {
    const cx = cam(t);
    const glow = sky.material.uniforms.glow.value; sky.material.uniforms.t.value = t;
    if (t < 15.6) glow.setRGB(0.02, 0.06, 0.14);
    else if (t < 20.1) glow.setRGB(0.07, 0.045, 0.03);
    else if (t < 23.1) glow.setRGB(0.008, 0.01, 0.018);
    else if (t < 26.1) glow.setRGB(0.05, 0.06, 0.1);
    else if (t < 37.4) glow.copy(GOLD).lerp(MID, ease(prog(t, 29.95, 30.4))).lerp(COLD, ease(prog(t, 32.95, 33.4)));
    else glow.setRGB(0.05, 0.055, 0.09);
    const dim = 1 - 0.6 * prog(t, 20.0, 20.4) * (1 - prog(t, 22.9, 23.3));
    amb.intensity = 0.9 * dim; key.intensity = 2.0 * dim;
    const warm = prog(t, 26.0, 26.4) * (1 - prog(t, 29.95, 30.4)), cold = prog(t, 32.95, 33.4) * (1 - prog(t, 37.4, 37.9));
    key.color.setHex(0xfffbf4).lerp(new THREE.Color(0xffc060), warm).lerp(new THREE.Color(0x9fc8ff), cold);
    floor.material.color.setScalar(dim); floor.visible = t < 41.15;

    // A
    const clean = ease(prog(t, 13.2, 14.0));
    pearl.rotation.set(0.15 * Math.sin(t), 0.6 * Math.sin(t * 0.9), 1.45); pearl.position.y = 1.35 + 0.06 * Math.sin(t * 2.6);
    pearl.scale.setScalar(0.5 * (1 + 0.07 * hop(t, 13.5, 14.0)));
    pearlHalo.material.opacity = 0.2 + 0.4 * clean + 0.08 * Math.sin(t * 5); pearlHalo.position.y = pearl.position.y;
    ripples.forEach((m, i) => { const u = (t - 13.35 - i * 0.36) / 1.9, on = u > 0 && u < 1; m.visible = on; if (on) { m.scale.setScalar(0.3 + u * 3.6); m.material.opacity = 0.75 * (1 - u); } });
    twinkle.forEach((m, i) => { const an = i / 14 * TAU + t * 0.4, r = 1.0 + 0.45 * rnd(i, 4); m.position.set(XA + Math.cos(an) * r, pearl.position.y + Math.sin(an) * r * 0.75, 0.3); const s = 0.055 * Math.max(0, Math.sin(t * 5 + i * 2.1)) * clean; m.scale.set(s * 0.4, s * 1.6, s * 0.4); });

    // B: 왼쪽 자루만 → 첫 자루(17.02) → 마지막 자루(18.2)에 쿵
    const spring = (a) => t < a ? 0 : 1 - Math.exp(-(t - a) * 6) * Math.cos((t - a) * 14);
    const ang = 0.16 - 0.16 * spring(17.02) - 0.2 * spring(18.2) + 0.008 * Math.sin(t * 4);
    beam.rotation.z = ang;
    pans.forEach((p, i) => { const s = i ? 1 : -1; p.position.set(restX(s, ang), restY(s, ang), -0.25); p.rotation.z = 0.012 * Math.sin(t * 3 + i * 2); });
    right[0].visible = t >= 17.02; right[1].visible = t >= 18.2;
    right[0].scale.y = 0.0056 * (1 - 0.18 * hop(t, 17.02, 17.3)); right[1].scale.y = 0.0056 * 0.94 * (1 - 0.18 * hop(t, 18.2, 18.5));
    puff.forEach((m, i) => { const at = i < 8 ? 17.02 : 18.2, u = (t - at) / 0.5, on = u > 0 && u < 1; m.visible = on; if (on) { const an = i / 8 * TAU; m.position.set(XB + restX(1, ang) + Math.cos(an) * (0.3 + 0.7 * u), restY(1, ang) + 0.2 + Math.sin(an) * 0.3 * u, 0.4); m.scale.setScalar(0.09 * (1 - u)); } });

    // C
    const sh = prog(t, 20.1, 21.5);
    tiny.scale.setScalar(Math.max(0.035, 0.52 * (1 - ease(sh)) ** 1.3)); tiny.position.set(XC + 0.3, lerp(1.35, 1.15, sh) + 0.05 * Math.sin(t * 3), 0); tiny.rotation.set(0, 0.5 * Math.sin(t * 2), 1.45);
    const ru = prog(t, 20.6, 22.9);
    roller.visible = t > 20.6; roller.scale.setScalar(0.12); roller.position.set(XC - 1.7 + 3.4 * ru, 0.12 + 0.1 * Math.abs(Math.sin(ru * 11)) * (1 - ru), 0.9); roller.rotation.set(0, 0, -ru * 22);
    wind.forEach((m, i) => { const u = (t * (0.5 + 0.2 * rnd(i, 6)) + rnd(i, 7)) % 1; m.position.set(XC - 3.4 + 6 * u, 0.3 + 2.1 * rnd(i, 8), -0.4 + rnd(i, 9)); m.material.opacity = 0.4 * Math.sin(Math.PI * u) * prog(t, 20.6, 21.1); });
    crumbs.forEach((m, i) => { const u = (rnd(i, 10) + Math.max(0, t - 20.3) * (0.12 + 0.1 * rnd(i, 11))) % 1; m.position.set(XC - 2 + 4.4 * u, 0.3 + 2 * rnd(i, 12) - 0.3 * u, -0.6 + rnd(i, 13)); m.scale.setScalar(0.008 + 0.014 * rnd(i, 14)); m.rotation.set(t * 3 + i, t * 2, 0); });

    // D: 트로피
    const gone = ease(prog(t, 23.56, 23.92));
    trophy.position.set(XD - 0.1 + 1.9 * gone, 0.02 + 1.1 * gone, 0.2);
    trophy.rotation.z = t > 23.56 ? -5 * gone : 0.025 * Math.sin(t * 5) + 0.12 * hop(t, 23.0, 23.3);
    trophy.scale.setScalar(1.05 * (1 - gone)); trophy.visible = t > 22.9 && gone < 1;
    // 잔: 아래에서 올라와 나란히, 클로즈업 때는 벌어지고, 질문 때는 45·23 만
    const spread = lerp(1.15, 3.4, ease(prog(t, 25.95, 26.3)));
    const q = ease(prog(t, 37.45, 37.95));
    glasses.forEach((g, i) => {
      const up = back(prog(t, 23.92 + i * 0.07, 24.3 + i * 0.07));
      const y0 = -0.9 * (1 - up);
      let y = y0, x = XD + lerp((i - 1) * spread, (i - 1) * 1.15, q);
      g.visible = up > 0.3 && t < 41.15 && !(i === 1 && t > 37.4);
      g.position.set(x, y + (i !== 1 ? 0.03 * Math.sin(t * 3 + i) * q : 0), 0);
      g.scale.setScalar(clamp(up, 0.01, 1.2) * (1 - 0.06 * (1 - prog(t, 25.95, 26.3)) - 0.11 * q + 0.06 * hop(t, 39.9 + (i ? 0.25 : 0), 40.4 + (i ? 0.25 : 0))));
      g.rotation.z = i === 0 ? 0.035 * Math.sin((t - 26) * 2.3) * prog(t, 26.1, 26.6) * (1 - q * 0.6) : 0;
      const fill = ease(prog(t, 24.65 + i * 0.1, 25.7 + i * 0.1));
      const calm = 0.008 * Math.sin(t * 4 + i);
      const pour = (rho, th) => calm + 0.035 * Math.sin(rho * 14 - t * 16) * (1 - prog(t, 25.7, 26.2));
      let h = pour, thick = 0.011;
      if (i === 0 && t > 25.9) {          // 묵직하고 느린 출렁임
        h = (rho, th) => (0.2 * Math.sin((t - 26) * 2.3) * Math.cos(th) * rho + 0.07 * Math.sin(2 * th - t * 2.9) * rho * rho + 0.035 * Math.sin((t - 26) * 4.6) * (1 - rho)) * ease(prog(t, 25.9, 26.5)) * (1 + 0.5 * hop(t, 28.6, 29.6));
        thick = 0.02;
      } else if (i === 1 && t > 29.9) h = (rho, th) => 0.055 * Math.sin(rho * 7 - t * 3.6) + 0.04 * Math.sin(3.2 * t) * Math.cos(th) * rho;
      else if (i === 2 && t > 34.0) h = (rho) => calm * 0.3 + [34.0, 35.75].reduce((s, a) => { const u = t - a; return u > 0 ? s + 0.13 * Math.exp(-u * 1.1) * Math.sin(rho * 17 - u * 11) * Math.min(1, u * 9) : s; }, 0);
      g.userData.fill(fill, h, thick);
      const st = streams[i]; st.visible = fill > 0 && fill < 0.98;
      if (st.visible) { const top = 2.15, bot = Y0 + (LEVEL - Y0) * fill; st.position.set(x + 0.02 * Math.sin(t * 40), (top + bot) / 2, 0); st.scale.set(1 + 0.25 * Math.sin(t * 33 + i), top - bot, 1); }
    });
    legs.forEach((l, i) => {
      const th = -1.45 + i * 0.29 + 0.08 * Math.sin(i * 7), u = ((t - 26) * (0.2 + 0.07 * rnd(i, 20)) + rnd(i, 21)) % 1;
      const top = 1.82, y = top - 0.36 * ease(u) - 0.02;
      l.g.visible = t > 26.2 && t < 30.3 && (top - y) > 0.01;
      const r = radiusAt((top + y) / 2) * 0.975;
      l.tail.position.set(Math.sin(th) * r, (top + y) / 2, Math.cos(th) * r); l.tail.scale.set(1, top - y, 0.6);
      l.bead.position.set(Math.sin(th) * radiusAt(y) * 0.975, y, Math.cos(th) * radiusAt(y) * 0.975);
      l.bead.scale.set(0.034, 0.05, 0.022); l.bead.rotation.y = th;
    });
    fruits.forEach((f, i) => {
      const k = back(prog(t, 27.9 + i * 0.16, 28.4 + i * 0.16)) * (1 - prog(t, 29.95, 30.25));
      f.visible = k > 0.01; f.scale.setScalar(k);
      f.position.set(XD - 3.4 + f.userData.x + 0.07 * Math.sin(t * 1.7 + i * 2), f.userData.y + 0.11 * Math.sin(t * 2.2 + i * 1.6), 0.35);
      f.rotation.set(0.2 * Math.sin(t + i), 0.5 * Math.sin(t * 1.4 + i), 0.35 * Math.sin(t * 0.9 + i * 3));
    });
    const rise = prog(t, 31.0, 32.95);   // 39: 잔에서 깃털 하나가 천천히 떠오른다
    feather.visible = t > 31.0 && t < 33.15;
    feather.position.set(XD + 0.92 * ease(rise) + 0.1 * Math.sin(t * 3.2), 1.45 + 0.34 * rise, 0.7);
    feather.rotation.set(0, 0.35 * Math.sin(t * 2.4), -0.5 - 0.35 * Math.sin(t * 2.0));
    feather.scale.setScalar((0.35 + 0.65 * ease(prog(t, 31.0, 31.8))) * (1 - prog(t, 32.95, 33.15)));
    const fall = prog(t, 33.55, 34.0), fall2 = prog(t, 35.35, 35.75);
    const f = t < 34.6 ? fall : fall2;
    drop.visible = f > 0 && f < 1; drop.position.set(XD + 3.4, lerp(1.95, LEVEL, f * f), 0);
    rings.forEach((m, i) => {
      const u = (t - (i < 6 ? 34.0 + i * 0.27 : 35.75 + (i - 6) * 0.27)) / 3.0, on = u > 0 && u < 1 && t < 37.6;
      m.visible = on; if (!on) return;
      m.position.set(XD + 3.4, LEVEL, 0); m.scale.setScalar(0.5 + 5.6 * u); m.material.opacity = 0.85 * (1 - u) ** 0.8 * (1 - prog(t, 37.35, 37.6));
    });
    for (let i = 0; i < 260; i++) {
      d.position.set(cx - 3 + 6 * rnd(i, 30) + 0.08 * Math.sin(t + i), ((rnd(i, 31) + t * (0.015 + 0.03 * rnd(i, 32))) % 1) * 3.8, -1.6 + 1.2 * rnd(i, 33));
      d.scale.setScalar(0.004 + 0.012 * rnd(i, 34) ** 3); d.rotation.set(0, 0, 0); d.updateMatrix(); motes.setMatrixAt(i, d.matrix);
    }
    motes.instanceMatrix.needsUpdate = true;
  }
  return { scene, camera, update, sackTo, sackK };
}
