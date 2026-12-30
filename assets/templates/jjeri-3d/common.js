// bake(Node)와 화면이 같이 쓰는 값
export const COUNTS = [740, 854, 1448];         // 45, 39, 23 정미율 = 100 : 115 : 196
export const LABELS = ['45', '39', '23'];
export const CX = [-1.93, 0, 1.93];
export const CUP = { h: 3.3, rBot: 0.8, rTop: 0.9, floor: 0.16 };
export const G = { a: 0.160, b: 0.094, c: 0.078 };   // 쌀알 반축
export const FPS = 30, BAKE_END = 7.05, DUR = 50.133333;
export const rnd = (i, k = 0) => { let x = (Math.imul(i + 1, 374761393) + Math.imul(k + 7, 668265263)) >>> 0;
  x = Math.imul(x ^ (x >>> 13), 1274126177) >>> 0; return ((x ^ (x >>> 16)) >>> 0) / 4294967296; };

// 단위 구 방향 -> 쌀알 표면점(반축 1 기준). 둥근 타원체, 배아 자리(+x 끝 아래)만 아주 살짝 사선으로 눌림.
export function shape(x, y, z, notch = 1) {
  const sm = (e0, e1, v) => { const t = Math.min(1, Math.max(0, (v - e0) / (e1 - e0))); return t * t * (3 - 2 * t); };
  const k = 1 + 0.05 * (1 - x * x) * x * x;       // 양끝을 둥글게
  let px = x, py = y * k * (1 + 0.025 * x), pz = z * k;
  const bite = 1 - sm(0.18, 0.62, Math.hypot(x - 0.8, y + 0.6, z * 0.6));
  px -= 0.14 * notch * bite; py += 0.2 * notch * bite;
  return [px, py, pz];
}
