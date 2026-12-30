// 쌀자루(2막 저울과 째리가 던지는 것이 같은 모양). 크기: 높이 약 150, 원점은 가운데.
import * as THREE from 'three';
export function makeSack() {
  const g = new THREE.Group(), cloth = new THREE.MeshStandardMaterial({ color: 0xc9a46a, roughness: 0.95, toneMapped: false });
  const pts = [[1, -72], [52, -70], [68, -46], [70, -6], [58, 32], [28, 52], [18, 60], [28, 76], [1, 74]].map(([x, y]) => new THREE.Vector2(x, y));
  const body = new THREE.Mesh(new THREE.LatheGeometry(pts, 28), cloth); body.scale.z = 0.72; g.add(body);
  const tie = new THREE.Mesh(new THREE.TorusGeometry(20, 5, 8, 32).rotateX(Math.PI / 2), new THREE.MeshStandardMaterial({ color: 0x7a2e12, toneMapped: false })); tie.position.y = 58; g.add(tie);
  const c = document.createElement('canvas'); c.width = c.height = 128;
  const x = c.getContext('2d'); x.fillStyle = '#5a2f14'; x.font = '800 92px WS'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText('쌀', 64, 70);
  const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace;
  const label = new THREE.Mesh(new THREE.PlaneGeometry(76, 76), new THREE.MeshBasicMaterial({ map: tex, transparent: true, toneMapped: false })); label.position.set(0, -14, 54); g.add(label);
  return g;
}
