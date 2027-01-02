/* The camera, the light, the rickshaw, and going in and out of the buildings */
import * as THREE from "three";
import { EffectComposer } from "three/addons/postprocessing/EffectComposer.js";
import { RenderPass } from "three/addons/postprocessing/RenderPass.js";
import { UnrealBloomPass } from "three/addons/postprocessing/UnrealBloomPass.js";
import { loadScene, loadRickshaw, picture, lights, small, file, wet } from "./assets.js";
import { Life } from "./life.js";
import { loadRoom } from "./room.js";
import { Road, Mirror, WIDE, TIGHT } from "./road.js";
import { TONE, lastPass } from "./look.js";

/* metres along the road. These match tools/blender/street.py */
const S = [4, 34, 64, 92, 104, 136, 166, 196, 230, 262, 296];
export const LAST = S.length - 1;
const RIDE = { c: [6.6, 0.5, 2.35], l: [12, 0, 2.2] };
/* camera at each stop: [metres behind, side, height], look: [metres ahead, side, height] */
const CAM = [
  { c: [3.9, 1.5, 1.75], l: [0.2, -0.1, 1.12] },
  { c: [8.2, -1.7, 2.2], l: [1.2, 2.9, 2.35] },
  { c: [7.4, 2.5, 2.1], l: [0.8, -4.2, 3.0] },
  { c: [6.0, -0.9, 1.9], l: [6, 1.6, 1.9] },
  { c: [13, -2.6, 2.5], l: [1.5, 2.8, 5.6] },
  { c: [8.6, 2.6, 2.2], l: [0.8, -4.8, 2.9] },
  { c: [10, -2.6, 2.4], l: [0.8, 2.9, 4.1] },
  { c: [8.6, 1.6, 2.1], l: [2.6, -2.2, 3.1] },
  { c: [15.5, -2.6, 2.4], l: [1.6, 2.4, 5.5] },
  { c: [7.4, 2.6, 2.2], l: [0.8, -4.0, 2.7] },
  { c: [6.4, -2.4, 2.05], l: [5.6, 2.9, 1.9] },
];
/* street piece i covers SPAN[i], with its own time of day */
const SPAN = [[-18, 19], [19, 49], [49, 80], [80, 120], [120, 151], [151, 181], [181, 215], [215, 245], [245, 282], [282, 400]];
/* [exposure, haze colour, haze start, haze end, sky picture, sky strength] */
const DAY = [
  [0.85, "#c9d6e2", 30, 260, 0, 0.9], [0.95, "#e6c9a4", 26, 230, 0, 0.9], [0.9, "#e7a283", 22, 200, 2, 0.8],
  ...Array(6).fill([1.45, "#141a38", 16, 150, 4, 0.075]), [0.85, "#f0c3a0", 45, 340, 9, 0.42],
];
/* the doors: [which building side, metres along the wall, metres back from the pavement] */
const DOOR = { home: [1, -1.7, 0, 1], cinema: [-1, 0, 0, 2], studio: [1, 2.2, 0, 4], iba: [-1, 0, 5.2, 5], tribhuj: [1, -2.4, 0, 6], events: [-1, 0, 0, 7], ads: [1, 2.6, 0, 8], bazaar: [-1, 0, 0, 9], tea: [1, 0, -0.6, 10] };
/* she stands in the road until somebody rings */
const COW = { s: 53, side: 0.75 };
const PLACE = { home: 34, cinema: 64, studio: 104, iba: 136, tribhuj: 166, events: 196, ads: 230, bazaar: 262, tea: 300 };

export function frame(s) {
  const dx = (7 / 46) * Math.cos(s / 46), l = Math.hypot(dx, 1);
  return { x: 7 * Math.sin(s / 46), z: -s, tx: dx / l, tz: -1 / l, rx: 1 / l, rz: dx / l, h: Math.atan2(-dx, 1) };
}
function at(s, side, y, out = new THREE.Vector3()) {
  const f = frame(s);
  return out.set(f.x + f.rx * side, y, f.z + f.rz * side);
}
const V3 = THREE.Vector3, clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v)), sm = (t) => t * t * (3 - 2 * t), lerp = (a, b, t) => a + (b - a) * t;
/* the other traffic uses the side of the road the camera is not on */
const lane = (s) => {
  let i = 0;
  while (i < LAST && s > (S[i] + S[i + 1]) / 2) i++;
  const side = (k) => -Math.sign(CAM[clamp(k, 0, LAST)].c[1]), m = i < LAST ? (S[i] + S[i + 1]) / 2 : 1e9, m0 = i ? (S[i - 1] + S[i]) / 2 : -1e9;
  if (m - s < 4) return lerp(side(i), side(i + 1), sm(0.5 - (m - s) / 8));
  if (s - m0 < 4) return lerp(side(i - 1), side(i), sm(0.5 + (s - m0) / 8));
  return side(i);
};
const ease5 = (t) => t * t * t * (t * (6 * t - 15) + 10);

/* a spring that never overshoots: this is what makes every move start and stop softly */
class Spring {
  constructor(v, k) { this.p = v; this.v = v.clone().set(0, 0, 0); this.k = k; }
  to(g, dt) {
    const w = this.k, e = Math.exp(-w * dt);
    for (const a of ["x", "y", "z"]) {
      const d = this.p[a] - g[a], c = this.v[a] + w * d;
      this.p[a] = g[a] + (d + c * dt) * e;
      this.v[a] = (this.v[a] - w * c * dt) * e;
    }
  }
  set(g) { this.p.copy(g); this.v.set(0, 0, 0); }
}

export class Ride {
  constructor(canvas, { still, ...cb }) {
    Object.assign(this, { canvas, still, cb, t: 0, u: 0, v: 0, off: 0, offv: 0, steer: 0, cow: { at: 0 }, last: -1, idle: 9, segs: [], rooms: {}, power: 1, room: null, trip: null, clean: [] });
    const r = (this.r = new THREE.WebGLRenderer({ canvas, antialias: true, stencil: true, powerPreference: "high-performance" }));
    this.maxPR = Math.min(devicePixelRatio || 1, small ? 1.6 : 2);
    r.setPixelRatio(this.maxPR);
    r.toneMapping = TONE;
    r.shadowMap.enabled = true;
    r.shadowMap.type = THREE.PCFSoftShadowMap;
    this.scene = new THREE.Scene();
    this.scene.fog = new THREE.Fog("#c9d6e2", 30, 260);
    this.cam = new THREE.PerspectiveCamera(45, 1, 0.08, 900);
    this.pm = new THREE.PMREMGenerator(r);
    this.sh = Array.from({ length: 9 }, () => new V3());
    this.glow = { value: 1 };
    this.eye = new Spring(new V3(), 5.2);
    this.look = new Spring(new V3(), 5.2);
    this.g1 = new V3(); this.g2 = new V3(); this.q = new V3();
    this.mx = this.my = this.lx = this.ly = this.yaw = this.pitch = this.gyaw = this.gpitch = 0;
    this.sunDir = new V3(0.4, 1, 0.3);
    this.sun = new THREE.DirectionalLight("#fff", 1);
    this.sun.castShadow = true;
    this.sun.shadow.mapSize.setScalar(small ? 1024 : 2048);
    Object.assign(this.sun.shadow.camera, { left: -2.6, right: 2.6, top: 2.8, bottom: -2.8, near: 0.5, far: 26 });
    this.sun.shadow.radius = 3;
    this.sun.shadow.bias = -0.0006;
    this.sun.shadow.normalBias = 0.02;
    this.scene.add(this.sun, this.sun.target);
    this.makeSky();
  }
  async load(onProgress) {
    let n = 0;
    const tick = (p) => p.then((x) => (onProgress?.(++n / 4), x));
    const { skies: k, mean } = await lights();
    this.k = k;
    this.mean = mean ?? {};
    this.mix = null;
    const [rk, a, b] = await Promise.all([
      tick(loadRickshaw(this.sh, null, this.glow)), tick(this.segment(0)), tick(this.segment(1)), tick(this.sky(0)),
    ]);
    if (this.dead) return;
    this.rk = rk;
    this.makeEnvMix(a.env[0]);
    rk.root.traverse((o) => o.isMesh && [o.material].flat().forEach((m) => { m.envMap = this.env.texture; m.needsUpdate = true; }));
    this.body = new THREE.Group();
    this.body.add(rk.root);
    this.scene.add(this.body);
    this.makeFloor();
    this.road = new Road(this, S, frame, lane);
    this.resize();
    this.ro = new ResizeObserver(() => this.resize());
    this.ro.observe(this.canvas);
    this.pose(0, 1, true);
    await this.r.compileAsync?.(this.scene, this.cam);
    this.start();
    // the rest of the street arrives while you look around. A phone only fetches what's coming up next
    if (!small) (async () => {
      for (let i = 2; i < SPAN.length && !this.dead; i++) await this.segment(i).catch(() => 0);
    })();
    this.wake().catch((e) => console.error(e));
  }
  /* the neighbourhood comes to life as soon as it has arrived */
  async wake() {
    const j = await (await file("street.json")).json();
    if (this.dead) return;
    const life = new Life(this.scene, { frame, lane, spots: j.spots, still: this.still });
    life.hard = j.hard;
    await life.load();
    this.life = life;
    this.pn = -1; // hand over the measured light again
    await this.r.compileAsync?.(life.group, this.cam, this.scene);
  }
  segment(i) {
    if (this.segs[i]) return this.segs[i];
    if (!this.skyT[DAY[i][4]]) this.sky(DAY[i][4]).catch((e) => console.error(e));
    this.segs[i] = loadScene(`seg${i}`, { pmrem: this.pm, lights: ["a", "p"] }).then((s) => {
      this.scene.add(s.group);
      s.group.visible = false;
      s.i = i;
      const pr = s.info.probes; // how bright this piece is by itself, so one time of day can melt into the next
      if (pr?.length) this.mean[i] = [0, 1, 2].map((c) => pr.reduce((m, q) => m + q.a[0][c], 0) / pr.length);
      this.segs[i].ok = s;
      this.r.compileAsync?.(s.group, this.cam, this.scene);
      return s;
    });
    const q = this.segs[i];
    q.catch((e) => {
      console.error(e);
      q.bad = true;
      setTimeout(() => this.segs[i] === q && delete this.segs[i], 4000); // then it may be asked for again
    });
    return q;
  }
  /* asks for the street around u, and says whether it has arrived */
  ready(u) {
    const s = this.s(clamp(u, 0, LAST));
    let ok = true;
    SPAN.forEach(([a, b], i) => {
      if (b < s - 12 || a > s + 40) return;
      this.segment(i);
      if (!this.segs[i].ok && !this.segs[i].bad) ok = false;
    });
    return ok;
  }
  sky(i) {
    return picture(`sky${i}.webp`, { mips: false, max: small ? 1024 : 2048 }).then((t) => (this.skyT[i] = t));
  }
  makeSky() {
    this.skyT = {};
    const u = (this.su = { a: { value: null }, b: { value: null }, ka: { value: 1 }, kb: { value: 1 }, m: { value: 0 }, fog: { value: new THREE.Color() }, ta: { value: new V3(1, 1, 1) }, tb: { value: new V3(1, 1, 1) } });
    this.dome = new THREE.Mesh(
      new THREE.SphereGeometry(700, 48, 24),
      new THREE.ShaderMaterial({
        side: THREE.BackSide, depthWrite: false, fog: false, uniforms: u,
        vertexShader: "varying vec3 p;void main(){p=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}",
        fragmentShader: `uniform sampler2D a,b;uniform float ka,kb,m;uniform vec3 fog,ta,tb;varying vec3 p;
void main(){vec3 d=normalize(p);vec2 q=vec2(atan(d.x,-d.z)/6.2831853+.5,min(acos(clamp(max(d.y,-.12),-1.,1.))/3.14159265*1024./660.,.999));
vec3 x=texture2D(a,q).rgb;vec3 y=texture2D(b,q).rgb;vec3 c=mix(x*x*ka*ta,y*y*kb*tb,m);
c=mix(c,fog,1.-smoothstep(-.02,.16,d.y));gl_FragColor=vec4(c,1.);
#include <tonemapping_fragment>
#include <colorspace_fragment>
}`,
      })
    );
    this.dome.renderOrder = -1;
    this.dome.frustumCulled = false;
    this.scene.add(this.dome);
  }
  /* reflections on the rickshaw fade from one place to the next */
  makeEnvMix(like) {
    this.env = like.clone();
    this.env.texture.mapping = THREE.CubeUVReflectionMapping;
    const u = (this.eu = Object.fromEntries(["a", "b", "c", "d"].map((k) => [k, { value: null }])));
    u.w = { value: new THREE.Vector4() };
    this.eq = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ uniforms: u, depthTest: false, depthWrite: false, toneMapped: false,
      vertexShader: "varying vec2 q;void main(){q=uv;gl_Position=vec4(position.xy,0.,1.);}",
      fragmentShader: "uniform sampler2D a,b,c,d;uniform vec4 w;varying vec2 q;void main(){gl_FragColor=vec4(texture2D(a,q).rgb*w.x+texture2D(b,q).rgb*w.y+texture2D(c,q).rgb*w.z+texture2D(d,q).rgb*w.w,1.);}" }));
    this.eq.frustumCulled = false;
    this.ecam = new THREE.Camera();
  }
  makeFloor() {
    const g = new THREE.PlaneGeometry(9, 11, 1, 1).rotateX(-Math.PI / 2);
    this.shade = new THREE.Mesh(g, new THREE.ShadowMaterial({ opacity: 0.6 }));
    this.shade.receiveShadow = true;
    this.shade.position.y = 0.062;
    // the darkness right where the tyres meet the road
    const c = document.createElement("canvas");
    c.width = 128; c.height = 256;
    const x = c.getContext("2d");
    const blob = (px, py, rx, ry, a) => { x.save(); x.translate(px, py); x.scale(rx, ry); const q = x.createRadialGradient(0, 0, 0, 0, 0, 1); q.addColorStop(0, `rgba(4,3,8,${a})`); q.addColorStop(1, "rgba(4,3,8,0)"); x.fillStyle = q; x.fillRect(-1, -1, 2, 2); x.restore(); };
    const X = (m) => 64 + m * 58, Y = (m) => 178 - m * 66; // metres -> pixels
    blob(X(0), Y(0), 56, 48, 0.62); blob(X(0), Y(0.8), 22, 80, 0.35);
    for (const [a, b] of [[-0.52, 0], [0.52, 0], [0, 1.5]]) blob(X(a), Y(b), 8, 20, 0.9);
    this.blob = new THREE.Mesh(new THREE.PlaneGeometry(128 / 58, 256 / 66).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(c), transparent: true, depthWrite: false, toneMapped: false }));
    this.blob.position.set(0, 0.058, (178 / 66 - 128 / 66) * -1 + 0);
    this.body.add(this.shade, this.blob);
  }
  start() {
    this.clock = performance.now();
    const loop = (now) => {
      this.raf = requestAnimationFrame(loop);
      const ms = now - this.clock;
      this.clock = now;
      if (this.paused || document.hidden) return;
      // a slow device gets a lighter picture instead of a jerky one
      if (ms < 2000) this.avg = (this.avg ?? 14) * 0.96 + Math.min(ms, 120) * 0.04;
      if (this.avg > 24 && now - (this.cut ?? 0) > 1500) {
        this.cut = now;
        this.avg = 16;
        if (this.mirror && !this.noMirror) (this.noMirror = true), (wet.on.value = 0);
        else if (this.fx && !this.noFx) this.noFx = true;
        else if (this.r.getPixelRatio() > 0.75) this.r.setPixelRatio(Math.max(0.7, this.r.getPixelRatio() * 0.8));
        this.resize();
      }
      this.step(Math.min(0.05, ms / 1000), now / 1000);
    };
    this.raf = requestAnimationFrame(loop);
  }
  resize() {
    const w = this.canvas.clientWidth, h = this.canvas.clientHeight;
    if (!w || !h) return;
    this.w = w; this.h = h;
    this.r.setSize(w, h, false);
    this.narrow = clamp((1.35 - w / h) / 0.85);
    this.lens();
    if (!small && !this.noFx) {
      if (!this.fx) {
        this.fx = new EffectComposer(this.r, new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, samples: 4, stencilBuffer: true, depthTexture: new THREE.DepthTexture(4, 4, THREE.UnsignedInt248Type, undefined, undefined, undefined, undefined, undefined, undefined, THREE.DepthStencilFormat) }));
        this.fx.addPass((this.rp = new RenderPass(this.scene, this.cam)));
        this.fx.addPass((this.bloom = new UnrealBloomPass(new THREE.Vector2(256, 256), 0.28, 0.6, 1)));
        // a single glint must not fog half the picture
        const hp = this.bloom.materialHighPassFilter;
        hp.fragmentShader = hp.fragmentShader.replace(/(vec4 texel = texture2D\( tDiffuse, vUv \);)/, "$1\n texel = vec4(min(max(texel.rgb, 0.), vec3(6.)), 1.);");
        hp.needsUpdate = true;
        this.fx.addPass((this.last_ = lastPass()));
      }
      if (!this.noMirror) (this.mirror ??= new Mirror()).size(w * this.r.getPixelRatio(), h * this.r.getPixelRatio());
      this.fx.setPixelRatio(this.r.getPixelRatio());
      this.fx.setSize(w, h);
      this.last_.uniforms.px.value.set(1, 1).divide(this.r.getDrawingBufferSize(new THREE.Vector2()));
    }
  }
  lens() {
    const { cam, w, h, narrow } = this, inside = !!this.room;
    cam.aspect = w / h;
    cam.fov = inside ? (this.fov = this.wide()) : 46 + narrow * 20;
    // keep the subject clear of the card: right of it on wide screens, above it on phones
    cam.setViewOffset(w, h, -(inside ? (w > 640 ? Math.min(0.2 * w, 225) : 0) : w * 0.13 * (1 - narrow)), h * (inside ? 0.17 : 0.14) * narrow, w, h);
    cam.updateProjectionMatrix();
  }

  /* ---- driving ---- */
  move(d) {
    if (this.room || this.trip) return;
    this.t = clamp(this.t + d, 0, LAST);
    this.idle = 0;
    this.auto = false;
  }
  go(i) {
    i = clamp(i, 0, LAST);
    if (this.room) this.leave();
    if (this.trip) return void (this.next = i);
    this.auto = true;
    // next door: ride there. Across town: fade, and roll up to it
    if (Math.abs(i - this.u) > (this.still ? 0.01 : 2.3)) this.trip = { t: 0, len: this.still ? 0.4 : 1.1, cut: i };
    else this.t = i;
  }
  s(u) {
    const i = Math.min(LAST - 1, Math.floor(u));
    return lerp(S[i], S[i + 1], u - i);
  }
  /* where the camera wants to be when the rickshaw is at u */
  aim(u, eye, look) {
    const i = Math.min(LAST, Math.round(u)), a = Math.abs(u - i), w = 1 - sm(clamp((a - 0.04) / 0.34)), s = this.s(u), c = CAM[i], n = this.narrow ?? 0;
    const p = (k, j) => lerp(RIDE[k][j], c[k][j], w), far = 1 + n * 0.28;
    // it follows him across the road, but not all the way
    at(s - p("c", 0) * far, clamp(p("c", 1) + this.off * 0.35, -2.7, 2.7), p("c", 2), eye);
    at(s + p("l", 0), p("l", 1) + this.off * 0.45, p("l", 2), look);
  }
  pose(dt, time, snap) {
    this.aim(this.u, this.g1, this.g2);
    if (snap) return this.eye.set(this.g1), this.look.set(this.g2);
    this.eye.to(this.g1, dt);
    this.look.to(this.g2, dt);
  }
  step(dt, time) {
    this.time = time;
    if (this.trip) this.travel(dt);
    this.lx += (this.mx - this.lx) * Math.min(1, dt * 3.5);
    this.ly += (this.my - this.ly) * Math.min(1, dt * 3.5);
    const room = this.room && this.rooms[this.room];
    if (room) this.inside(room, dt, time);
    else this.street(dt, time);
    const { cam } = this, sway = this.still ? 0 : 1;
    cam.position.copy(this.eye.p);
    if (!this.still) {
      const k = room ? 0 : clamp(Math.abs(this.v) / 7);
      cam.position.y += Math.sin(time * 1.3) * 0.004 + (Math.sin(time * 6.1) * 0.007 + Math.sin(time * 9.7 + 1) * 0.004) * k;
      cam.position.x += Math.sin(time * 3.3 + 2) * 0.01 * k;
    }
    if (room) {
      cam.rotation.set(this.pitch - this.ly * 0.03 * sway, -this.yaw - this.lx * 0.05 * sway, 0, "YXZ");
      if (Math.abs(cam.fov - this.fov) > 0.01) (cam.fov = this.fov), cam.updateProjectionMatrix();
    } else {
      cam.lookAt(this.look.p);
      cam.rotateY(-this.lx * 0.06 * sway);
      cam.rotateX(-this.ly * 0.03 * sway);
    }
    cam.updateMatrixWorld();
    this.cb.onFrame?.(this);
    const sc = room ? room.scene : this.scene;
    this.r.toneMapping = room ? THREE.NoToneMapping : TONE;
    if (room) (this.r.toneMappingExposure = 1), this.bloom && ((this.bloom.threshold = 0.93), (this.bloom.strength = 0.1));
    // the street is drawn a second time, upside down, only while there is water close enough to see it in, and then every other frame
    const at = this.s(this.u), water = (at > 30 && at < 290) || this.road?.puddles.some((p) => p.s > at - 5 && p.s < at + 30), due = (this.mirOdd = !this.mirOdd) || Math.abs(at - (this.mirAt ?? -99)) > 1;
    if (this.mirror && !this.noMirror) wet.on.value = water ? 1 : 0;
    if (this.mirror && !this.noMirror && !room && !this.trip?.done && water && due) {
      this.mirAt = at;
      const hide = [this.road.drops];
      for (const q of this.segs) if (q?.ok?.group.visible) hide.push(...(q.ok.roads ??= q.ok.mats.filter((m) => m.name === "road")));
      this.mirror.render(this.r, sc, cam, hide.filter((x) => x.visible));
    }
    if (this.fx && !this.noFx) {
      this.rp.scene = sc;
      Object.entries({ t: this.still ? 0 : time, film: room ? 0 : 1, sharp: room ? 0.22 : 0.34, dim: room ? 0.16 : 0.3, far: room ? 0 : Math.min(2.6, this.h * this.r.getPixelRatio() * 0.0019), toneMappingExposure: this.r.toneMappingExposure }).forEach(([k, v]) => (this.last_.uniforms[k].value = v));
      this.last_.uniforms.nf.value.set(this.cam.near, this.cam.far);
      this.fx.render();
    } else this.r.render(sc, cam);
  }
  street(dt, time) {
    // roll to a stop when the visitor lets go near one
    this.idle += dt;
    const near = Math.round(this.t);
    if (!this.auto && this.idle > 0.35 && Math.abs(this.t - near) < 0.42) this.t += (near - this.t) * Math.min(1, dt * 2.6);
    const v0 = this.v ?? 0;
    if (this.still) (this.u = this.t), (this.v = 0);
    else {
      // a loaded rickshaw: it takes a few pedal strokes to get going, and brakes in time for the stop
      let D = this.s(this.t) - this.s(this.u);
      const c = this.cow, gap = COW.s - 3.6 - this.s(this.u);
      if (!c.at && gap < -1) c.at = 99; // came from the other side, or faded past her
      if (!c.at && this.life?.on && D > gap && gap > -1) {
        D = Math.max(0, gap);
        if (gap < 0.5 && !c.met) (c.met = time), this.cb.onCow?.(true);
      }
      if (!c.at && c.met && time - c.met > 7) this.shoo(time); // she moves on by herself in the end
      const way = D === 0 || this.ready(this.u + Math.sign(D) * 0.4), far = Math.abs(D);
      const top = 7.5 + 5 * clamp((far - 14) / 40), want = way ? Math.sign(D) * Math.min(top, Math.sqrt(2 * 2.7 * far) * 0.94, far * 1.9) : 0;
      const push = 3.3 * (1 + 0.4 * Math.sin((this.ped ?? 0) * 2)), brake = 5.2;
      const up = Math.abs(want) > Math.abs(this.v ?? 0) && want * (this.v ?? 0) >= 0;
      // force builds up and dies away, it never switches on
      const pull = clamp((want - this.v) * 7, -(up ? push : brake), up ? push : brake);
      this.force = (this.force ?? 0) + clamp(pull - (this.force ?? 0), -17 * dt, 17 * dt);
      this.v += this.force * dt;
      const i = Math.min(LAST - 1, Math.floor(this.u));
      this.u = clamp(this.u + (this.v * dt) / (S[i + 1] - S[i]), 0, LAST);
      if (far < 0.004 && Math.abs(this.v) < 0.02) (D === this.s(this.t) - this.s(this.u) || Math.abs(this.t - this.u) < 1e-3) && (this.u = this.t), (this.v = this.force = 0);
    }
    const acc = clamp((this.v - v0) / Math.max(dt, 0.004), -6, 6);
    const u = this.u, s = this.s(u), ds = s - (this.ps ?? s), i = Math.round(u);
    this.ps = s;
    if (i !== this.last) {
      this.last = i;
      this.cb.onStop(i);
      this.ready(i);
      this.ready(i + 1);
      this.tidy();
      for (const k in DOOR) if (Math.abs(DOOR[k][3] - i) < (k === "studio" ? 1.1 : 0.6)) this.want(k).catch((e) => (console.error(e), delete this.rooms[k]));
    }
    // steering: free in the middle of a ride, and straight again in time for the stop
    const L = lane(s), free = this.still ? 0 : clamp(Math.abs(this.v) / 3) * clamp((Math.abs(this.s(this.t) - s) - 1) / 5), to = clamp(this.steer, -1, 1) * free, lim = -L * to > 0 ? lerp(TIGHT, WIDE, clamp(Math.abs(L))) : TIGHT;
    this.out = -L;
    this.reach = lerp(TIGHT, WIDE, clamp(Math.abs(L)));
    const w = 5.6, h1 = Math.min(dt, 0.033);
    this.offv += (w * w * (to * lim - this.off) - 2 * w * this.offv) * h1;
    this.off += this.offv * h1;
    if (this.still) this.off = this.offv = 0;
    const lean = Math.atan2(this.offv, Math.max(2.5, Math.abs(this.v))) * Math.sign(this.v || 1);
    this.pose(dt, time, this.still);
    // rickshaw
    const f = frame(s), ahead = frame(s + 3), rk = this.rk, turn = ds / 0.355;
    this.body.position.set(f.x + f.rx * this.off, 0, f.z + f.rz * this.off);
    this.body.rotation.y = f.h - lean * 0.8;
    // the body rides on its springs: it leans back when he pushes off, dips when he brakes, and feels the road
    if (!this.still) {
      const v = Math.abs(this.v), n = (x) => Math.sin(x * 1.93) * 0.5 + Math.sin(x * 4.71 + 1.3) * 0.3 + Math.sin(x * 11.3 + 0.4) * 0.2, k = clamp(v / 6), hole = Math.max(0, Math.sin(s * 0.41 + 2) - 0.985) * 1.4;
      const B = (this.bd ??= { y: 0, p: 0, r: 0, vy: 0, vp: 0, vr: 0 }), h = Math.min(dt, 0.033);
      const go = (x, w, to, c) => { B["v" + x] += (w * w * (to - B[x]) - 2 * c * w * B["v" + x]) * h; B[x] += B["v" + x] * h; };
      this.ac = (this.ac ?? 0) + (acc - (this.ac ?? 0)) * Math.min(1, dt * 9);
      go("y", 17, (n(s) * 0.007 - hole * 0.5) * k, 0.22);
      go("p", 11, this.ac * 0.0042 + n(s + 40) * 0.0036 * k, 0.24);
      go("r", 9, n(s * 0.8 + 90) * 0.008 * k + Math.sin(this.ped ?? 0) * 0.0085 * clamp(v / 2) * (this.drive ?? 0) - (ahead.h - f.h) * v * 0.022 + lean * 0.05, 0.26);
    }
    const B = this.bd ?? { y: 0, p: 0, r: 0 };
    rk.root.position.y = 0.052 + B.y;
    rk.root.rotation.set(B.p, 0, B.r);
    for (const w of ["wheel_L", "wheel_R", "wheel_F"]) rk.n[w].rotation.x -= turn;
    const steer = clamp((ahead.h - f.h) * 2.2 - lean * 0.9 + (this.still ? 0 : Math.sin((this.ped ?? 0) + 0.6) * 0.022 * clamp(Math.abs(this.v) / 2) * (1.25 - clamp(Math.abs(this.v) / 8))), -0.4, 0.4);
    rk.n.steer.rotation.y += (steer - rk.n.steer.rotation.y) * Math.min(1, dt * 4);
    // he pedals while speeding up and cruising, and lets it roll when he wants to stop
    const drive = !this.still && acc < -0.9 ? 0 : 1;
    this.drive = (this.drive ?? 1) + (drive - (this.drive ?? 1)) * Math.min(1, dt * 5);
    this.ped = (this.ped ?? 0) + Math.max(0, turn) * 0.42 * this.drive;
    rk.n.crank.rotation.x = -this.ped;
    rk.n.pedal_L.rotation.x = rk.n.pedal_R.rotation.x = this.ped;
    rk.mix.setTime((((this.ped / (Math.PI * 2)) % 1) + 1) % 1 * rk.turn);
    // the lamp and the tassels swing like the pendulums they are
    this.sv = ((this.sv ?? 0) + (-31 * Math.sin(this.sw ?? 0) - (this.ac ?? 0) * 1.5 + (B.vy ?? 0) * 6) * Math.min(dt, 0.033)) * Math.exp(-dt * 1.5);
    this.sw = clamp((this.sw ?? 0) + this.sv * Math.min(dt, 0.033), -0.6, 0.6);
    rk.n.tassels.rotation.x = this.still ? 0 : this.sw * 0.8 + Math.sin(time * 2.1) * 0.03 + Math.sin(time * 7 + s) * 0.03 * clamp(Math.abs(this.v) / 5);
    rk.n.lamp.rotation.x = this.still ? 0 : this.sw;
    this.light(u, s, dt, time);
    this.herd(dt, time);
    this.life?.step(dt, s, this.v, this.cam, this.power, this.day);
    this.road.step(dt, s, this.off, this.v, time, this.body.position);
  }
  /* ---- the cow in the road ---- */
  herd(dt, time) {
    const c = this.cow, out = -lane(COW.s);
    if (!this.life) return;
    if (c.at && c.at < 90) c.gone = (c.gone ?? 0) + dt * 1.25 * sm(clamp((time - c.at) * 1.5));
    const far = 2.7; // onto the edge of the road, where she starts to eat
    this.life.cow = this.still ? null : { s: COW.s, side: out * (c.at > 90 ? far : Math.min(far, COW.side + (c.gone ?? 0))), out, walk: c.at && c.at < 90 && COW.side + (c.gone ?? 0) < far };
  }
  shoo(time = this.time) {
    const c = this.cow, gap = COW.s - this.s(this.u);
    if (c.at || gap > 16 || gap < 0) return;
    c.at = time;
    this.cb.onCow?.(false);
  }
  /* somebody rang */
  rang() {
    if (this.room || this.trip) return;
    this.life?.startle(this.s(this.u));
    this.shoo();
  }
  /* back to the start, with the flowers out on the road again */
  again() {
    this.road.reset();
    this.cow = { at: 0 };
    this.go(0);
  }
  light(u, s, dt, time) {
    // load-shedding: the power goes at stop 3 and comes back on the way to the studio
    let on = u > 2.72 && u < 3.5 ? 0 : 1;
    if (!this.still && ((u > 2.6 && u < 2.72) || (u >= 3.5 && u < 3.62))) on = Math.sin(time * 41) + Math.sin(time * 17) > 0.2 ? 1 : 0.1;
    this.power += (on - this.power) * Math.min(1, dt * 16);
    this.glow.value = this.power;
    // which two places are we between
    let i = SPAN.findIndex((q) => s < q[1]);
    if (i < 0) i = SPAN.length - 1;
    const mid = (k) => k === 3 ? 87 : (SPAN[k][0] + Math.min(SPAN[k][1], 312)) / 2, dir = s > mid(i) ? 1 : -1, o = clamp(i + dir, 0, SPAN.length - 1);
    const m = o === i ? 0 : clamp(Math.abs(s - mid(i)) / Math.abs(mid(o) - mid(i))), A = this.segs[i]?.ok, B = this.segs[o]?.ok ?? A, a = DAY[i], b = DAY[o];
    const w = sm(m), dark = 1 - this.power;
    this.expo = lerp(a[0], b[0], w) * (1 + dark * 0.9);
    this.r.toneMappingExposure = this.expo;
    if (this.bloom) (this.bloom.threshold = 1.1 / this.expo), (this.bloom.strength = 0.08 + 0.2 * lerp(+(a[4] === 4), +(b[4] === 4), w));
    const c1 = this.c1 ?? (this.c1 = new THREE.Color()), fog = this.scene.fog;
    fog.color.set(a[1]).multiplyScalar(a[4] === 4 ? 0.16 : 1).lerp(c1.set(b[1]).multiplyScalar(b[4] === 4 ? 0.16 : 1), w);
    fog.near = lerp(a[2], b[2], w);
    fog.far = lerp(a[3], b[3], w);
    const ta = this.skyT[a[4]], tb = this.skyT[b[4]] ?? ta;
    if (ta) {
      for (const [n, q] of [["ta", a], ["tb", b]]) q[4] === 4 ? this.su[n].value.set(0.55, 0.72, 1.5) : this.su[n].value.set(1, 1, 1);
      this.su.a.value = ta; this.su.b.value = tb;
      this.su.ka.value = this.k[a[4]] * a[5]; this.su.kb.value = (this.k[b[4]] ?? 1) * b[5]; this.su.m.value = w;
    }
    this.su.fog.value.copy(fog.color);
    this.dome.position.set(this.eye.p.x, 0, this.eye.p.z);
    for (const q of this.segs) {
      const g = q?.ok;
      if (!g) continue;
      g.group.visible = SPAN[g.i][1] > s - 26 && SPAN[g.i][0] < s + (small ? 85 : 125);
      g.u.mixAB.value.set(1, this.power);
      const open = g.i === 9 ? 1 - 0.6 * lerp(+(a[4] === 4), +(b[4] === 4), w) : 1; // fields have no houses to shade them: at night that's too bright
      const me = this.mean[g.i], x = this.mean[i], y = this.mean[o] ?? x;
      if (me && x) g.u.tint.value.set(...[0, 1, 2].map((c) => clamp(lerp(x[c], y[c], w) / me[c], 0.003, 14) * open));
      this.life?.S.segT.value[g.i].copy(g.u.tint.value);
      g.u.glow.value = this.power;
      g.u.amb.value.set(0.022, 0.027, 0.048).multiplyScalar(lerp(+(a[4] === 4), +(b[4] === 4), w)); // the glow of the city at night
      const e0 = g.env[this.power > 0.4 ? 2 : 0].texture;
      if (g.e !== e0) (g.e = e0), g.mats.forEach((x) => (x.envMap = e0));
    }
    if (!A) return;
    // light on the rickshaw, from the nearest two measured spots
    const pr = this.probes(), j = clamp(pr.findIndex((q) => q.s > s), 1, pr.length - 1), p = pr[j - 1], q = pr[j], v = clamp((s - p.s) / (q.s - p.s));
    for (let k = 0; k < 9; k++) this.sh[k].fromArray(p.a[k]).lerp(this.q.fromArray(q.a[k]), v).addScaledVector(this.q.fromArray(p.p[k]).lerp(this.g1.fromArray(q.p[k]), v), this.power);
    const sv = lerp(p.sun, q.sun, v), lum = (x) => x.x * 0.3 + x.y * 0.6 + x.z * 0.1;
    // direct sun when it reaches the road, otherwise the strongest lamp nearby decides where the shadow falls
    const D = this.g1.set(lum(this.sh[3]), Math.max(0.0001, lum(this.sh[1])), lum(this.sh[2])).normalize();
    D.y = Math.max(D.y, 0.55);
    const day = sv * (p.seg === i || p.seg === o ? 1 : 0) * (p.sunc[0] > 1 ? 1 : 0);
    D.lerp(this.q.fromArray(p.sund).setY(Math.max(p.sund[1], 0.3)), day).normalize();
    this.sunDir.lerp(D, Math.min(1, dt * 3 + (this.lit ? 0 : 1))).normalize();
    this.lit = true;
    this.sun.color.setRGB(...p.sunc.map((x) => x / Math.max(...p.sunc)));
    this.sun.intensity = Math.max(0.0001, Math.max(...p.sunc) * sv);
    this.sun.target.position.copy(this.body.position).add(this.q.set(frame(s).tx * 0.6, 0.8, frame(s).tz * 0.6));
    this.sun.position.copy(this.sun.target.position).addScaledVector(this.sunDir, 12);
    this.shade.material.opacity = lerp(0.42, 0.74, day);
    this.day = { color: this.sun.color, k: Math.max(...p.sunc) * (p.sunc[0] > 1 ? 1 : 0), dir: (this.sd ??= new V3()).fromArray(p.sund).setY(Math.max(p.sund[1], 0.34)).normalize() };
    // reflections
    const C = B.env[0] ? B : A, e = this.eu;
    e.a.value = A.env[0].texture; e.b.value = A.env[1].texture; e.c.value = C.env[0].texture; e.d.value = C.env[1].texture;
    const key = `${i}${o}${w.toFixed(2)}${this.power.toFixed(2)}${C.i}`;
    if (key !== this.ekey) {
      this.ekey = key;
      e.w.value.set(1 - w, (1 - w) * this.power, w, w * this.power);
      this.r.setRenderTarget(this.env);
      this.r.render(this.eq, this.ecam);
      this.r.setRenderTarget(null);
    }
  }
  probes() {
    // the measured light is tiny, so it stays when its piece of street goes
    const seen = (this.seen ??= []);
    let fresh = this.pn < 0;
    for (const q of this.segs) if (q?.ok && !seen[q.ok.i]) (seen[q.ok.i] = { info: q.ok.info, told: false }), (fresh = true);
    if (fresh) {
      this.pn = 0;
      this.pr = seen.flatMap((q, i) => q.info.probes.map((x) => ({ ...x, seg: i, sund: q.info.sun, sunc: q.info.sunc })));
      this.life?.light(this.pr);
      if (this.life) seen.forEach((q, i) => !q.told && q.info.folk && ((q.told = true), this.life.settle(i, q.info.folk)));
    }
    return this.pr;
  }

  /* ---- going inside ---- */
  door(k, out, back = 0) {
    const [side, x, y] = DOOR[k];
    return at(PLACE[k] - side * x, side * (4.7 + y + back), 1.55, out);
  }
  want(k) {
    return (this.rooms[k] ??= loadRoom(k, this.r).then((r) => {
      const tm = this.r.toneMapping;
      this.r.toneMapping = THREE.NoToneMapping; // photographs are already developed
      this.r.compile(r.scene, this.cam);
      this.r.toneMapping = tm;
      this.rooms[k] = Object.assign(this.rooms[k], r);
      return r;
    }));
  }
  /* A phone has little memory: it keeps the street around you, and lets go of the rest */
  sweep(s) {
    if (!small) return;
    this.segs.forEach((q, i) => {
      if (!q?.ok || (SPAN[i][1] > s - 45 && SPAN[i][0] < s + 90)) return;
      delete this.segs[i];
      q.ok.free();
    });
  }
  /* pictures this large are thrown away once you are well past them */
  tidy() {
    const i = Math.round(this.u);
    this.sweep(this.s(this.u));
    for (const k in this.rooms) if (this.rooms[k].ready && k !== this.room && k !== this.trip?.k && Math.abs(DOOR[k][3] - i) > (small ? 0.6 : 1.6)) this.rooms[k].free(), delete this.rooms[k];
  }
  async enter(k, dark = false) {
    if (this.trip || this.room) return;
    this.trip = { k, wait: true };
    try { await this.want(k); } catch (e) { this.trip = null; throw e; }
    const r = this.rooms[k];
    r.dark = dark;
    r.dk = dark ? 1 : 0;
    this.trip = { k, t: 0, len: this.still ? 0.3 : 1.7, from: this.eye.p.clone(), look: this.look.p.clone(), a: this.door(k, new V3(), -2.4), b: this.door(k, new V3(), 1.4), into: true };
  }
  leave() {
    if (this.trip || !this.room) return;
    this.trip = { k: this.room, t: 0, len: this.still ? 0.3 : 0.75, into: false };
  }
  focus(k, quick) {
    const r = this.rooms[this.room];
    if (!r) return;
    this.view = r.info.views[k] ? k : "in";
    const [p] = r.info.views[this.view], d = this.q.fromArray(p).sub(r.eye), y = Math.atan2(d.x, -d.z);
    this.gyaw += Math.atan2(Math.sin(y - this.gyaw), Math.cos(y - this.gyaw)); // the short way round
    this.gpitch = Math.atan2(d.y, Math.hypot(d.x, d.z));
    this.home = [this.gyaw, this.gpitch];
    this.fling = [0, 0];
    if (quick) (this.yaw = this.gyaw), (this.pitch = this.gpitch);
  }
  travel(dt) {
    const T = this.trip;
    if (T.wait) return;
    if (T.cut != null) {
      const half = T.len / 2, i = T.cut;
      if (!T.done && T.t >= half) {
        if (!T.swept) (T.swept = true), this.sweep(this.s(i)); // make room first: nobody can see the street now
        if (!this.ready(i)) return;
        T.done = true;
        this.t = i;
        this.u = this.still || !i ? i : i - 0.3;
        this.v = this.still || !i ? 0 : 5;
        this.ps = this.s(this.u);
        this.pose(0, 0, true);
      }
      T.t += dt;
      this.cb.onFade(clamp(T.done ? (T.len - T.t) / half : T.t / half));
      if (T.t >= T.len) this.trip = null;
      return;
    }
    T.t += dt;
    const p = clamp(T.t / T.len);
    if (T.into) {
      this.cb.onFade(clamp((p - 0.74) / 0.24));
      if (p >= 1) {
        this.trip = null;
        this.room = T.k;
        this.view = "in";
        this.gyaw = 0;
        this.focus("in", true);
        if (!this.still) this.yaw -= 0.55; // you turn your head as you come in
        this.fov = this.wide() + (this.still ? 0 : 7);
        this.eye.set(this.rooms[T.k].eye);
        this.fling = [0, 0];
        this.lens();
        this.cb.onRoom(T.k);
        this.cb.onFade(0);
      }
    } else {
      this.cb.onFade(clamp(p / 0.6));
      if (p >= 1) {
        this.trip = null;
        this.room = null;
        this.aim(this.u, this.g1, this.g2);
        this.look.set(this.g2);
        this.eye.set(this.still ? this.g1 : this.g1.lerp(this.door(T.k, new V3(), -1.5), 0.45));
        this.lens();
        this.cb.onRoom(null);
        this.cb.onFade(0);
        if (this.next != null) this.go(this.next);
        this.next = null;
      }
    }
  }
  /* how much you see at once: a room needs more than the street, and a tall screen more still */
  wide(f = 62) {
    const a = (this.w - (this.w > 640 ? 440 : 0)) / this.h;
    return a > 1.15 ? f : Math.min(92, (Math.atan((Math.tan((f * Math.PI) / 360) * 1.15) / Math.max(0.45, a)) * 360) / Math.PI);
  }
  inside(r, dt, time) {
    let [p, zoom, step] = r.info.views[this.view] ?? r.info.views.in;
    const d = r.dark ? 1 : 0, k = this.still ? 1 : 1 - Math.exp(-dt * 3.4);
    // stepping forward too far would bend the photograph, so the rest of the way is done with the lens
    if (zoom && step > 0.12) { const far = r.eye.distanceTo(this.g2.fromArray(p)); zoom = (Math.atan((Math.tan((zoom * Math.PI) / 360) * (far - step)) / (far - 0.12)) * 360) / Math.PI; }
    // a push of the hand keeps you turning for a moment
    this.gyaw += this.fling[0] * dt;
    this.gpitch = clamp(this.gpitch + this.fling[1] * dt, -1.42, 1.42);
    this.fling = this.fling.map((x) => x * Math.exp(-dt * 3.6));
    const q = this.still ? 1 : 1 - Math.exp(-dt * (this.held ? 22 : 4.2));
    this.yaw += (this.gyaw - this.yaw) * q;
    this.pitch += (this.gpitch - this.pitch) * q;
    this.fov += (this.wide(zoom ?? 62) - this.fov) * k;
    const m = this.still ? 0 : 0.02, y = this.yaw, go = Math.min(0.12, step ?? 0);
    // a step towards what you look at, and a little room to move your head
    this.g1.set(Math.sin(this.home[0]) * go + Math.cos(y) * this.lx * m, -this.ly * m * 0.5 + (this.still ? 0 : Math.sin(time * 0.9) * 0.004), -Math.cos(this.home[0]) * go + Math.sin(y) * this.lx * m).add(r.eye);
    this.eye.p.lerp(this.g1, k);
    r.dk = this.still ? d : r.dk + (d - r.dk) * Math.min(1, dt * 2.6);
    r.step(time, dt, r.dk);
  }
  /* let go of the thing you were looking at once you have turned well away from it */
  loose() {
    if (this.view === "in" || Math.hypot(this.gyaw - this.home[0], this.gpitch - this.home[1]) < 0.42) return;
    this.view = "in";
  }

  /* ---- pointing ---- */
  drag(dx, dy, held = true) {
    if (!this.room) return;
    const k = ((this.fov ?? 60) * Math.PI) / 180 / this.h; // the room stays under your finger
    this.held = held;
    this.gyaw -= dx * k;
    this.gpitch = clamp(this.gpitch + dy * k, -1.42, 1.42);
    this.pull = [-dx * k, dy * k, performance.now()];
    this.loose();
  }
  release() {
    if (this.room && this.held && this.pull && performance.now() - this.pull[2] < 60 && !this.still) this.fling = [clamp(this.pull[0] * 40, -4, 4), clamp(this.pull[1] * 40, -2, 2)];
    this.held = false;
  }
  /* a 3D point -> place on the page, or null when it is behind you */
  screen(v) {
    const p = this.q.copy(v).project(this.cam);
    return p.z < 1 && p.z > -1 ? [((p.x + 1) / 2) * this.w, ((1 - p.y) / 2) * this.h] : null;
  }
  /* the lamps hang under things, so they never cover the words */
  lampAt(r, k, p) {
    return r.edge[k] ? this.g1.copy(r.edge[k]).setY(r.edge[k].y - 0.09) : this.g1.fromArray(p);
  }
  /* where a thing in the room's picture is on the page: x and y run from 0 to 1 across the picture */
  spot([x, y]) {
    const a = (x - 0.5) * Math.PI * 2, b = (0.5 - y) * Math.PI;
    return this.screen(this.g1.set(Math.sin(a) * Math.cos(b), Math.sin(b), -Math.cos(a) * Math.cos(b)).multiplyScalar(3).add(this.rooms[this.room].eye));
  }
  /* turn towards it */
  face([x, y]) {
    const a = (x - 0.5) * Math.PI * 2;
    this.view = "in";
    this.gyaw += Math.atan2(Math.sin(a - this.gyaw), Math.cos(a - this.gyaw));
    this.gpitch = (0.5 - y) * Math.PI;
    this.home = [this.gyaw, this.gpitch];
    this.fling = [0, 0];
  }
  marks() {
    const r = this.room && this.rooms[this.room];
    if (r) return Object.entries(r.info.views).filter(([k]) => k !== "in").map(([k, v]) => [k, this.view === k ? null : this.screen(this.lampAt(r, k, v[0]))]);
    const k = Object.keys(DOOR).find((d) => DOOR[d][3] === this.last && Math.abs(this.u - this.last) < 0.2);
    return k && !this.trip ? [["door", this.screen(this.door(k, this.g1, 0))]] : [];
  }
  bellAt(x, y) {
    if (this.room || this.trip) return false;
    const p = this.screen(this.g1.copy(this.body.position).add(this.g2.set(-frame(this.ps).tx * 0.35, 0.62, -frame(this.ps).tz * 0.35)));
    return p && Math.hypot(p[0] - x, p[1] - y) < Math.min(120, 380 / this.eye.p.distanceTo(this.g1));
  }
  point(x, y) {
    this.mx = (x / innerWidth) * 2 - 1;
    this.my = (y / innerHeight) * 2 - 1;
  }
  destroy() {
    this.dead = true;
    cancelAnimationFrame(this.raf);
    this.ro?.disconnect();
    this.r.dispose();
  }
}
