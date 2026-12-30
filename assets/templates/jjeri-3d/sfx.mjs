// hits.json(물리 충돌 기록) + 효과음 파일 -> sfx.wav, mix.wav (48k 스테레오)
import fs from 'node:fs';
import { execFileSync } from 'node:child_process';
import { rnd } from './common.js';
const SR = 48000, LEN = Math.round(50.133333 * SR), SFX = process.env.SFX_DIR;
const decode = (f, ch = 2) => { const b = execFileSync('ffmpeg', ['-v', 'error', '-i', f, '-ac', String(ch), '-ar', String(SR), '-f', 'f32le', '-'], { maxBuffer: 1 << 28 }); return new Float32Array(b.buffer, b.byteOffset, b.length / 4); };
const L = new Float32Array(LEN), R = new Float32Array(LEN);
const add = (i, v, pan = 0) => { if (i >= 0 && i < LEN) { const a = (pan + 1) * Math.PI / 4; L[i] += v * Math.cos(a) * 1.414; R[i] += v * Math.sin(a) * 1.414; } };

// 낟알 하나 = 3~8ms 잡음 + 짧은 울림. 컵 2.5~6kHz(유리), 테이블 0.8~2kHz(나무)
const hits = JSON.parse(fs.readFileSync('hits.json'));
hits.forEach(([t, dv, x, , wood], i) => {
  if (t < -0.008 || t > 7.05) return;
  const f = wood ? 800 + 1200 * rnd(i, 70) : 2500 + 3500 * rnd(i, 70);
  const dur = 0.003 + 0.005 * rnd(i, 71), n = Math.round(dur * SR * 1.6);
  const amp = Math.min(1, dv / 9) * (0.04 + Math.pow(rnd(i, 72), 4)) * (wood ? 1.3 : 0.4);
  let prev = 0;
  for (let k = 0; k < n; k++) {
    const env = Math.exp(-k / (dur * SR * 0.35)) * Math.min(1, k / 12), w = rnd(i * 977 + k, 73) * 2 - 1;
    add(Math.round(t * SR) + k, amp * env * (0.75 * Math.sin(2 * Math.PI * f * k / SR) + 0.35 * (w - prev)), Math.max(-0.8, Math.min(0.8, x / 3.2)));
    prev = w;
  }
});

const place = (file, at, gain, from = 0, dur = 99, fade = 0.02) => {
  const s = decode(SFX + file), n = Math.min(Math.round(dur * SR), s.length / 2 - Math.round(from * SR)), s0 = Math.round(from * SR);
  for (let k = 0; k < n; k++) { const i = Math.round(at * SR) + k; if (i >= LEN) break; const e = gain * Math.min(1, k / (fade * SR), (n - k) / (fade * SR)); L[i] += s[(s0 + k) * 2] * e; R[i] += s[(s0 + k) * 2 + 1] * e; }
};
// whoosh: 가장 큰 지점이 빨려 들어가는 속도 정점(5.45초)에 오게 자른다
const w = decode(SFX + 'whoosh-cinematic.mp3', 1);
let peak = 0, best = 0;
for (let i = 0; i + 4800 < w.length; i += 4800) { let e = 0; for (let k = 0; k < 4800; k++) e += w[i + k] ** 2; if (e > best) { best = e; peak = (i + 2400) / SR; } }
place('whoosh-cinematic.mp3', 5.35, 0.6, Math.max(0, peak - 0.75), 1.5, 0.2);
// 사각사각: 45·39 에서 끊긴다
let hp = 0, prev = 0, ci = 0;
for (const [a, b] of [[7.15, 7.62], [7.82, 8.02], [8.22, 8.6]]) {
  for (let i = Math.round(a * SR); i < b * SR; i++) {
    const t = i / SR, x = rnd(ci++, 74) * 2 - 1; hp = 0.55 * (hp + x - prev); prev = x;
    const stroke = Math.pow(Math.abs(Math.sin(Math.PI * 17 * t)), 3) * (0.6 + 0.4 * rnd(Math.floor(t * 17), 75));
    add(i, 0.2 * hp * stroke * Math.min(1, (t - a) / 0.015, (b - t) / 0.03));
  }
}
place('impact-bass-1.mp3', 8.6, 0.22, 0, 1.0, 0.01);
for (const at of [7.62, 8.02, 8.6]) place('click-soft.mp3', at, 0.7);
for (const at of [10.86, 12.1]) place('pop.mp3', at, 0.35);
// 째리: 통통한 발구름·착지 (낮아지는 짧은 음)
const thud = (at, amp, f0, f1, dur = 0.09) => { let ph = 0; for (let k = 0; k < dur * SR; k++) { const u = k / (dur * SR); ph += 2 * Math.PI * (f0 + (f1 - f0) * u) / SR; add(Math.round(at * SR) + k, amp * Math.sin(ph) * Math.min(1, k / 90) * (1 - u) ** 2, -0.55); } };
for (const at of [0.44, 3.26, 9.24, 12.62]) thud(at, 0.3, 240, 110);
for (const at of [2.86, 8.9, 11.86]) thud(at, 0.2, 150, 330, 0.07);
for (const at of [0.34, 1.62, 2.9, 5.52, 11.9]) place('whoosh-short.mp3', at, 0.22, 0, 0.5);
for (const at of [1.58, 2.8, 4.02, 5.5, 7.28, 8.85, 9.84, 10.86, 12.1]) place('pop.mp3', at, 0.07, 0, 0.25);   // 말풍선
for (const at of [2.86, 3.02]) place('pop.mp3', at, 0.3, 0, 0.3);                                               // 가격표
thud(4.55, 0.35, 900, 420, 0.06); place('click-soft.mp3', 4.55, 0.6);                                          // 머리에 쌀
for (const at of [10.25, 10.86, 11.45]) thud(at, 0.18, 1100, 700, 0.04);                                        // 막대기 톡톡
place('impact-bass-1.mp3', 12.1, 0.6, 0, 1.0, 0.005);                                                          // 주먹
// 껍질 부서짐: 바스락
for (let j = 0; j < 90; j++) {
  const at = 12.1 + 0.4 * Math.pow(rnd(j, 80), 2), n = 100 + Math.floor(rnd(j, 81) * 400), amp = 0.35 * (0.2 + rnd(j, 82)) * (1 - (at - 12.1) / 0.45);
  let p = 0; for (let k = 0; k < n; k++) { const x = rnd(j * 631 + k, 83) * 2 - 1; add(Math.round(at * SR) + k, amp * (x - p) * 0.5 * Math.exp(-k / (n * 0.3)), rnd(j, 84) - 0.5); p = x; }
}

// ---- 13초 뒤
const tone = (at, amp, f, dur, decay, pan = 0, f1 = f) => { let ph = 0; for (let k = 0; k < dur * SR; k++) { const u = k / (dur * SR); ph += 2 * Math.PI * (f + (f1 - f) * u) / SR; add(Math.round(at * SR) + k, amp * Math.sin(ph) * Math.min(1, k / 200) * Math.exp(-k / (decay * SR)) * Math.min(1, (1 - u) * 8), pan); } };
const noise = (at, dur, amp, lp, seed, env, pan = 0) => { let p = 0; for (let k = 0; k < dur * SR; k++) { const x = rnd(seed * 131071 + k, 90) * 2 - 1; p += lp * (x - p); add(Math.round(at * SR) + k, amp * p * env(k / (dur * SR)), pan); } };
const bell = (u) => Math.sin(Math.PI * u) ** 2;
for (const at of [13.05, 15.45, 19.98, 22.9, 25.95, 29.95, 32.95, 37.45]) place('whoosh-short.mp3', at, 0.16, 0, 0.6);   // 장면 이동
[13.4, 13.75, 14.1, 14.6].forEach((a, i) => tone(a, 0.12, 1560 + 310 * i, 0.5, 0.12, i % 2 ? 0.4 : -0.4));              // 맑아짐
for (const at of [17.02, 18.2]) { thud(at, 0.7, 130, 48, 0.22); noise(at, 0.25, 0.5, 0.08, 1, (u) => (1 - u) ** 3); }  // 자루
place('impact-bass-1.mp3', 18.2, 0.45, 0, 1.0, 0.005); tone(18.22, 0.16, 520, 0.7, 0.18, 0.3);                        // 저울 쿵
for (const at of [19.2, 19.34]) place('pop.mp3', at, 0.35, 0, 0.3);
noise(20.3, 2.6, 0.22, 0.02, 2, bell, -0.2);                                                                            // 휑한 바람
for (let i = 0; i < 12; i++) thud(20.7 + i * 0.17, 0.12, 700, 450, 0.025);
thud(23.56, 0.45, 300, 110, 0.12);
[[23.75, 880], [23.98, 640], [24.2, 760], [24.32, 590]].forEach(([a, f], i) => { tone(a, 0.3 - i * 0.05, f, 0.3, 0.07, 0.5); tone(a, 0.15 - i * 0.02, f * 2.76, 0.2, 0.05, 0.5); });   // 트로피 굴러 떨어짐
noise(24.65, 1.3, 0.3, 0.25, 3, (u) => Math.min(1, u * 8) * (1 - u) * (0.6 + 0.4 * Math.sin(u * 90)));                 // 따르기
for (let i = 0; i < 26; i++) tone(24.68 + i * 0.047, 0.09, 420 + 900 * rnd(i, 91) + i * 14, 0.06, 0.02, rnd(i, 92) - 0.5, 700 + 900 * rnd(i, 91) + i * 14);
for (let i = 0; i < 3; i++) { const a = 26.2 + i * 1.36; tone(a, 0.4, 95, 1.1, 0.5, 0, 62); noise(a, 1.1, 0.35, 0.03, 4 + i, bell); }   // 45 묵직한 출렁임
for (let i = 0; i < 4; i++) place('pop.mp3', 27.9 + i * 0.16, 0.2, 0, 0.3);
thud(28.15, 0.3, 200, 90, 0.12); thud(28.75, 0.35, 160, 70, 0.16);
for (const [a, f] of [[30.3, 660], [31.0, 784], [31.9, 698]]) tone(a, 0.07, f, 0.8, 0.3);
for (const a of [34.0, 35.75]) { tone(a, 0.45, 900, 0.09, 0.05, 0, 1700); tone(a + 0.02, 0.2, 1760, 1.7, 0.55); tone(a + 0.3, 0.07, 1760, 1.3, 0.4, 0.5); tone(a + 0.6, 0.04, 1760, 1.0, 0.3, -0.5); }   // 23 맑은 물방울
for (const at of [38.2, 38.9, 39.9]) place('click-soft.mp3', at, 0.6);
place('whoosh.mp3', 40.85, 0.25, 0, 0.8, 0.05);
for (const at of [41.9, 44.1]) { place('click-soft.mp3', at, 1.0); tone(at, 0.2, 1300, 0.07, 0.02); }                   // 탭
place('pop.mp3', 42.86, 0.25, 0, 0.3);
for (let i = 0; i < 16; i++) tone(45.5 + 0.85 * (i / 16) ** 1.0, 0.09, 2400, 0.025, 0.006);                             // 스크롤 틱
place('pop.mp3', 46.9, 0.3, 0, 0.3);
[2093, 2637, 3136, 4186].forEach((f, i) => tone(48.75 + i * 0.07, 0.09, f, 0.9, 0.22, i % 2 ? 0.4 : -0.4));             // sparkle
// 말풍선
for (const at of [13.25, 15.5, 17.02, 19.16, 20.05, 21.4, 23.02, 24.62, 26.08, 27.9, 30.17, 31.82, 33.15, 35.66, 37.56, 39.88, 41.0, 42.86, 44.38, 46.49]) place('pop.mp3', at, 0.07, 0, 0.25);
for (const at of [13.62, 19.55, 25.05, 38.0, 41.2, 46.9]) thud(at, 0.2, 240, 110);

// 말하는 동안은 내레이션보다 14dB 아래, 쉬는 틈은 7dB 아래까지 (50ms 창)
for (let k = 0; k < LEN; k++) { L[k] = Math.tanh(L[k] * 4) / 2; R[k] = Math.tanh(R[k] * 4) / 2; } // 낱알 뾰족한 소리를 눌러 전체를 키운다
const nar = decode('narration.flac', 1), W = 2400, NW = Math.ceil(LEN / W);
const rms = (f, i) => { let e = 0, n = 0; for (let k = i * W; k < Math.min(LEN, (i + 1) * W); k++) { e += f(k); n++; } return Math.sqrt(e / n); };
const nr = Array.from({ length: NW }, (_, i) => rms((k) => (nar[k] || 0) ** 2, i));
const loud = nr.filter((v) => v > 0.02), speech = Math.sqrt(loud.reduce((a, v) => a + v * v, 0) / loud.length);
const talking = nr.map((_, i) => nr.slice(Math.max(0, i - 2), i + 3).some((v) => v > speech * 0.2));
const db = (d) => Math.pow(10, d / 20);
const gain = nr.map((_, i) => Math.min(1, speech * db(talking[i] ? -12 : -5) / (rms((k) => (L[k] ** 2 + R[k] ** 2) / 2, i) + 1e-9)));
const safe = gain.map((_, i) => Math.min(...gain.slice(Math.max(0, i - 1), i + 2)));
for (let k = 0; k < LEN; k++) { const x = k / W - 0.5, i = Math.max(0, Math.floor(x)), a = Math.max(0, Math.min(1, x - i)); const g = safe[i] * (1 - a) + safe[Math.min(NW - 1, i + 1)] * a; L[k] *= g; R[k] *= g; }

let talkE = 0, talkS = 0, nT = 0, worst = -99;
for (let i = 0; i < NW; i++) if (nr[i] > speech * 0.2) { const s = rms((k) => (L[k] ** 2 + R[k] ** 2) / 2, i); talkE += nr[i] ** 2; talkS += s * s; nT++; worst = Math.max(worst, 20 * Math.log10(s / speech + 1e-9)); }
console.log('speech windows', nT, 'narr-sfx dB', (10 * Math.log10(talkE / talkS)).toFixed(1), 'worst sfx window vs speech avg dB', worst.toFixed(1), 'whoosh peak', peak.toFixed(2), 'hits used', hits.filter((h) => h[0] >= -0.008).length);

const wav = (file, l, r) => {
  const b = Buffer.alloc(44 + LEN * 8);
  b.write('RIFF', 0); b.writeUInt32LE(36 + LEN * 8, 4); b.write('WAVEfmt ', 8); b.writeUInt32LE(16, 16); b.writeUInt16LE(3, 20); b.writeUInt16LE(2, 22); b.writeUInt32LE(SR, 24); b.writeUInt32LE(SR * 8, 28); b.writeUInt16LE(8, 32); b.writeUInt16LE(32, 34); b.write('data', 36); b.writeUInt32LE(LEN * 8, 40);
  for (let i = 0; i < LEN; i++) { b.writeFloatLE(l[i], 44 + i * 8); b.writeFloatLE(r[i], 48 + i * 8); }
  fs.writeFileSync(file, b);
};
wav('mix.wav', L.map((v, i) => v + (nar[i] || 0)), R.map((v, i) => v + (nar[i] || 0)));
