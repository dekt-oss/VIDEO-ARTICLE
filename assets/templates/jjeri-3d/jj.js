// 째리: 병뚜껑 입체 캐릭터. 치수는 assets/templates/jjeri-class/assets/img/jjeri.svg 그림 픽셀(캡 중심 (297,306), y 위로) 그대로.
// 화면 좌표는 고정 직교 카메라(1px = 1단위). poseAt(t) 가 동작, update(pose) 가 그리기.
import * as THREE from 'three';
import { makeSack } from './sack.js';

const V = THREE.Vector3, clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const prog = (t, a, b) => clamp((t - a) / (b - a));
const smooth = (x) => x * x * (3 - 2 * x);
const back = (x) => 1 + 2.4 * (x - 1) ** 3 + 1.4 * (x - 1) ** 2;   // 살짝 지나쳤다 돌아오기
const S = 380 / 648, FLOOR = -394, HOME = [172, 1530];             // 키 380px, 발밑 화면 자리
const R0 = 240, AMP = 11, FZ = 40;                                 // 톱니 반지름·깊이, 얼굴판 z
const faceZ = (x, y) => FZ + 22 * Math.max(0, 1 - (x * x + y * y) / (206 * 206));

export function createJJ() {
  const scene = new THREE.Scene(), camera = new THREE.OrthographicCamera(0, 1080, 1920, 0, 1, 3000);
  camera.position.z = 1500;
  scene.add(new THREE.AmbientLight(0xffffff, 2.25));
  const sun = new THREE.DirectionalLight(0xfff4e6, 1.3); sun.position.set(-0.5, 0.8, 0.8); scene.add(sun);
  const std = (color, o = {}) => new THREE.MeshStandardMaterial({ color, roughness: 0.6, metalness: 0, toneMapped: false, ...o });
  const flat = (color, o = {}) => new THREE.MeshBasicMaterial({ color, toneMapped: false, ...o });
  const cream = std(0xfff3e2), brown = std(0x984c28), white = std(0xfffdfa), navy = new THREE.MeshLambertMaterial({ color: 0x1b2540, toneMapped: false }), edge = flat(0xb9bfd3, { side: THREE.BackSide });
  const mesh = (geo, mat, parent, x = 0, y = 0, z = 0) => { const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); parent.add(m); return m; };

  // root(발밑) -> squash -> [body(캡), 팔, 다리]
  const root = new THREE.Group(), squash = new THREE.Group(), turn = new THREE.Group(), inner = new THREE.Group(), body = new THREE.Group();
  root.scale.setScalar(S); scene.add(root); root.add(squash); squash.add(turn); turn.add(inner); inner.position.y = -FLOOR; inner.add(body);

  // 톱니 뚜껑
  const rim = (th, d = 0) => { const c = Math.cos(21 * (th - Math.PI / 2)); return R0 + AMP * Math.sign(c) * Math.abs(c) ** 0.8 + d; };
  const pts = Array.from({ length: 21 * 16 }, (_, i) => { const th = i / (21 * 16) * Math.PI * 2; return new THREE.Vector2(Math.cos(th) * rim(th), Math.sin(th) * rim(th)); });
  mesh(new THREE.ExtrudeGeometry(new THREE.Shape(pts), { depth: 62, bevelThickness: 9, bevelSize: 6, bevelOffset: -6, bevelSegments: 4, curveSegments: 1 }), [cream, std(0xc9976a)], body, 0, 0, -31);
  for (const [z, r] of [[34, 8], [-34, 6]]) mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts.map((p) => new V(p.x * 1.004, p.y * 1.004, z)), true), 700, r, 10, true), brown, body);
  const face = new THREE.LatheGeometry(Array.from({ length: 25 }, (_, i) => { const r = 206 * (1 - i / 24); return new THREE.Vector2(Math.max(0.01, r), faceZ(r, 0)); }), 96);
  face.rotateX(Math.PI / 2);
  mesh(face, white, body);
  mesh(new THREE.TorusGeometry(207, 7, 12, 128), brown, body, 0, 0, FZ + 1);

  // 눈: 위가 비스듬히 잘린 반원
  const eyes = [[[-162, 27], [-22, 8], [-59, -19], 30], [[11, 3], [158, -8], [119, -44], 30]].map(([a, b, p, pr]) => {
    const mx = (a[0] + b[0]) / 2, my = (a[1] + b[1]) / 2, r = Math.hypot(b[0] - a[0], b[1] - a[1]) / 2, an = Math.atan2(b[1] - a[1], b[0] - a[0]);
    const sh = new THREE.Shape(); sh.moveTo(a[0] - mx, a[1] - my); sh.lineTo(b[0] - mx, b[1] - my); sh.absarc(0, 0, r, an, an - Math.PI, true);
    const g = new THREE.Group(), z = faceZ(mx, my - r * 0.4) + 6; g.position.set(mx, my, z); body.add(g);
    mesh(new THREE.ShapeGeometry(sh, 40), flat(0xc2410c), g);
    const pupil = new THREE.Group(); pupil.position.set(p[0] - mx, p[1] - my, 3); g.add(pupil);
    mesh(new THREE.CircleGeometry(pr, 40), flat(0x1f2a44), pupil);
    mesh(new THREE.CircleGeometry(8.5, 20), flat(0xffffff), pupil, 13, 9, 2);
    return { g, pupil, base: pupil.position.clone() };
  });
  const mouth = mesh(new THREE.CircleGeometry(1, 40), flat(0x1f2a44), body, -4, -122, faceZ(0, -122) + 4);

  // 팔다리: 두 마디 IK. 거리가 모자라면 만화처럼 늘어난다.
  const cyl = new THREE.CylinderGeometry(1, 1, 1, 16), ball = new THREE.SphereGeometry(1, 24, 18), Y = new V(0, 1, 0);
  const seg = (m, a, b, r) => { const d = b.clone().sub(a), l = d.length(); m.position.copy(a).addScaledVector(d, 0.5); m.scale.set(r, Math.max(1, l), r); m.quaternion.setFromUnitVectors(Y, d.divideScalar(l || 1)); };
  // 어두운 배경에서도 남색 팔다리가 읽히게 옅은 테두리(뒤집은 껍질)
  const rimmed = (m, w = 4) => { const o = new THREE.Mesh(m.geometry, edge); o.userData.w = w; o.scale.set((m.scale.x + w) / m.scale.x, (m.scale.y + w) / m.scale.y, (m.scale.z + w) / m.scale.z); m.add(o); return m; };
  const fit = (m) => { const o = m.children[0]; o.scale.set((m.scale.x + 4) / m.scale.x, 1, (m.scale.z + 4) / m.scale.z); };
  const limb = (parent, r) => {
    const a = rimmed(mesh(cyl, navy, parent)), b = rimmed(mesh(cyl, navy, parent)), j = mesh(ball, navy, parent), s = mesh(ball, navy, parent);
    return (from, to, len, bend, el, ew = 0) => {
      const d = to.clone().sub(from), dl = d.length(), mid = from.clone().addScaledVector(d, 0.5);
      if (dl < len * 2) { const n = bend.clone().addScaledVector(d, -bend.dot(d) / (dl * dl || 1)).normalize(); mid.addScaledVector(n, Math.sqrt(len * len - dl * dl / 4)); }
      if (ew > 0) mid.lerp(el, ew);
      seg(a, from, mid, r); seg(b, mid, to, r); fit(a); fit(b); j.position.copy(mid); j.scale.setScalar(r); s.position.copy(from); s.scale.setScalar(r);
      return mid;
    };
  };
  const arms = [-1, 1].map((side) => {
    const hand = new THREE.Group(); inner.add(hand);
    const fist = mesh(ball, navy, hand); fist.scale.set(36, 35, 35); rimmed(fist);
    const thumb = mesh(ball, navy, hand, -side * 22, 12, 6); thumb.scale.setScalar(12); rimmed(thumb);   // 엄지
    const finger = mesh(new THREE.CapsuleGeometry(15, 34, 6, 12), navy, hand);
    // 엄지척 손: 곧게 선 엄지 + 옆으로 접은 손가락 네 줄
    const up = new THREE.Group(); hand.add(up);
    const part = (r, len, x, y, rz, z = 0) => { const m = mesh(new THREE.CapsuleGeometry(r, len, 6, 14), navy, up, x, y, z); m.rotation.z = rz; const o = new THREE.Mesh(m.geometry, edge); o.scale.set(1 + 3.2 / r, 1 + 3.2 / (r + len / 2), 1 + 3.2 / r); m.add(o); };
    for (let k = 0; k < 4; k++) part(8.5, 30, 8, 14 - k * 16, Math.PI / 2, 14 - Math.abs(k - 1.5) * 2);
    part(19, 22, -16, -8, 0);
    part(11.5, 36, -15, 42, -0.08, 4);
    return { side, draw: limb(inner, 15.4), hand, finger, up, fist, thumb, sh: new V(side * 196, -135, -4) };
  });
  const legs = [-1, 1].map((side) => {
    const shoe = new THREE.Group(); inner.add(shoe);
    const top = mesh(new THREE.SphereGeometry(1, 28, 14, 0, Math.PI * 2, 0, Math.PI / 2), navy, shoe, side * 22, -10, 6); top.scale.set(46, 36, 40); rimmed(top);
    mesh(new THREE.CylinderGeometry(1, 1, 9, 28), navy, shoe, side * 22, -12, 6).scale.set(46, 1, 40);
    return { side, draw: limb(inner, 12), shoe, hip: new V(side * 58, -228, 0) };
  });

  // 그림자
  const sc = document.createElement('canvas'); sc.width = sc.height = 128;
  const sg = sc.getContext('2d'), gr = sg.createRadialGradient(64, 64, 0, 64, 64, 64); gr.addColorStop(0, 'rgba(0,0,0,.75)'); gr.addColorStop(1, 'rgba(0,0,0,0)'); sg.fillStyle = gr; sg.fillRect(0, 0, 128, 128);
  const shadow = mesh(new THREE.PlaneGeometry(1, 1), flat(0xffffff, { map: new THREE.CanvasTexture(sc), transparent: true, depthWrite: false }), scene);

  // 도구 (화면 좌표)
  const sander = new THREE.Group(), disc = new THREE.Group(); scene.add(sander); sander.add(disc);
  mesh(new THREE.CylinderGeometry(52, 52, 24, 48).rotateX(Math.PI / 2), std(0x9c8f7c, { roughness: 1 }), disc);
  for (let i = 0; i < 26; i++) mesh(ball, std(i % 2 ? 0x5e5447 : 0xd8ccb4), disc, Math.cos(i * 2.4) * (12 + (i * 7) % 36), Math.sin(i * 2.4) * (12 + (i * 7) % 36), 13).scale.setScalar(4);
  mesh(new THREE.TorusGeometry(52, 6, 10, 48), std(0xf28c28), disc, 0, 0, 10);
  mesh(ball, std(0xf28c28), disc, 0, 0, 14).scale.setScalar(13);
  const pole = mesh(cyl, std(0xd9a066), scene), tip = mesh(ball, std(0xf28c28), scene);
  const dust = Array.from({ length: 60 }, () => mesh(ball, flat(0xf0ddb4), scene));
  const rice = mesh(ball, std(0xf7f3e8, { emissive: 0x333029 }), scene);
  rice.scale.set(30, 19, 19);
  rice.add(new THREE.Mesh(ball, flat(0x1b2540, { side: THREE.BackSide }))); rice.children[0].scale.set(1.17, 1.27, 1.27);

  // 쌀자루(던지기), 빈 와인잔, 역기
  const sack = makeSack(); scene.add(sack);
  const wine = new THREE.Group(); scene.add(wine);
  const gm = new THREE.MeshBasicMaterial({ color: 0xcfe4ff, transparent: true, opacity: 0.34, side: THREE.DoubleSide, depthWrite: false, toneMapped: false });
  const lathe = [[0.1, 0], [46, 2], [46, 8], [8, 14], [7, 72], [30, 86], [50, 116], [52, 150], [44, 184]].map(([x, y]) => new THREE.Vector2(x, y - 50));
  mesh(new THREE.LatheGeometry(lathe, 40), gm, wine);
  for (const [r, y] of [[44, 134], [46, -48]]) mesh(new THREE.TorusGeometry(r, 3.5, 8, 48).rotateX(Math.PI / 2), flat(0xeaf4ff), wine, 0, y, 0);
  mesh(cyl, flat(0xeaf4ff), wine, -32, 78, 36).scale.set(3, 56, 3);
  const bar = new THREE.Group(); scene.add(bar);
  const iron = std(0x4a5270), plateM = std(0xf28c28);
  mesh(cyl, std(0xc9ccd8), bar).scale.set(8, 330, 8); bar.children[0].rotation.z = Math.PI / 2;
  for (const s of [-1, 1]) for (const [dx, r] of [[132, 52], [158, 38]]) mesh(new THREE.CylinderGeometry(r, r, 24, 32).rotateZ(Math.PI / 2), dx === 132 ? iron : plateM, bar, s * dx, 0, 0);

  const up = (y) => 1920 - y;   // 화면 y -> 장면 y
  function update(p, t) {
    const [dx, dy] = p.at, air = Math.max(0, -dy);
    root.position.set(HOME[0] + dx, up(HOME[1] + dy), 0);
    squash.scale.set(2 - p.sq, p.sq, 2 - p.sq);
    turn.rotation.y = p.yaw;
    body.rotation.z = p.tilt; body.position.set(Math.sin(p.tilt) * 120, p.lift, 0);
    shadow.position.set(HOME[0] + dx, up(HOME[1] + 2), -200);
    shadow.scale.set(250 * (1 - Math.min(0.6, air / 400)), 40 * (1 - Math.min(0.6, air / 400)), 1);
    body.updateMatrix();
    eyes.forEach(({ g, pupil, base }) => { g.scale.set(1, Math.max(0.07, (1 - p.blink) * p.wide), 1); pupil.position.copy(base); pupil.position.x += p.look[0]; pupil.position.y += p.look[1] / Math.max(1, p.wide); });
    mouth.visible = p.talking; mouth.scale.set(27 - 5 * p.mouth, 4.5 + 19 * p.mouth, 1);
    arms.forEach((a, i) => {
      const from = a.sh.clone().setZ(Math.max(a.sh.z, (i ? p.rh : p.lh)[2] - 45)).applyMatrix4(body.matrix), to = new V(...(i ? p.rh : p.lh)).add(new V(0, p.lift, 0));
      const elbow = new V(...(i ? p.re : p.le)).add(new V(0, p.lift, 0));
      const el = a.draw(from, to, 92, new V(a.side, -0.35, 0.3), elbow, p.ew);
      a.hand.scale.setScalar(p.thumb === i ? 1.7 : p.big === i ? 1.4 : 1);
      a.up.visible = p.thumb === i; a.fist.visible = a.thumb.visible = p.thumb !== i;
      a.hand.position.copy(to);
      const dir = to.clone().sub(el).normalize();
      a.finger.visible = p.point === i; a.finger.position.copy(dir).multiplyScalar(44); a.finger.quaternion.setFromUnitVectors(Y, dir);
    });
    legs.forEach((l, i) => {
      const from = l.hip.clone().add(new V(0, p.lift, 0)), to = new V(...(i ? p.rf : p.lf));
      l.draw(from, to, 80, new V(l.side, 0, 0.6));
      l.shoe.position.copy(to);
    });
    scene.updateMatrixWorld();
    const h0 = arms[0].hand.getWorldPosition(new V()), h1 = arms[1].hand.getWorldPosition(new V());
    wine.visible = p.glass; if (p.glass) { wine.position.copy(h1).add(new V(0, 26, 60)); wine.rotation.z = 0.12 * Math.sin(t * 4) - p.tilt; }
    bar.visible = p.bar; if (p.bar) { bar.position.copy(h0).add(h1).multiplyScalar(0.5).add(new V(0, 14, 60)); bar.rotation.z = Math.atan2(h1.y - h0.y, h1.x - h0.x); }
    sack.visible = !!p.sack;
    if (p.sack) {
      if (p.sack.held) sack.position.copy(h0).add(h1).multiplyScalar(0.5).add(new V(0, 52, 80));
      else sack.position.set(p.sack.x, up(p.sack.y), 330);
      sack.scale.setScalar(p.sack.s); sack.rotation.z = p.sack.rot;
    }
    const hw = arms[p.tool === 'sand' ? 0 : 1].hand.getWorldPosition(new V());
    const tool = p.tool;
    sander.visible = tool === 'sand'; pole.visible = tip.visible = !!tool;
    if (tool) {
      const end = new V(p.tip[0], up(p.tip[1]), 250), a = hw.clone().setZ(250), d = end.clone().sub(a).normalize();
      seg(pole, a.clone().addScaledVector(d, tool === 'sand' ? -18 : -46), end, tool === 'sand' ? 9 : 7);
      tip.position.copy(end); tip.scale.setScalar(13); tip.visible = tool === 'stick';
      sander.position.copy(end); disc.rotation.z = -t * 23; disc.position.set(0, 0, 8);
    }
    dust.forEach((m, i) => {
      const life = 0.45, k = (t * (1 / life) + i / dust.length) % 1, birth = t - k * life;
      m.visible = tool === 'sand' && birth > 7.35;
      const an = 1.6 + ((i * 0.618) % 1) * 3.0, v = 60 + ((i * 0.377) % 1) * 150;
      m.position.set(p.tip[0] + 36 + Math.cos(an) * v * k, up(p.tip[1]) + Math.sin(an) * v * k - 130 * k * k, 290);
      m.scale.setScalar((2 + (i % 4) * 1.6) * (1 - k));
    });
    // 굴러온 쌀 한 알: 4.55초에 정수리를 톡
    const hit = 4.55, head = [HOME[0] + 24, HOME[1] - 394 * S - 156];
    rice.visible = t > 4.1 && t < 5.1;
    if (rice.visible) {
      const u = t < hit ? prog(t, 4.1, hit) : prog(t, hit, 5.1);
      const x = t < hit ? 520 + (head[0] - 520) * u : head[0] - 190 * u;
      const y = t < hit ? head[1] - 230 * (1 - u * u) - 120 * u * (1 - u) : head[1] - 420 * u * (0.62 - u);
      rice.position.set(x, up(y), 300); rice.rotation.z = t * 14;
    }
  }
  return { scene, camera, update };
}

// ---------- 동작 ----------
const REST = { lh: [-228, -292, 14], rh: [226, -292, 14], lf: [-66, -382, 0], rf: [62, -382, 0], yaw: 0, tilt: 0, wide: 1, look: [0, 0], ax: 0, ay: 0, le: [-300, 170, 90], re: [300, 170, 90], ew: 0, shut: 0 };
const hand = (sx, sy, ax = 0, ay = 0, z = 120) => [(sx - HOME[0] - ax) / S, (HOME[1] + ay - 394 * S - sy) / S, z];
const UP = { lh: [-190, 300, 80], rh: [190, 300, 80] };
const at_ = (ax, ay) => ({ ax, ay });
const chin = { rh: [44, -198, 130], lh: [126, -236, 92], tilt: 0.2, yaw: 0.22, look: [-6, 16] };
const P23 = { rh: [362, 20, 40], lh: [-205, -225, 30], yaw: 0.34, tilt: -0.07, look: [8, 8] };
const P45 = { lh: [-268, 128, 130], rh: [200, -232, 30], yaw: -0.46, tilt: 0.09, look: [-14, 12] };
const WIDE = { lh: [-290, 70, 30], rh: [258, 66, 30], wide: 1.45, tilt: 0 };
// ✕ 는 머리 위에서: 팔꿈치를 얼굴 바깥으로 빼고 팔뚝만 정수리 위에서 엇갈린다
const XX = { lh: [130, 372, 150], rh: [-130, 372, 120], le: [-322, 150, 90], re: [322, 150, 70], ew: 1, yaw: 0, wide: 1.1 };
const SAND = { lh: [-232, 150, 60], rh: [224, -232, 40], yaw: -0.18, tilt: 0.08, look: [-4, 14] };
const SHRUG = { lh: [-296, -60, 60], rh: [256, -60, 60], tilt: 0.15, wide: 1.2 };
const STICK = { rh: [252, 30, 90], lh: [-214, -225, 30], yaw: 0.3, tilt: -0.06, look: [6, 16] };
const FOLD = { lh: [96, -196, 100], rh: [-96, -162, 116], tilt: 0.03 };
// [시각, 자세] — 다음 키까지 살짝 지나쳤다 돌아오며 바뀐다. 직전에 반대로 당기는 예비 동작을 둔다.
const KEYS = [
  [0, { rh: [250, -180, 30], lh: [-300, -150, 30], yaw: 0.1 }], [0.22, { rh: [200, -250, 40], lh: [-250, -200, 30] }],
  [0.42, P23], [1.36, P23],
  [1.58, { rh: [240, -240, 30], lh: [-130, -220, 100], yaw: 0.2 }], [1.84, P45], [2.74, P45],
  [2.9, { lh: [-100, -200, 110], rh: [100, -200, 110] }], [3.14, WIDE], [3.86, WIDE],
  [4.14, chin], [5.34, chin],
  [5.52, { lh: [-300, -190, 60], rh: [300, -190, 60] }], [5.78, XX], [7.1, XX],
  [7.3, { lh: [-290, -200, 60] }], [7.52, SAND], [8.68, SAND],
  [8.86, { lh: [-200, -270, 30], rh: [200, -270, 30] }], [9.08, SHRUG], [9.7, SHRUG],
  [9.95, STICK], [11.66, STICK],
  [11.86, { rh: [240, -200, 0], lh: [-250, -100, 60], yaw: -0.25, tilt: 0.18, wide: 0.85 }],
  [12.08, { rh: [164, 392, 140], lh: [-330, -200, 20], yaw: 0.2, tilt: -0.22, wide: 0.7, lf: [-150, -350, 0], rf: [130, -300, 40] }],
  [12.24, { rh: [172, 360, 140], lh: [-320, -180, 20], yaw: 0.2, tilt: -0.18, wide: 0.8, lf: [-140, -340, 0], rf: [120, -320, 30] }],
  [12.72, FOLD], [13.08, { ...FOLD, tilt: 0.1 }],
  // S4 맑아져요: 두 손을 볼에 대고 감탄 → 위로 가리킴
  [13.36, { lh: [-270, 40, 120], rh: [270, 40, 120], wide: 1.35, look: [4, 18], tilt: 0.1 }], [14.3, { lh: [-290, 90, 120], rh: [280, 30, 120], wide: 1.3, look: [4, 18], tilt: -0.1 }],
  [14.6, { rh: [330, 250, 90], lh: [-240, -190, 60], yaw: 0.25, look: [8, 16] }], [15.3, { rh: [360, 210, 90], lh: [-240, -190, 60], yaw: 0.3, look: [10, 14] }],
  // 자루 나르기
  [15.55, { lh: [-240, -290, 100], rh: [240, -290, 100], tilt: 0.1, look: [0, -10] }], [15.95, { ...UP, ax: 0, wide: 0.6, tilt: -0.08 }], [16.5, { ...UP, ax: 14, wide: 0.55, tilt: 0.14 }],
  [16.75, { lh: [-330, 40, 60], rh: [350, 90, 100], ax: 22, yaw: 0.35, tilt: -0.18 }], [17.1, { lh: [-240, -270, 60], rh: [250, -270, 60], ax: 0, tilt: 0.2, look: [0, -14] }],
  [17.5, { ...UP, ax: 6, wide: 0.5, tilt: -0.14 }], [17.8, { ...UP, ax: 14, wide: 0.55, tilt: -0.26 }],
  [18.0, { lh: [-310, 80, 60], rh: [360, 130, 100], ax: 22, yaw: 0.4, tilt: 0.2 }], [18.4, { lh: [-260, -200, 60], rh: [205, 262, 120], re: [370, 50, 90], le: [-270, -230, 30], ew: 1, ax: 8, tilt: 0.14, wide: 0.5 }],
  [19.05, { lh: [-260, -200, 60], rh: [120, 290, 120], re: [350, 80, 90], le: [-270, -230, 30], ew: 1, ax: 0, tilt: -0.08, wide: 0.5 }],
  [19.3, { ...WIDE, ax: 0 }], [19.9, { lh: [-310, 130, 30], rh: [300, 130, 30], wide: 1.5, tilt: 0.1 }],
  // S5 빈 잔
  [20.3, { rh: [230, -90, 170], lh: [-230, -250, 30], tilt: 0.05, look: [10, -6] }], [20.9, { rh: [300, -40, 200], lh: [-210, -200, 60], tilt: 0.24, yaw: 0.25, look: [8, -10] }],
  [21.6, { rh: [310, 20, 200], lh: [-250, -120, 60], tilt: -0.24, yaw: -0.12, look: [12, -4], wide: 1.25 }], [22.25, { rh: [330, -30, 90], lh: [-310, -50, 60], tilt: 0.2, wide: 1.1 }], [22.8, { rh: [300, -60, 90], lh: [-300, -60, 60], tilt: -0.1 }],
  // S6 트로피 밀기
  [23.2, { rh: [160, -200, 40], lh: [-250, -100, 60], yaw: -0.3, tilt: 0.18, wide: 0.8, ax: -10 }],
  [23.5, { rh: hand(505, 850, 90, -250), lh: [-300, -180, 30], yaw: 0.3, tilt: -0.2, wide: 0.7, ax: 90, ay: -250, look: [12, 6] }],
  [23.66, { rh: hand(640, 830, 120, -240), lh: [-300, -160, 30], yaw: 0.42, tilt: -0.24, wide: 0.75, ax: 120, ay: -240, look: [14, 4] }],
  [24.08, { lh: [70, -235, 200], rh: [-60, -255, 200], tilt: 0.08, ax: 0 }], [24.45, { lh: [-60, -215, 200], rh: [70, -245, 200], tilt: -0.08 }],
  [24.75, { lh: [-330, 150, 40], rh: [340, 190, 40], wide: 1.35, tilt: 0.06 }], [25.45, { lh: [-330, 110, 40], rh: [350, 150, 40], tilt: -0.1, wide: 1.2 }],
  // S7 45: 가리키고 → 역기
  [26.2, { ...P23, rh: [370, 140, 60] }], [27.55, { ...P23, rh: [350, 190, 60], tilt: 0.06 }],
  [27.85, { lh: [-230, -270, 90], rh: [230, -270, 90], tilt: 0.04, look: [0, -12] }], [28.15, { lh: [-215, -340, 130], rh: [215, -340, 130], wide: 0.5 }],
  [28.7, { lh: [-215, -255, 130], rh: [215, -255, 130], wide: 0.45 }], [29.5, { lh: [-215, -300, 130], rh: [215, -220, 130], wide: 0.4 }], [29.9, { lh: [-215, -240, 130], rh: [215, -300, 130], wide: 0.45 }],
  // 39: 깃털처럼 둥실
  [30.35, { lh: [-330, -20, 40], rh: [320, -130, 40], tilt: -0.2, ax: 6, ay: -6, look: [8, 6] }], [31.2, { lh: [-320, -130, 40], rh: [340, 10, 40], tilt: 0.22, ax: 18, ay: -14, look: [-4, 8] }],
  [32.0, { lh: [-340, 40, 40], rh: [320, -110, 40], tilt: -0.18, ax: 8, ay: -8 }], [32.8, { lh: [-300, -90, 40], rh: [330, -10, 40], tilt: 0.14, ax: 0, ay: -4 }],
  // 23: 눈 감고 음미
  [33.35, { ...P23, rh: [370, 130, 60], ay: 0 }], [34.1, { lh: [-60, -190, 210], rh: [70, -200, 205], tilt: 0.16, shut: 0.78 }],
  [35.4, { lh: [-70, -170, 210], rh: [60, -210, 205], tilt: -0.14, shut: 0.9 }], [35.9, { lh: [-290, -60, 80], rh: [60, -190, 210], tilt: -0.2, yaw: -0.2, shut: 0.94 }],
  [36.8, { lh: [-60, -190, 210], rh: [290, -40, 80], tilt: 0.2, yaw: 0.2, shut: 0.9 }], [37.3, { lh: [-280, -230, 30], rh: [280, -230, 30], shut: 0 }],
  // S8 가운데로: 왼쪽·오른쪽·시청자
  [37.64, { lh: [-280, -200, 30], rh: [280, -200, 30] }], [37.8, { ...WIDE, wide: 1.2, ...at_(368, -270) }],
  [37.98, { ...REST, lh: [-300, 30, 60], rh: [300, 30, 60], ...at_(368, -500) }], [38.25, { lh: [-335, 30, 80], rh: [190, -240, 40], yaw: -0.42, tilt: 0.1, look: [-16, 4], ...at_(362, -500) }], [38.7, { lh: [-320, 70, 80], rh: [190, -240, 40], yaw: -0.36, tilt: 0.06, look: [-16, 4], ...at_(366, -500) }],
  [38.95, { rh: [335, 30, 80], lh: [-190, -240, 40], yaw: 0.42, tilt: -0.1, look: [16, 4], ...at_(374, -500) }], [39.55, { rh: [320, 70, 80], lh: [-190, -240, 40], yaw: 0.36, tilt: -0.06, look: [16, 4], ...at_(370, -500) }],
  [39.9, { rh: [300, -170, 420], lh: [-230, -220, 30], tilt: 0.08, wide: 1.3, ...at_(368, -500) }], [40.7, { rh: [285, -150, 430], lh: [-240, -200, 30], tilt: -0.1, wide: 1.2, ...at_(368, -500) }],
  // S9 앱
  [41.3, { lh: [-270, -120, 40], rh: [200, -250, 40], wide: 1.3, look: [10, 16] }],
  [41.62, { rh: [250, -200, 60], lh: [-250, -230, 30], tilt: 0.1, look: [10, 6], ax: 20, ay: -420 }],
  [41.9, { rh: hand(414, 788, 30, -560), lh: [-300, -120, 30], yaw: 0.2, tilt: -0.08, look: [14, 2], ax: 30, ay: -560 }],
  [42.12, { rh: hand(404, 790, 24, -556), lh: [-300, -150, 30], yaw: 0.2, tilt: -0.06, look: [14, 2], ax: 24, ay: -556 }],
  [42.6, { lh: [-280, 40, 60], rh: [280, -170, 60], tilt: 0.12, wide: 1.3, look: [10, 14] }], [43.4, { rh: [330, 210, 80], lh: [-240, -200, 40], yaw: 0.28, look: [10, 14] }],
  [43.82, { rh: [250, -200, 60], lh: [-260, -190, 30], tilt: 0.1, ax: -10, ay: -400 }],
  [44.1, { rh: hand(374, 752, -14, -555), lh: [-300, -120, 30], yaw: 0.2, tilt: -0.08, look: [14, 2], ax: -14, ay: -555 }],
  [44.4, { rh: [330, -60, 80], lh: [-300, -160, 30], yaw: 0.2, ax: 0, ay: -90 }],
  [44.75, { rh: [200, 270, 110], re: [370, 60, 90], le: [-280, -230, 30], ew: 1, lh: [-270, -200, 30], tilt: 0.12, yaw: 0.26, wide: 1.4, look: [12, 16] }], [45.5, { rh: [215, 265, 110], re: [378, 60, 90], le: [-280, -230, 30], ew: 1, lh: [-270, -180, 30], tilt: -0.08, yaw: 0.4, wide: 1.4, look: [16, 10] }],
  [45.85, { rh: [380, 140, 80], lh: [-250, -200, 30], tilt: -0.1, yaw: 0.3, wide: 1.2, look: [10, 14] }], [46.35, { rh: [180, -240, 60], lh: [-260, -200, 30], tilt: 0.1 }],
  [46.75, { rh: [372, 125, 190], lh: [-230, -250, 30], tilt: -0.1, wide: 1.2 }], [47.9, { rh: [368, 150, 190], lh: [-230, -250, 30], tilt: 0.08 }],
  [48.7, { rh: [372, 130, 190], lh: [-290, 20, 80], tilt: -0.08, wide: 1.3 }], [49.4, { rh: [368, 155, 190], lh: [-320, 100, 80], tilt: 0.1, wide: 1.3 }],
  [50.2, { rh: [372, 130, 190], lh: [-290, 20, 80], tilt: -0.06, wide: 1.2 }],
].map(([t, o]) => [t, { ...REST, ...o }]);
const JUMPS = [[-0.14, 0.58, 92], [2.86, 0.4, 56], [8.9, 0.34, 26], [13.3, 0.4, 40], [19.2, 0.4, 60], [24.66, 0.44, 66], [37.66, 0.3, 30], [40.8, 0.45, 70], [46.5, 0.45, 70]];   // [시작, 길이, 높이px]
const LAND = [[0.44, 0.2], [1.84, 0.08], [3.26, 0.16], [4.55, 0.13], [5.78, 0.09], [9.24, 0.08], [11.8, 0.2], [12.62, 0.2], [13.12, 0.05], [13.7, 0.14], [17.02, 0.26], [18.2, 0.22], [19.6, 0.14], [23.98, 0.2], [25.1, 0.16], [28.15, 0.1], [28.75, 0.2], [29.2, 0.14], [29.8, 0.18], [33.3, 0.14], [38.0, 0.2], [41.25, 0.16], [46.95, 0.14], [47.4, 0.1], [47.9, 0.14]];
const BLINK = [1.15, 3.6, 7.12, 9.55, 11.0, 13.25, 15.4, 18.7, 21.2, 23.0, 25.9, 27.4, 31.6, 33.0, 38.9, 41.1, 43.0, 45.2, 47.3, 48.2, 49.0, 49.7];

export function poseAt(t, ctx) {
  const at = (tt, key) => {
    let i = 0; while (i < KEYS.length - 2 && KEYS[i + 1][0] <= tt) i++;
    const [t0, a] = KEYS[i], [t1, b] = KEYS[i + 1], u = prog(tt, t0, t1), k = back(u);
    const x = a[key], y = b[key];
    return Array.isArray(x) ? x.map((v, j) => v + (y[j] - v) * k) : x + (y - x) * (key === 'wide' ? smooth(u) : k);
  };
  const p = {};
  for (const key of Object.keys(REST)) p[key] = at(key === 'lh' ? t - 0.045 : t, key);   // 왼팔은 조금 늦게 따라온다
  const hop = (a, b) => Math.sin(Math.PI * prog(t, a, b));
  let dy = 0, dx = 0, sq = 1 + 0.014 * Math.sin(t * 5.2), lift = 4 * Math.sin(t * 5.2 - 1);
  for (const [s, d, h] of JUMPS) {
    const u = prog(t, s, s + d), y = 4 * u * (1 - u);
    if (u > 0 && u < 1) { dy -= h * y; sq += 0.09 * Math.abs(1 - 2 * u); p.lf = [-80, -382 + 60 * y, 0]; p.rf = [78, -382 + 42 * y, 0]; }
  }
  for (const [s, k] of LAND) sq -= k * hop(s - 0.03, s + 0.2);
  // 발차기 대신 뛰어올라 주먹: 12.10 에 껍질에 닿는다
  if (t > 11.86 && t < 12.66) {
    const u = t < 12.1 ? 1 - (1 - prog(t, 11.86, 12.1)) ** 2 : t < 12.22 ? 1 : 1 - smooth(prog(t, 12.22, 12.62));
    dy -= 205 * u; dx += 8 * u; if (t < 12.08) sq += 0.14 * hop(11.86, 12.08);
  }
  // 고개 젓기 / 덜덜 / 팔짱 끄덕 / 말할 때 몸짓
  p.yaw += 0.34 * Math.sin((t - 5.8) * 13) * prog(t, 5.8, 5.95) * (1 - prog(t, 7.0, 7.15));
  const sanding = prog(t, 7.5, 7.62) * (1 - prog(t, 8.62, 8.75));
  dx += 4.5 * Math.sin(t * 93) * sanding; lift += 6 * Math.sin(t * 71) * sanding; p.tilt += 0.025 * Math.sin(t * 83) * sanding;
  lift -= 26 * (hop(13.0, 13.22) + 0.7 * hop(13.26, 13.46));
  p.tilt += 0.035 * Math.sin(t * 3.1);
  dx += 26 * smooth(prog(t, 1.5, 1.8)) * (1 - smooth(prog(t, 2.74, 2.92)));   // 왼쪽을 가리킬 팔 자리
    p.blink = Math.max(0, ...BLINK.map((b) => Math.sin(Math.PI * prog(t, b, b + 0.16))), hop(4.55, 4.85) * 1.1);
  p.blink = Math.min(1, Math.max(p.blink, p.shut));
  p.ax ||= 0; dx += p.ax; dy += p.ay;
  const on = (a, b) => t >= a && t < b;
  p.point = on(0.34, 1.45) || on(14.6, 15.4) || on(26.2, 27.6) || on(33.3, 33.8) || on(38.95, 40.95) || on(41.7, 42.3) || on(43.4, 44.6) || on(45.85, 46.3) ? 1 : on(1.76, 2.8) || on(38.2, 38.85) ? 0 : -1;
  p.big = on(39.9, 40.9) ? 1 : -1; p.thumb = on(46.6, 50.2) ? 1 : -1;
  p.glass = on(20.15, 22.95); p.bar = on(28.1, 29.92);
  // 덜덜(자루·역기), 둥실, 끄덕
  const shake = smooth(prog(t, 15.8, 16)) * (1 - prog(t, 16.6, 16.75)) + smooth(prog(t, 17.4, 17.6)) * (1 - prog(t, 17.95, 18.1)) + smooth(prog(t, 28.2, 28.5)) * (1 - prog(t, 29.9, 30.1));
  dx += 4 * Math.sin(t * 87) * shake; p.tilt += 0.03 * Math.sin(t * 71) * shake;
  const wob = smooth(prog(t, 28.3, 28.7)) * (1 - prog(t, 29.9, 30.1));
  dx += 26 * Math.sin((t - 28.3) * 7.5) * wob; sq -= 0.08 * wob * (0.7 + 0.3 * Math.sin(t * 9));
  const fl = smooth(prog(t, 30.2, 30.7)) * (1 - prog(t, 32.8, 33.2));
  dy += 7 * Math.sin((t - 30.2) * 2.9) * fl; p.tilt += 0.09 * Math.sin((t - 30.2) * 2.1) * fl;
  const nod = smooth(prog(t, 46.8, 47)) * (1 - prog(t, 48.6, 48.8));
  lift -= 24 * Math.max(0, Math.sin((t - 46.8) * 9)) * nod;
  // 말할 때 손·고개를 조금씩 (같은 자세가 굳지 않게)
  if (t > 13) { const e = ctx.env[Math.floor(t * 30)] || 0; p.lh = [p.lh[0] + 12 * Math.sin(t * 4.3), p.lh[1] + 16 * Math.sin(t * 6.1) + 22 * e, p.lh[2]]; p.rh = [p.rh[0], p.rh[1] + 9 * Math.sin(t * 5.3 + 1), p.rh[2]]; p.tilt += 0.02 * Math.sin(t * 2.3); lift += 6 * e; }
  if (t > 47) { p.yaw += 0.13 * Math.sin((t - 47) * 2.7); p.tilt += 0.04 * Math.sin((t - 47) * 3.4); }
  p.lift = lift; p.sq = sq; p.at = [dx, dy];
  // 던지는 자루: 들고 있다가 저울 접시(화면 좌표)로 포물선
  p.sack = null;
  for (const [pick, rel, land, i, s] of [[15.7, 16.65, 17.02, 0, 1], [17.35, 17.92, 18.2, 1, 0.94]]) {
    if (t >= pick && t < rel) p.sack = { held: true, s: s * (0.6 + 0.4 * smooth(prog(t, pick, pick + 0.2))), rot: 0.08 * Math.sin(t * 20) };
    else if (t >= rel && t < land && ctx.sackTo) {
      const u = (t - rel) / (land - rel), from = [HOME[0] + 190, HOME[1] - 394 * S - 190], to = ctx.sackTo[i];
      p.sack = { x: from[0] + (to[0] - from[0]) * u, y: from[1] + (to[1] - from[1]) * u - 150 * 4 * u * (1 - u), s: s * (1 + (ctx.sackK - 1) * u), rot: -4 * u * (1 - u) * 0.9 };
    }
  }

  const i = Math.floor(t * 30), env = ctx.env || [];
  p.mouth = env[i] || 0;
  p.talking = env.slice(Math.max(0, i - 5), i + 6).some((v) => v > 0.08);
  // 도구
  p.tool = null; p.tip = [0, 0];
  if (t >= 7.3 && t < 8.8) {
    const k = back(prog(t, 7.3, 7.55)), edge = ctx.sandEdge;
    p.tool = 'sand'; p.tip = [90 + (edge[0] - 90) * k + 9 * Math.sin(t * 47) * sanding, 1150 + (edge[1] - 1150) * k + 14 * Math.sin(t * 31) * sanding];
  }
  if (t >= 9.9 && t < 11.76) {
    const [ex, ey] = ctx.tapPoint, taps = [10.25, 10.86, 11.45];
    const near = Math.max(...taps.map((a) => t < a ? smooth(prog(t, a - 0.2, a)) : 1 - smooth(prog(t, a, a + 0.2))));
    const k = back(prog(t, 9.9, 10.1));
    p.tool = 'stick'; p.tip = [320 + (ex - 320) * k - 46 * (1 - near), 1100 + (ey - 1100) * k + 38 * (1 - near)];
  }
  return p;
}
