import RAPIER from '@dimforge/rapier3d-compat';
import fs from 'node:fs';
import { execFileSync } from 'node:child_process';
import { COUNTS, CX, CUP, G, FPS, BAKE_END, rnd, shape } from './common.js';
await RAPIER.init();
const SUB = 5, DT = 1 / FPS / SUB, T0 = -1.0, GRAV = 20;
const world = new RAPIER.World({ x: 0, y: -GRAV, z: 0 });
world.timestep = DT;
const fixed = (desc) => world.createCollider(desc.setFriction(0.4).setRestitution(0.05));
const quat = (ax, ang) => ({ x: ax[0] * Math.sin(ang / 2), y: ax[1] * Math.sin(ang / 2), z: ax[2] * Math.sin(ang / 2), w: Math.cos(ang / 2) });
const qmul = (a, b) => ({ w: a.w*b.w-a.x*b.x-a.y*b.y-a.z*b.z, x: a.w*b.x+a.x*b.w+a.y*b.z-a.z*b.y, y: a.w*b.y-a.x*b.z+a.y*b.w+a.z*b.x, z: a.w*b.z+a.x*b.y-a.y*b.x+a.z*b.w });
fixed(RAPIER.ColliderDesc.cuboid(30, 1, 30).setTranslation(0, -1, 0));
const N = 40, TH = 0.12;
for (const cx of CX) {
  fixed(RAPIER.ColliderDesc.cylinder(CUP.floor / 2, CUP.rBot + 0.05).setTranslation(cx, CUP.floor / 2, 0));
  const tilt = Math.atan((CUP.rTop - CUP.rBot) / CUP.h), rm = (CUP.rBot + CUP.rTop) / 2 + TH;
  for (let i = 0; i < N; i++) {
    const th = (i / N) * Math.PI * 2;
    // 뒤쪽 테두리만 보이지 않게 조금 높여, 넘친 쌀이 앞(카메라 쪽)으로 흐르게 한다
    const h = CUP.h + (cx === CX[2] && Math.sin(th) < -0.3 ? 0.4 : 0);
    fixed(RAPIER.ColliderDesc.cuboid(TH, h / 2, rm * Math.PI / N * 1.1)
      .setTranslation(cx + Math.cos(th) * (rm + (h - CUP.h) / 2 * Math.tan(tilt)), h / 2, Math.sin(th) * rm)
      .setRotation(qmul(quat([0, 1, 0], -th), quat([0, 0, 1], -tilt))));
  }
}
const hull = [];
for (let i = 0; i < 32; i++) { // 피보나치 구
  const y = 1 - (i + 0.5) / 16, r = Math.sqrt(1 - y * y), th = i * 2.399963;
  const p = shape(y, r * Math.cos(th), r * Math.sin(th));
  hull.push(p[0] * G.a, p[1] * G.b, p[2] * G.c);
}
// 배출 일정: 45는 2.0초, 39는 2.4초, 23은 3.9초에 마지막 알
const STOP = [2.0, 2.4, 4.5], FULL = 1040, T_FULL = 1.75;
const lanes = [[0, 0]];
for (const [n, r] of [[6, 0.22], [12, 0.43]]) for (let k = 0; k < n; k++) lanes.push([Math.cos(k / n * 6.2832) * r, Math.sin(k / n * 6.2832) * r]);
const grains = [];
let base = 0;
COUNTS.forEach((n, c) => {
  // 23 은 컵 높이(약 1050알)까지 빨리 붓고(2.2초부터 넘침) 나머지를 3.9초까지 흘린다
  const at = (i) => c < 2 ? T0 + (i / (n - 1)) * (STOP[c] - T0) : i < FULL ? T0 + (i / FULL) * (T_FULL - T0) : T_FULL + ((i - FULL) / (n - 1 - FULL)) * (STOP[c] - T_FULL);
  for (let i = 0; i < n; i++) grains.push({ c, id: base + i, i, t: at(i), body: null });
  base += n;
});
const frames = Math.round(BAKE_END * FPS) + 1, out = new Float32Array(frames * grains.length * 7);
const hits = [];   // [시각, 세기, x, z, 곳(0=컵 안/쌀더미, 1=나무)]
const spawn = (g) => {
  const [lx, lz] = lanes[(g.i * 7) % lanes.length], r = (k) => rnd(g.id, k) - 0.5;
  const u = rnd(g.id, 1) * 2 - 1, ph = rnd(g.id, 2) * Math.PI * 2, ang = rnd(g.id, 3) * Math.PI;
  const s = Math.sqrt(1 - u * u);
  // 23: 2.0초부터 배출구를 앞으로 옮긴다. 일부 알은 앞으로 튕겨 테이블 아래쪽까지 굴러간다.
  const fwd = g.c === 2 ? 0.34 * Math.min(1, Math.max(0, (g.t - 1.2) / 0.6)) : 0;
  const roll = g.c === 2 && g.t > 1.75 && g.i % 17 === 0;
  const b = world.createRigidBody(RAPIER.RigidBodyDesc.dynamic()
    .setTranslation(CX[g.c] + lx + r(4) * 0.06, roll ? CUP.h + 1.5 : CUP.h + 2.5 + r(5) * 0.2, lz + fwd + r(6) * 0.06)
    .setRotation(quat([s * Math.cos(ph), u, s * Math.sin(ph)], ang * 2))
    .setLinvel(roll ? r(7) * 3 : r(7) * 0.3, roll ? 0.5 : -6, roll ? 5 + rnd(g.id, 8) * 6 : r(8) * 0.3)
    .setAngvel({ x: r(9) * 8, y: r(10) * 8, z: r(11) * 8 })
    .setLinearDamping(0.12).setAngularDamping(1.2));
  world.createCollider(RAPIER.ColliderDesc.convexHull(new Float32Array(hull)).setFriction(0.34).setRestitution(0.06).setDensity(1), b);
  g.body = b; g.v = b.linvel();
};
const queue = grains.slice().sort((a, b) => a.t - b.t);
let t = T0, k = 0, f = 0;
while (f < frames) {
  while (k < queue.length && queue[k].t <= t + 1e-9) spawn(queue[k++]);
  if (t >= f / FPS - DT / 2) {
    for (let j = 0; j < grains.length; j++) {
      const g = grains[j]; if (!g.body) continue;   // 전부 0 -> 아직 없음
      const p = g.body.translation(), q = g.body.rotation();
      out.set([p.x, p.y, p.z, q.x, q.y, q.z, q.w], (f * grains.length + j) * 7);
    }
    if (f % 30 === 0) console.log('frame', f);
    f++;
  }
  world.step(); t += DT;
  for (let j = 0; j < k; j++) {
    const g = queue[j]; if (g.hit && g.wood) continue;
    const v = g.body.linvel(), dv = Math.hypot(v.x - g.v.x, v.y - g.v.y + GRAV * DT, v.z - g.v.z);
    g.v = v;
    if (dv < 0.9) continue;
    const p = g.body.translation();
    const inCup = CX.some((x) => Math.hypot(p.x - x, p.z) < CUP.rTop);
    const wood = p.y < 0.25 && !inCup;
    if (!g.hit || wood) hits.push([+t.toFixed(4), +dv.toFixed(2), +p.x.toFixed(2), +p.z.toFixed(2), wood ? 1 : 0]);
    g.hit = true; if (wood) g.wood = true;
  }
}
// 입 모양: 내레이션 크기(30fps, 여는 건 빠르게 닫는 건 천천히)
const pcm = execFileSync('ffmpeg', ['-v', 'error', '-i', 'narration.flac', '-ac', '1', '-ar', '30000', '-f', 'f32le', '-'], { maxBuffer: 1 << 28 });
const nar = new Float32Array(pcm.buffer, pcm.byteOffset, pcm.length / 4);
const rmsAt = Array.from({ length: Math.ceil(nar.length / 1000) }, (_, i) => { const a = nar.subarray(i * 1000, (i + 1) * 1000); return Math.sqrt(a.reduce((s, v) => s + v * v, 0) / a.length); });
const top = [...rmsAt].sort((a, b) => a - b)[Math.floor(rmsAt.length * 0.92)];
let m = 0;
const env = rmsAt.map((v) => { const x = Math.min(1, Math.max(0, v / top - 0.08)); m += (x - m) * (x > m ? 0.75 : 0.45); return +m.toFixed(3); });
fs.writeFileSync('lib/bake.js', `window.__BAKE={env:${JSON.stringify(env)},frames:${frames},n:${grains.length},b64:"${Buffer.from(out.buffer).toString('base64')}"};`);
fs.writeFileSync('hits.json', JSON.stringify(hits));
console.log('hits cup', hits.filter((h) => !h[4]).length, 'wood', hits.filter((h) => h[4]).length);
// 검사: 프레임별 컵 안/밖 개수
const report = (sec) => {
  const fr = Math.round(sec * FPS);
  const res = COUNTS.map(() => ({ emitted: 0, inCup: 0, aboveRim: 0, table: 0, other: 0, moving: 0, maxY: 0, maxZ: 0, pierce: 0 }));
  grains.forEach((g, j) => {
    const o = (fr * grains.length + j) * 7; if (out[o + 1] === 0) return;
    const [x, y, z] = [out[o], out[o + 1], out[o + 2]], r = Math.hypot(x - CX[g.c], z), v = res[g.c];
    v.emitted++;
    const wall = CUP.rBot + (CUP.rTop - CUP.rBot) * Math.min(1, y / CUP.h), inside = r < wall;
    if (inside && y < CUP.h) v.inCup++; else if (y > CUP.h - 0.15 && r < CUP.rTop + 0.3) v.aboveRim++;
    else if (y < 1.0) v.table++; else v.other++;
    if (CX.some((cx) => { const d = Math.hypot(x - cx, z); return y < CUP.h - 0.2 && d > wall + 0.01 && d < wall + 0.1; })) v.pierce++;
    if (fr > 0 && Math.hypot(x - out[o - grains.length * 7], y - out[o - grains.length * 7 + 1], z - out[o - grains.length * 7 + 2]) > 0.02) v.moving++;
    if (inside && y < 6 && y > v.maxY && (sec > 4.5 || g.t < sec - 0.6)) v.maxY = +y.toFixed(2);
    if (z > v.maxZ) v.maxZ = +z.toFixed(1);
  });
  console.log('t=' + sec, JSON.stringify(res));
};
[0, 1.9, 2.2, 2.4, 3.0, 4.5, 5.25, 7.05].forEach(report);
