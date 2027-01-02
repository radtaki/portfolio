/* What lies on the road: marigolds to pick up, puddles to go round, and, once it has rained, the street seen in the wet.
   legs() decides where everything is, from the same metres along the road as the stops. */
import * as THREE from "three";
import { live, small, wet } from "./assets.js";

const V3 = THREE.Vector3, clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v)), sm = (t) => ((t = clamp(t)), t * t * (3 - 2 * t));
const rnd = (s) => () => ((s = (s * 16807) % 2147483647) - 1) / 2147483646;
export const WIDE = 1.45, TIGHT = 0.5; // how far he can swing out, away from the traffic and towards it

/* flowers in a winding line between every two stops, and a puddle where the line is not */
export function legs(S, lane) {
  const flowers = [], puddles = [], r = rnd(11);
  for (let i = 0; i < S.length - 1; i++) {
    const a = S[i] + 7.5, n = Math.max(2, Math.min(11, Math.floor((S[i + 1] - S[i] - 14) / 1.75) + 1)), ph = [0, 2.2, 3.6, 1, 0, 4.4, 2.6, 0.6, 3.2, 1.6][i];
    for (let k = 0; k < n; k++) {
      const s = a + k * 1.75, out = -lane(s), x = Math.sin(ph + (k / 10) * 5.2); // +1 is well away from the traffic
      flowers.push({ leg: i, s, side: out * (x > 0 ? x * (WIDE - 0.1) : x * (TIGHT - 0.1)), turn: r() * 6.3, tilt: r() * 0.5 - 0.25, size: 0.9 + r() * 0.25, kind: r() });
    }
    if (n < 7) continue;
    const k = [4, 6, 3, 0, 5, 7, 4, 6, 3, 5][i], f = flowers[flowers.length - n + Math.min(k, n - 1)], out = -lane(f.s);
    // as near the flower as it can be while still leaving a way past that picks the flower up
    const dir = Math.sign(out) || 1, room = TIGHT + (WIDE - TIGHT) * Math.min(1, Math.abs(out)) - 0.06, at = f.side * dir;
    let best = null;
    for (let p = -0.7; p <= room + 0.25; p += 0.05)
      for (const x of [p - 0.95, p + 0.95])
        if (x > 0.06 - TIGHT && x < room && Math.abs(x - at) < 0.6 && (best === null || Math.abs(p - at) < Math.abs(best - at))) best = p;
    if (best !== null) puddles.push({ s: f.s + 0.5, side: dir * best, r: 0.5 });
  }
  return { flowers, puddles };
}

/* a marigold: a full round head of small ruffled petals, each ring standing a little steeper than the one outside it */
function marigold() {
  const P = [], C = [], I = [], r = rnd(7), c = new THREE.Color(), L = small ? 6 : 9;
  for (let l = 0; l < L; l++) {
    const e = (l / (L - 0.55)) * 1.45, n = Math.max(4, Math.round((small ? 13 : 17) * Math.cos(e) + 2)); // how far up the ball this ring sits
    for (let i = 0; i < n; i++) {
      const a = ((i + (l % 2) * 0.5) / n) * 6.2832 + (r() - 0.5) * 0.16, el = e + (r() - 0.5) * 0.14, w = (small ? 0.24 : 0.2) + 0.05 * Math.cos(e), k = P.length / 3, top = 0.94 + r() * 0.14;
      // u runs out along the petal, v across it, f is a frill at the edge
      for (const [u, v, f] of [[0.5, -0.6, 0], [0.5, 0.6, 0], [0.86, -1, -0.05], [0.86, 1, 0.05], [0.97, -0.85, 0.05], [1, -0.3, -0.05], [1, 0.3, 0.05], [0.97, 0.85, -0.05]]) {
        const R = u * top, cup = el + (u - 0.8) * 0.9 + Math.abs(v) * 0.07, h = Math.cos(cup) * R + f, y = Math.sin(cup) * R * 0.82 + f + 0.16;
        P.push(Math.cos(a) * h - Math.sin(a) * v * w, y, Math.sin(a) * h + Math.cos(a) * v * w);
        const d = (u - 0.5) / 0.5, sh = 0.1 + 0.9 * d ** 3; // deep between the petals
        c.setRGB(1, 0.13 + 0.13 * d + 0.07 * (l / L) + (i % 3) * 0.015, 0.004).multiplyScalar(sh * (0.9 + r() * 0.2));
        C.push(c.r, c.g, c.b);
      }
      I.push(k, k + 2, k + 1, k + 1, k + 2, k + 3, k + 2, k + 4, k + 5, k + 2, k + 5, k + 3, k + 3, k + 5, k + 6, k + 3, k + 6, k + 7);
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.BufferAttribute(new Float32Array(P), 3));
  g.setAttribute("color", new THREE.BufferAttribute(new Float32Array(C), 3));
  g.setIndex(I);
  // lit like a ball, so it reads as one flower and not as fifty petals
  g.computeVertexNormals();
  const N = g.attributes.normal, n = new V3(), b = new V3();
  for (let i = 0; i < N.count; i++) { n.fromBufferAttribute(N, i); b.set(P[i * 3], P[i * 3 + 1], P[i * 3 + 2]).normalize(); if (n.dot(b) < 0) n.negate(); n.lerp(b, 0.6).normalize(); N.setXYZ(i, n.x, n.y, n.z); }
  return g;
}

export class Road {
  constructor(ride, S, frame, lane) {
    Object.assign(this, { ride, frame, ...legs(S, lane) });
    const { env } = ride, mat = (o) => { const m = live(new THREE.MeshStandardMaterial({ roughness: 0.75, metalness: 0, side: THREE.DoubleSide, ...o })); m.envMap = env.texture; return m; };
    this.group = new THREE.Group();
    ride.scene.add(this.group);
    const m = mat({ vertexColors: true, emissive: "#ff7a00", emissiveIntensity: 0.05 });
    this.heads = new THREE.InstancedMesh(marigold(), m, this.flowers.length);
    this.dark = new THREE.InstancedMesh(new THREE.CircleGeometry(1, 14).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: "#040302", transparent: true, opacity: 0.5, depthWrite: false }), this.flowers.length);
    // loose petals and drops share one pool
    const pg = new THREE.PlaneGeometry(1, 1.5, 1, 2), q = pg.attributes.position;
    for (let i = 0; i < q.count; i++) q.setZ(i, -0.35 * q.getY(i) ** 2 + 0.15 * Math.abs(q.getX(i)));
    pg.computeVertexNormals();
    this.N = small ? 130 : 320;
    this.bits = new THREE.InstancedMesh(pg, mat({ emissive: "#ffffff", emissiveIntensity: 0.012 }), this.N);
    this.bits.setColorAt(0, new THREE.Color());
    for (const o of [this.heads, this.dark, this.bits]) (o.frustumCulled = false), o.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    this.dark.renderOrder = 1;
    this.group.add(this.dark, this.heads, this.bits);
    this.pool = Array.from({ length: this.N }, () => ({ t: 9, life: 0, p: new V3(), v: new V3(), a: new V3(), w: new V3(), size: 1 }));
    this.next = 0;
    this.o = new THREE.Object3D(); this.c = new THREE.Color(); this.q = new V3();
    for (const f of this.flowers) { const e = frame(f.s); f.p = new V3(e.x + e.rx * f.side, 0.008 + 0.05 * (1 - (f.side / 3.1) ** 2), e.z + e.rz * f.side); }
    wet.pud.value.forEach((p, i) => { const d = this.puddles[i]; if (d) { const e = frame(d.s); p.set(e.x + e.rx * d.side, e.z + e.rz * d.side, d.r); } });
    this.rain();
    this.reset();
  }
  reset() {
    for (const f of this.flowers) f.got = 0;
    for (const p of this.puddles) p.hit = false;
    this.count = this.streak = 0;
    this.fall = 0;
  }
  bit(p, v, size, color, life, heavy) {
    const b = this.pool[(this.next = (this.next + 1) % this.N)];
    b.p.copy(p); b.v.copy(v); b.size = size; b.life = life; b.t = 0; b.heavy = heavy;
    b.a.set(Math.random() * 6, Math.random() * 6, Math.random() * 6);
    b.w.set(Math.random() * 8 - 4, Math.random() * 8 - 4, Math.random() * 8 - 4);
    this.bits.setColorAt(this.pool.indexOf(b), this.c.set(color));
    this.bits.instanceColor.needsUpdate = true;
  }
  /* a fine rain that comes down around you while the power is out */
  rain() {
    const n = small ? 500 : 1500, P = new Float32Array(n * 6), E = new Float32Array(n * 2);
    for (let i = 0; i < n; i++) { const a = [Math.random(), Math.random(), Math.random()]; P.set([...a, ...a], i * 6); E[i * 2 + 1] = 1; }
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.BufferAttribute(P, 3));
    g.setAttribute("e", new THREE.BufferAttribute(E, 1));
    const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { t: { value: 0 }, k: { value: 0 }, c: { value: new THREE.Color() } },
      vertexShader: `attribute float e;uniform float t;varying float a;
void main(){vec3 B=vec3(16.,9.,22.),v=vec3(.5,-8.5-position.x*2.,.3);vec3 f=-vec3(viewMatrix[0][2],viewMatrix[1][2],viewMatrix[2][2]);vec3 o=cameraPosition+f*vec3(9.,0.,9.);
vec3 p=mod(position*B+v*t-o,B)-B*.5+o;p-=v*e*.045;float d=distance(p,cameraPosition);a=smoothstep(.7,2.5,d)*(1.-smoothstep(8.,14.,d))*(1.-e*.8);if(p.y<.1)a=0.;gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);}`,
      fragmentShader: `uniform float k;uniform vec3 c;varying float a;void main(){gl_FragColor=vec4(c,a*k);
#include <tonemapping_fragment>
#include <colorspace_fragment>
}` });
    this.drops = new THREE.LineSegments(g, m);
    this.drops.frustumCulled = false;
    this.drops.renderOrder = 5;
    this.group.add(this.drops);
  }
  /* s and off say where the rickshaw is, body is where that is in the world */
  step(dt, s, off, v, time, body) {
    const { o, q } = this, cb = this.ride.cb, moving = Math.abs(v) > 0.4, f0 = this.frame(s);
    let nh = 0;
    this.flowers.forEach((f) => {
      if (f.got) {
        if (f.got > 1) return;
        f.got += dt / 0.42;
        if (f.got >= 1) { f.got = 2; return; }
      } else if (moving && Math.abs(f.s - s - 0.7) < 1.1 && Math.abs(f.side - off) < 0.72) {
        f.got = 0.001;
        this.count++;
        this.streak++;
        cb.onPick?.(this.count, this.streak);
        for (let i = 0; i < 4; i++) this.bit(f.p, q.set(Math.random() - 0.5 + f0.tx * v * 0.45, 1.1 + Math.random(), Math.random() - 0.5 + f0.tz * v * 0.45), 0.03 + Math.random() * 0.02, ["#ff8a05", "#ffb400", "#ff5f00"][i % 3], 1.5, 0.35);
      } else if (!f.miss && f.s < s - 1.5 && v > 0) { f.miss = true; this.streak = 0; }
      if (f.s > s + 2) f.miss = false;
      if (f.s < s - 14 || f.s > s + (small ? 45 : 70)) return;
      o.position.copy(f.p);
      let k = 0.15 * f.size;
      // picked up: it jumps onto the seat
      if (f.got) { const e = sm(f.got); o.position.lerp(q.copy(body).setY(0.95), e); o.position.y += Math.sin(e * 3.14) * 0.55; k *= 1 - 0.55 * e; }
      o.rotation.set(f.tilt, f.turn + (f.got ? f.got * 5 : 0), f.tilt * 0.7);
      o.scale.set(k, k * 0.95, k);
      o.updateMatrix();
      this.heads.setMatrixAt(nh, o.matrix);
      o.position.y = f.got ? -1 : f.p.y + 0.006;
      o.rotation.set(0, 0, 0);
      o.scale.setScalar(0.19 * f.size);
      o.updateMatrix();
      this.dark.setMatrixAt(nh++, o.matrix);
    });
    this.heads.count = this.dark.count = nh;
    this.heads.instanceMatrix.needsUpdate = this.dark.instanceMatrix.needsUpdate = true;
    for (const p of this.puddles) {
      const ds = s - p.s;
      if (Math.abs(ds) > 3) p.hit = false;
      if (p.hit || Math.abs(v) < 1.5 || Math.abs(ds) > 0.7 || Math.abs(p.side - off) > p.r + 0.2) continue;
      p.hit = true;
      const e = this.frame(p.s);
      for (let i = 0; i < (small ? 26 : 54); i++) {
        const a = Math.random() * 6.3, r = Math.random() * p.r;
        this.bit(q.set(e.x + e.rx * p.side + Math.cos(a) * r, 0.08, e.z + e.rz * p.side + Math.sin(a) * r).clone(), new V3(Math.cos(a) * (0.6 + Math.random() * 1.5) + e.tx * v * 0.25, 1.2 + Math.random() * 2.2, Math.sin(a) * (0.6 + Math.random() * 1.5) + e.tz * v * 0.25), 0.012 + Math.random() * 0.02, "#9fb0bd", 0.9, 1);
      }
      const lost = Math.min(3, this.count);
      this.count -= lost;
      this.streak = 0;
      for (let i = 0; i < lost * 4; i++) this.bit(q.copy(body).setY(1).clone(), new V3(Math.random() * 2 - 1, 1.6 + Math.random(), Math.random() * 2 - 1), 0.045, i % 2 ? "#ff8a05" : "#ffb400", 1.8, 0.4);
      cb.onSplash?.(this.count, lost);
    }
    // at the end of the road everything you picked comes down again
    for (let n = this.fall > 0 && Math.abs(v) < 0.6 ? dt * (small ? 18 : 45) + Math.random() : 0; n >= 1 && this.fall > 0; n--) {
      this.fall--;
      const c = this.ride.eye.p, e = f0;
      this.bit(q.set(c.x + e.tx * (2 + Math.random() * 6) + e.rx * (Math.random() * 7 - 3.5), 4.6, c.z + e.tz * (2 + Math.random() * 6) + e.rz * (Math.random() * 7 - 3.5)).clone(), new V3(0.2, -0.3, 0.1), 0.04 + Math.random() * 0.03, ["#ff8a05", "#ffb400", "#ff5f00"][this.fall % 3], 9, 0.02);
    }
    let any = false;
    this.pool.forEach((b, i) => {
      if (b.t < b.life) {
        any = true;
        b.t += dt;
        const slow = b.heavy < 0.9 ? 1.7 : 0.2; // petals float, water doesn't
        b.v.y -= 9.8 * Math.max(b.heavy, 0.11) * dt;
        b.v.multiplyScalar(Math.exp(-slow * dt));
        b.p.addScaledVector(b.v, dt);
        if (slow > 1) b.p.x += Math.sin(time * 2.3 + i) * 0.25 * dt;
        if (b.p.y < 0.075) { b.p.y = 0.075; b.v.set(0, 0, 0); b.w.set(0, 0, 0); b.a.x = -1.5; b.a.y = 0; if (slow < 1) b.t = b.life; }
        b.a.addScaledVector(b.w, dt);
        o.position.copy(b.p);
        o.rotation.set(b.a.x, b.a.y, b.a.z);
        o.scale.setScalar(b.size * Math.min(1, (b.life - b.t) * 4));
      } else o.scale.setScalar(0);
      o.updateMatrix();
      this.bits.setMatrixAt(i, o.matrix);
    });
    this.bits.visible = any;
    this.bits.instanceMatrix.needsUpdate = true;
    // the rain
    const k = this.ride.still ? 0 : sm((s - 74) / 9) * sm((108 - s) / 12), u = this.drops.material.uniforms;
    this.drops.visible = k > 0.01;
    u.t.value = time % 900;
    u.k.value = k * 0.34;
    u.c.value.setRGB(0.055, 0.065, 0.085).multiplyScalar(1 + this.ride.power * 1.6);
    wet.rain.value = k;
    wet.time.value = time % 900;
  }
}

/* the street upside down, seen from under the road. Larger screens only */
export class Mirror {
  constructor() {
    this.raw = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType });
    this.rt = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, depthBuffer: false });
    // one broken or blinding pixel would spread when the picture is softened, so it is copied clean first
    this.copy = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ uniforms: { a: { value: this.raw.texture } }, depthTest: false, depthWrite: false, toneMapped: false,
      vertexShader: "varying vec2 q;void main(){q=uv;gl_Position=vec4(position.xy,0.,1.);}",
      fragmentShader: "uniform sampler2D a;varying vec2 q;void main(){vec3 c=texture2D(a,q).rgb;gl_FragColor=vec4(all(greaterThanEqual(c,vec3(0.)))?min(c,vec3(12.)):vec3(0.),1.);}" }));
    this.copy.frustumCulled = false;
    this.cam = new THREE.PerspectiveCamera();
    this.plane = new THREE.Plane(); this.v4 = new THREE.Vector4(); this.q4 = new THREE.Vector4(); this.v = new V3();
    wet.mir.value = this.rt.texture;
    wet.on.value = 1;
  }
  size(w, h) { const k = Math.min(0.5, 800 / w); for (const t of [this.raw, this.rt]) t.setSize(Math.round(w * k), Math.round(h * k)); }
  render(r, scene, cam, hide) {
    const c = this.cam, Y = 0.045, e = cam.matrixWorld.elements, M = c.matrixWorld;
    // turn the camera over in the road
    M.copy(cam.matrixWorld);
    const m = M.elements;
    for (const i of [1, 5, 9]) m[i] = -e[i];
    m[13] = 2 * Y - e[13];
    // keep it right-handed, and turn the picture back when it is read
    m[0] = -m[0]; m[1] = -m[1]; m[2] = -m[2];
    c.matrixAutoUpdate = c.matrixWorldAutoUpdate = false;
    c.matrixWorldInverse.copy(M).invert();
    const p = c.projectionMatrix.copy(cam.projectionMatrix).elements;
    p[8] = -p[8]; // the picture is shifted to one side; so is its mirror image
    wet.mat.value.set(0.5, 0, 0, 0.5, 0, 0.5, 0, 0.5, 0, 0, 0.5, 0.5, 0, 0, 0, 1).multiply(c.projectionMatrix).multiply(c.matrixWorldInverse);
    // nothing from below the road
    this.plane.set(this.v.set(0, 1, 0), -Y + 0.01).applyMatrix4(c.matrixWorldInverse);
    const P = this.v4.set(this.plane.normal.x, this.plane.normal.y, this.plane.normal.z, this.plane.constant), q = this.q4;
    q.set((Math.sign(P.x) + p[8]) / p[0], (Math.sign(P.y) + p[9]) / p[5], -1, (1 + p[10]) / p[14]);
    P.multiplyScalar(2 / P.dot(q));
    p[2] = P.x; p[6] = P.y; p[10] = P.z + 1; p[14] = P.w;
    c.projectionMatrixInverse.copy(c.projectionMatrix).invert();
    const auto = r.shadowMap.autoUpdate;
    r.shadowMap.autoUpdate = false;
    hide.forEach((x) => (x.visible = false));
    r.setRenderTarget(this.raw);
    r.clear();
    r.render(scene, c);
    r.setRenderTarget(this.rt);
    r.render(this.copy, c);
    r.setRenderTarget(null);
    hide.forEach((x) => (x.visible = true));
    r.shadowMap.autoUpdate = auto;
  }
}
