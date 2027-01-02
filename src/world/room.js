/* The rooms. Each one is a photograph taken in every direction at once (tools/blender/interiors.py),
   wrapped around you at the true distance of everything in it. The things you can read are laid over it sharp,
   and what moves in there is alive: fans, steam, dust in the sun, the man making tea. */
import * as THREE from "three";
import { drop, file, picture as take, small } from "./assets.js";
import { lib, person, shared } from "./life.js";
import { FINDS } from "../finds.js";

const V3 = THREE.Vector3, clamp = (v, a, b) => Math.max(a, Math.min(b, v)), PI = Math.PI;
/* shown exactly as photographed. b is the same room with the power gone */
const photo = (a, b, extra = {}) => new THREE.ShaderMaterial({
  uniforms: { a: { value: a }, b: { value: b ?? a }, m: { value: 0 }, f: { value: 1 }, o: { value: 1 } }, toneMapped: false, ...extra,
  vertexShader: "varying vec2 q;void main(){q=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}",
  fragmentShader: `uniform sampler2D a,b;uniform float m,f,o;varying vec2 q;void main(){vec3 c=texture2D(a,q).rgb;${b ? "c=mix(c,texture2D(b,q).rgb*f,m);" : ""}gl_FragColor=vec4(c,o);
#include <colorspace_fragment>
}`,
});
const sprite = (draw, w = 64, h = w) => {
  const c = Object.assign(document.createElement("canvas"), { width: w, height: h });
  draw(c.getContext("2d"), w, h);
  return new THREE.CanvasTexture(c);
};
const soft = () => sprite((x, w) => {
  const g = x.createRadialGradient(w / 2, w / 2, 0, w / 2, w / 2, w / 2);
  g.addColorStop(0, "#fff"); g.addColorStop(0.35, "rgba(255,255,255,.45)"); g.addColorStop(1, "rgba(255,255,255,0)");
  x.fillStyle = g; x.fillRect(0, 0, w, w);
});

/* the sphere, pushed out to where the walls and things really are, so moving your head feels right */
function shell(j, near) {
  const W = j.dw, H = j.dh, raw = Uint8Array.from(atob(j.depth), (c) => c.charCodeAt(0)), D = new Uint16Array(raw.buffer);
  // edges are eased a little, so nothing tears when you move
  let R = Float32Array.from(D, (v) => 1 / Math.max(near, (v / 65535) * 40));
  for (let n = 0; n < 2; n++) {
    const Q = R;
    R = new Float32Array(Q.length);
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
      let s = 0, k = 0;
      for (let b = -1; b < 2; b++) for (let a = -1; a < 2; a++) if (y + b >= 0 && y + b < H) { const w = (2 - Math.abs(a)) * (2 - Math.abs(b)); s += w * Q[(y + b) * W + ((x + a + W) % W)]; k += w; }
      R[y * W + x] = s / k;
    }
  }
  const P = new Float32Array((W + 1) * H * 3), U = new Float32Array((W + 1) * H * 2), I = new Uint32Array(W * (H - 1) * 6);
  for (let y = 0; y < H; y++) for (let x = 0; x <= W; x++) {
    const k = y * (W + 1) + x, th = (PI * y) / (H - 1), ph = (2 * PI * x) / W - PI, r = 1 / R[y * W + (x % W)], s = Math.sin(th);
    P[k * 3] = s * Math.sin(ph) * r; P[k * 3 + 1] = Math.cos(th) * r; P[k * 3 + 2] = -s * Math.cos(ph) * r;
    U[k * 2] = x / W; U[k * 2 + 1] = y / (H - 1);
  }
  let o = 0;
  for (let y = 0; y < H - 1; y++) for (let x = 0; x < W; x++) {
    const a = y * (W + 1) + x, b = a + W + 1;
    I.set([a, a + 1, b, a + 1, b + 1, b], o); o += 6;
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.BufferAttribute(P, 3));
  g.setAttribute("uv", new THREE.BufferAttribute(U, 2));
  g.setIndex(new THREE.BufferAttribute(I, 1));
  return g;
}

/* three blades turning fast enough to blur */
const fanGeo = new THREE.CircleGeometry(0.68, 72).rotateX(PI / 2);
const fanMat = () => new THREE.ShaderMaterial({
  transparent: true, depthWrite: false, side: THREE.DoubleSide, toneMapped: false, uniforms: { t: { value: 0 }, c: { value: new THREE.Color("#b9ad99") } },
  vertexShader: "varying vec2 q;void main(){q=position.xz;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}",
  fragmentShader: `uniform float t;uniform vec3 c;varying vec2 q;void main(){float r=length(q),a=atan(q.y,q.x)-t;float w=mix(.2,.115,smoothstep(.16,.66,r));float d=abs(fract(a*3./6.28318531)-.5)*2.;d=(1.-d)*1.0472;
float blade=1.-smoothstep(w*.55,w+.34,d);float ring=smoothstep(.11,.14,r)*(1.-smoothstep(.655,.68,r));gl_FragColor=vec4(c*(.82+.3*blade),blade*ring*.72+ring*.05);
#include <colorspace_fragment>
}`,
});

export async function loadRoom(k, r) {
  const used = [];
  try {
    return await build(k, r, used);
  } catch (e) {
    used.forEach(drop);
    throw e;
  }
}
async function build(k, r, used) {
  const picture = (f, o) => (used.push(f), take(f, o));
  const s = small ? "_s" : "", tags = k === "studio" ? ["studio", "studio_d"] : [k];
  const [j, ...pan] = await Promise.all([file(`room_${k}.json`).then((q) => q.json()), ...tags.map((t) => picture(`pano_${t}${s}.webp`, { srgb: true, max: Math.min(r.capabilities.maxTextureSize, small ? 4096 : 8192) }))]);
  const scene = new THREE.Scene(), eye = new V3(...j.eye), live = [];
  pan.forEach((t) => ((t.wrapS = THREE.RepeatWrapping), (t.anisotropy = small ? 4 : 12), r.initTexture(t)));
  const skin = new THREE.Mesh(shell(j, 0.35), photo(pan[0], pan[1]));
  skin.position.copy(eye);
  skin.material.side = THREE.DoubleSide;
  skin.frustumCulled = false;
  scene.add(skin);
  const out = { k, scene, eye, info: j, skin, ready: true, dk: 0, edge: {} };
  // the pictures and boards, photographed again straight on
  const boards = await Promise.all(j.boards.map(async ([key, c]) => {
    const map = await picture(`bd_${k}_${key}.webp`, { srgb: true, max: small ? 700 : 2048 }), g = new THREE.BufferGeometry(), q = c.map((p) => new V3(...p));
    map.anisotropy = 12;
    // a hair closer to you than the wall, but just as large
    const P = q.map((p) => p.clone().sub(eye).multiplyScalar(0.985).add(eye));
    g.setAttribute("position", new THREE.BufferAttribute(new Float32Array(P.flatMap((p) => p.toArray())), 3));
    g.setAttribute("uv", new THREE.BufferAttribute(new Float32Array([0, 1, 1, 1, 1, 0, 0, 0]), 2));
    g.setIndex([0, 1, 2, 0, 2, 3]);
    const m = new THREE.Mesh(g, photo(map, null, { transparent: true, side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4 }));
    m.renderOrder = 1;
    scene.add(m);
    out.edge[key] = q[0].clone().add(q[1]).multiplyScalar(0.5);
    return m;
  }));
  for (const f of j.fans ?? []) {
    const m = new THREE.Mesh(fanGeo, fanMat()), ph = Math.random() * 6;
    m.position.set(...f);
    m.renderOrder = 2;
    scene.add(m);
    live.push((t) => (m.material.uniforms.t.value = ph + t * 11 * (1 - out.dk)));
  }
  // dust, only where the daylight comes in
  if (["home", "iba", "studio", "ads", "bazaar", "tribhuj"].includes(k)) {
    const n = small ? 50 : 110, P = new Float32Array(n * 3), S = Array.from({ length: n }, () => [Math.random() * 6, 0.02 + Math.random() * 0.05, Math.random()]), g = new THREE.BufferGeometry();
    for (let i = 0; i < n; i++) { const a = Math.random() * 6.283, d = 0.7 + Math.random() * 2.1; P.set([eye.x + Math.sin(a) * d, eye.y - 0.8 + Math.random() * 1.7, eye.z - Math.cos(a) * d], i * 3); }
    g.setAttribute("position", new THREE.BufferAttribute(P, 3));
    const m = new THREE.Points(g, new THREE.PointsMaterial({ map: soft(), size: 0.0085, transparent: true, opacity: 0.4, depthWrite: false, color: "#ffeccb", blending: THREE.AdditiveBlending, toneMapped: false }));
    m.frustumCulled = false;
    m.renderOrder = 3;
    scene.add(m);
    live.push((t, dt) => {
      for (let i = 0; i < n; i++) { const [p, v] = S[i]; P[i * 3] += Math.sin(t * 0.3 + p) * v * dt; P[i * 3 + 1] += Math.cos(t * 0.23 + p * 2) * v * dt * 0.6; P[i * 3 + 2] += Math.sin(t * 0.19 + p * 3) * v * dt; }
      g.attributes.position.needsUpdate = true;
      m.material.opacity = 0.4 * (1 - out.dk);
    });
  }
  const steam = (at, size, n, up) => {
    const map = soft();
    for (let i = 0; i < n; i++) {
      const m = new THREE.Sprite(new THREE.SpriteMaterial({ map, transparent: true, depthWrite: false, opacity: 0, color: "#fff6ea", toneMapped: false })), ph = i / n;
      m.renderOrder = 4;
      scene.add(m);
      live.push((t) => {
        const a = (t * 0.22 + ph) % 1, w = Math.sin(t * 0.8 + ph * 19) * 0.5 + Math.sin(t * 1.7 + ph * 7) * 0.3;
        m.position.set(at[0] + w * size * (0.1 + a), at[1] + a * up, at[2] + w * size * 0.15);
        m.scale.set(size * (0.35 + a * 1.1), size * (0.6 + a * 1.9), 1);
        m.material.rotation = w * 0.4;
        m.material.opacity = 0.2 * Math.sin(PI * a) ** 1.4;
      });
    }
  };
  // somebody dropped their ticket on the way in
  if (k === "cinema") {
    const c = document.createElement("canvas"), x = c.getContext("2d");
    c.width = 256; c.height = 120;
    x.fillStyle = "#e9c77c"; x.fillRect(0, 0, 256, 120);
    x.strokeStyle = "#9b2a2a"; x.lineWidth = 4; x.strokeRect(10, 10, 236, 100);
    x.setLineDash([6, 6]); x.beginPath(); x.moveTo(196, 10); x.lineTo(196, 110); x.stroke();
    x.fillStyle = "#9b2a2a"; x.textAlign = "center";
    x.font = "44px Shrikhand, serif"; x.fillText("Taki", 104, 62);
    x.font = "700 20px 'Hind Siliguri', sans-serif"; x.fillText("Admit one", 104, 92);
    x.save(); x.translate(222, 60); x.rotate(-PI / 2); x.fillText("Row 8", 0, 7); x.restore();
    x.globalCompositeOperation = "destination-out";
    for (const px of [0, 256]) { x.beginPath(); x.arc(px, 60, 13, 0, 7); x.fill(); }
    const map = new THREE.CanvasTexture(c);
    map.colorSpace = THREE.SRGBColorSpace;
    const [u, v] = FINDS.cinema.at, a = (u - 0.5) * 2 * PI, b = (0.5 - v) * PI, d = new V3(Math.sin(a) * Math.cos(b), Math.sin(b), -Math.cos(a) * Math.cos(b));
    const m = new THREE.Mesh(new THREE.PlaneGeometry(0.17, 0.08).rotateX(-PI / 2).rotateY(2.5), new THREE.MeshBasicMaterial({ map, transparent: true, color: "#8f6a63", toneMapped: false, depthTest: false }));
    m.position.copy(eye).addScaledVector(d, (eye.y / -d.y) * 0.95);
    m.renderOrder = 1;
    scene.add(m);
  }
  if (k === "tea") {
    steam([0.86, 1.3, -2.62], 0.14, 9, 0.55); steam([-0.12, 0.6, -0.72], 0.05, 6, 0.26); steam([0.1, 0.6, -0.86], 0.05, 6, 0.26);
    await seller(out, live, scene).catch((e) => console.error(e));
  }
  out.step = (t, dt, dk = 0) => {
    out.dk = dk;
    skin.material.uniforms.m.value = out.dk;
    skin.material.uniforms.f.value = 0.94 + 0.04 * Math.sin(t * 9.1) * Math.sin(t * 5.3) + 0.02 * Math.sin(t * 23);
    for (const b of boards) (b.visible = out.dk < 0.98), (b.material.uniforms.o.value = 1 - out.dk);
    for (const f of live) f(t, dt);
  };
  out.free = () => {
    used.splice(0).forEach(drop);
    scene.traverse((o) => o !== scene && (o.geometry !== fanGeo && o.geometry?.dispose(), [o.material].flat().forEach((m) => m?.dispose())));
  };
  return out;
}

/* the man at the tea stall: he pours, stirs and hands it over, all day long */
async function seller(room, live, scene) {
  const L = await lib(), S = shared(), d = S.probes.value.image.data, half = THREE.DataUtils.toHalfFloat;
  // the light where he stands: warm from the bulb above, morning from the front
  const sh = [[2.4, 1.98, 1.55], [0.9, 0.66, 0.44], [0.75, 0.66, 0.54], [0.5, 0.42, 0.3]];
  for (let k = 0; k < 4; k++) for (let x = 0; x < 83; x++) for (let c = 0; c < 3; c++) d[(k * 83 + x) * 4 + c] = half(sh[k][c]);
  S.probes.value.needsUpdate = true;
  const [m] = await person(L, "seller", S, scene, 1, [small ? 1 : 0], false), c = L.clips.tea;
  for (const o of m.mesh) { // the counter hides him from the waist down
    o.material.onBeforeCompile = (s) => {
      s.vertexShader = s.vertexShader.replace("varying vec2 vUv;", "varying vec2 vUv;varying float hY;").replace("vN=n;", "vN=n;hY=w.y;");
      s.fragmentShader = s.fragmentShader.replace("varying vec2 vUv;", "varying vec2 vUv;varying float hY;").replace("void main(){", "void main(){if(hY<.2)discard;");
    };
    o.material.toneMapped = false;
  }
  room.seller = m;
  live.push((t) => {
    m.begin();
    m.add([0.12, 0, -3.12, 0], [c[0], (t * c[2]) % c[1], 0, 1], [0.92, 0.88, 0.8, 1], [1, 1, 1, 0.68]);
    m.end();
  });
}
