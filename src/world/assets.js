/* Reads the scenes made in Blender (tools/blender) and gives them materials.
   All the light on the street and in the rooms was calculated ahead of time and is stored
   with them: "a" is daylight or moonlight, "p" is everything that runs on electricity. */
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";

const ROOT = `${import.meta.env.BASE_URL}world/`;
export const small = Math.min(innerWidth, innerHeight) < 560;
/* the private preview has a limit on the number of files, so there the small pictures come in two packs */
const packs = {};
const packed = async (f) => {
  for (const n of small ? ["tex-sa.json", "tex-sb.json"] : ["tex-a.json", "tex-b.json"]) {
    const p = await (packs[n] ??= get(n).then((r) => r.json()).catch((e) => { delete packs[n]; throw e; }));
    if (p[f]) return new Response(Uint8Array.from(atob(p[f]), (c) => c.charCodeAt(0)), { headers: { "Content-Type": "image/webp" } });
  }
};
const get = async (f) => {
  if (import.meta.env.VITE_PREVIEW && f.startsWith("tex") && f.includes("/")) return packed(f);
  // mobile data drops out now and then, so ask again before giving up
  for (let n = 0; ; n++) {
    try {
      const r = await fetch(ROOT + f);
      if (!r.ok) throw Object.assign(new Error(`${f}: ${r.status}`), { gone: r.status === 404 });
      const body = await r.arrayBuffer(); // the whole of it, or it doesn't count
      return new Response(body, { headers: { "Content-Type": r.headers.get("Content-Type") ?? "" } });
    } catch (e) {
      if (e.gone || n > 2) throw e;
      await new Promise((ok) => setTimeout(ok, 700 * 2 ** n));
    }
  }
};
export const file = get;
let texList;
const lists = () => (texList ??= get("tex.json").then((r) => r.json()).catch((e) => { texList = null; throw e; }));

/* pictures are fetched, not linked, so they also work inside a sandboxed preview */
const cache = {}, users = {};
/* call this once for every picture() you no longer need: the last one out turns off the light */
export function drop(file) {
  if (!cache[file] || --users[file] > 0) return;
  cache[file].then((t) => (t.dispose(), t.image.close?.()), () => 0);
  delete cache[file];
}
export function picture(file, { srgb = false, max = 4096, repeat = false, mips = true } = {}) {
  users[file] = (cache[file] ? users[file] : 0) + 1;
  if (cache[file]) return cache[file];
  const p = (cache[file] = (async () => {
    const blob = await (await get(file)).blob();
    let bmp = await createImageBitmap(blob, { premultiplyAlpha: "none", colorSpaceConversion: "none" });
    if (Math.max(bmp.width, bmp.height) > max) {
      const s = max / Math.max(bmp.width, bmp.height);
      bmp = await createImageBitmap(bmp, { resizeWidth: Math.round(bmp.width * s), resizeHeight: Math.round(bmp.height * s), resizeQuality: "medium", premultiplyAlpha: "none", colorSpaceConversion: "none" });
    }
    const t = new THREE.Texture(bmp);
    t.flipY = false;
    if (srgb) t.colorSpace = THREE.SRGBColorSpace;
    if (repeat) t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.generateMipmaps = mips;
    if (!mips) t.minFilter = THREE.LinearFilter;
    t.anisotropy = repeat || srgb ? (small ? 4 : 16) : 1;
    t.needsUpdate = true;
    return t;
  })());
  p.catch(() => cache[file] === p && delete cache[file]); // a failed one can be asked for again
  return p;
}

/* Turns a squeezed file (tools/blender/squeeze.py) back into shapes. Runs in a worker so the ride never stutters. */
async function decode(j) {
  const bytes = Uint8Array.from(atob(j.bin), (c) => c.charCodeAt(0));
  const b = new Uint8Array(await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream("deflate"))).arrayBuffer());
  j.bin = null;
  const move = [];
  // n rows of c numbers, saved as differences with the bytes apart
  const read = (off, k, n, c, out, w, mul) => {
    const t = n * c;
    for (let q = 0; q < c; q++) {
      let v = 0;
      for (let i = 0, o = off + q * n; i < n; i++, o++) {
        let z = b[o];
        if (k > 1) z += b[o + t] * 256;
        if (k > 2) z += b[o + 2 * t] * 65536;
        v += z & 1 ? -((z + 1) / 2) : z / 2;
        out[i * w + q] = v * mul;
      }
    }
    move.push(out.buffer);
    return out;
  };
  for (const name in j.parts) {
    const p = j.parts[name];
    if (name === "env") {
      p.env = p.off.map((o) => b.slice(o, o + 131072));
      continue;
    }
    const F = { position: [Uint16Array, 4, 1, false], normal: [Int8Array, 4, 2, true], uv: [Float32Array, 2, p.us, false], uv1: [Uint16Array, 2, 1, true] };
    p.attrs = p.a.map(([an, ty, c], i) => {
      if (ty === "half") return [an, read(p.off[i], p.k[i], p.n, 3, new Uint16Array(p.n * 4), 4, 2), 4, false];
      if (ty === "tint") {
        const t = read(p.off[i], p.k[i], p.n, 3, new Int16Array(p.n * 3), 3, 1), o = new Uint8Array(p.n * 4), k = (x) => (x < 0 ? 0 : x > 127 ? 254 : x * 2);
        for (let v = 0; v < p.n; v++) { const g = t[v * 3] * 2; o[v * 4] = k(g + t[v * 3 + 1] * 4); o[v * 4 + 1] = k(g); o[v * 4 + 2] = k(g + t[v * 3 + 2] * 4); }
        move.push(o.buffer);
        return [an, o, 4, true];
      }
      if (ty === "oct") {
        const t = read(p.off[i], p.k[i], p.n, 2, new Int8Array(p.n * 2), 2, 1), o = new Int8Array(p.n * 4);
        for (let v = 0; v < p.n; v++) {
          let x = t[v * 2] / 63, y = t[v * 2 + 1] / 63; const z = 1 - Math.abs(x) - Math.abs(y);
          if (z < 0) { const q = x; x = (1 - Math.abs(y)) * (q >= 0 ? 1 : -1); y = (1 - Math.abs(q)) * (y >= 0 ? 1 : -1); }
          const l = 127 / Math.hypot(x, y, z);
          o[v * 4] = Math.round(x * l); o[v * 4 + 1] = Math.round(y * l); o[v * 4 + 2] = Math.round(z * l);
        }
        move.push(o.buffer);
        return [an, o, 4, true];
      }
      const [T, w, mul, norm] = F[an] ?? [Uint8Array, 4, 2, true];
      return [an, read(p.off[i], p.k[i], p.n, c, new T(p.n * w), w, mul), w, norm];
    });
    p.index = read(p.off[p.a.length], p.k[p.a.length], p.i, 1, new (p.n > 65535 ? Uint32Array : Uint16Array)(p.i), 1, 1);
  }
  return [j, move];
}
let worker, jobs = 0;
const waiting = {};
async function unpack(file) {
  const j = await (await get(file)).json();
  try {
    worker ??= Object.assign(new Worker(URL.createObjectURL(new Blob([`const decode=${decode.toString()};onmessage=async(e)=>{const [id,j]=e.data;try{const [r,m]=await decode(j);postMessage([id,r],m)}catch(x){postMessage([id,null,String(x)])}}`], { type: "text/javascript" }))), {
      onmessage: ({ data: [id, r, err] }) => (r ? waiting[id][0](r) : waiting[id][1](new Error(err)), delete waiting[id]),
      onerror: (e) => Object.values(waiting).forEach((w) => w[1](e)),
    });
    return await new Promise((ok, no) => ((waiting[++jobs] = [ok, no]), worker.postMessage([jobs, j])));
  } catch {
    return (await decode(j.bin ? j : await (await get(file)).json()))[0];
  }
}
function geometry(p) {
  const g = new THREE.BufferGeometry();
  for (const [name, arr, w, norm] of p.attrs) g.setAttribute(name, new THREE.BufferAttribute(arr, w, norm));
  g.setIndex(new THREE.BufferAttribute(p.index, 1));
  p.g.forEach(([, start, count], i) => g.addGroup(start, count, i));
  return g;
}

/* a 360 degree picture of the light at one spot, for reflections */
function envPicture(bytes, more) {
  const w = 256, h = 128, out = new Uint16Array(w * h * 4), half = THREE.DataUtils.toHalfFloat;
  for (let y = 0; y < h; y++)
    for (let x = 0; x < w; x++) {
      const s = (y * w + ((x + w / 4) % w)) * 4, d = ((h - 1 - y) * w + x) * 4, e = 2 ** (bytes[s + 3] - 128) / 255, f = more ? 2 ** (more[s + 3] - 128) / 255 : 0;
      for (let c = 0; c < 3; c++) out[d + c] = half(Math.min(400, bytes[s + c] * e + (more ? more[s + c] * f : 0)));
      out[d + 3] = 15360;
    }
  const t = new THREE.DataTexture(out, w, h, THREE.RGBAFormat, THREE.HalfFloatType);
  t.mapping = THREE.EquirectangularReflectionMapping;
  t.minFilter = t.magFilter = THREE.LinearFilter;
  t.needsUpdate = true;
  return t;
}

const HEAD = `vec3 geometryPosition=-vViewPosition;vec3 geometryNormal=normal;vec3 geometryViewDir=normalize(vViewPosition);vec3 geometryClearcoatNormal=vec3(0.);
#ifdef USE_CLEARCOAT
geometryClearcoatNormal=clearcoatNormal;
#endif
vec3 iblIrradiance=vec3(0.);vec3 irradiance=vec3(0.);vec3 radiance=vec3(0.);vec3 clearcoatRadiance=vec3(0.);`;

/* water on the road: where the puddles are, how hard it rains, and the street seen upside down in it */
export const wet = { mir: { value: null }, mat: { value: new THREE.Matrix4() }, on: { value: 0 }, rain: { value: 0 }, time: { value: 0 }, pud: { value: Array.from({ length: 10 }, () => new THREE.Vector3(0, 1e4, 1)) } };
const WET = [
  `varying vec3 vW;uniform sampler2D mir;uniform mat4 mat;uniform float on,rain,time;uniform vec3 pud[10];
float h1(vec2 p){vec3 a=fract(vec3(p.xyx)*.1031);a+=dot(a,a.yzx+33.33);return fract((a.x+a.y)*a.z);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h1(i),h1(i+vec2(1.,0.)),f.x),mix(h1(i+vec2(0.,1.)),h1(i+vec2(1.,1.)),f.x),f.y);}
// rings where drops land
vec2 ring(vec2 p){vec2 o=vec2(0.);for(int k=0;k<2;k++){vec2 q=p*(3.+float(k)*1.7)+float(k)*7.3,c=floor(q);float b=h1(c+float(k)*19.),a=fract(time*1.3+b);vec2 d=fract(q)-.5-(vec2(h1(c+3.),h1(c+9.))-.5)*.4;float l=length(d);o+=d/(l+.01)*sin(clamp((l-a*.45)*40.,-3.14,3.14))*(1.-a)*step(l,.5);}return o;}`,
  `{float s=-vW.z,w0=smoothstep(68.,88.,s)*(1.-.75*smoothstep(250.,285.,s)),n=vn(vW.xz*.5)*.55+vn(vW.xz*1.6+4.)*.3+vn(vW.xz*7.)*.15,pu=0.;
for(int i=0;i<10;i++){vec2 d=(vW.xz-pud[i].xy)/pud[i].z;pu=max(pu,1.-smoothstep(.86,1.04,length(d)+(n-.5)*.9));}
pu=max(pu,w0*smoothstep(.56,.64,n));
float film=w0*(.45+.4*smoothstep(.3,.6,n)),w=max(film,pu);
if(w>.01){vec3 V=normalize(cameraPosition-vW);vec2 b=(normal.xy-nonPerturbedNormal.xy)*mix(.11,0.,pu)+ring(vW.xz)*rain*pu*.006+(vec2(vn(vW.xz*3.+time*.5),vn(vW.xz*3.-time*.4))-.5)*.006*pu;
 float F=clamp((.03+.97*pow(1.-clamp(V.y,0.,1.),4.))*mix(.8,1.1,pu),0.,.9);vec3 R;
 if(on>.5){vec4 q=mat*vec4(vW,1.);vec2 u=q.xy/q.w;u.x+=b.x;u.y+=b.y;float L=mix(2.6,.2,pu);
  // wet stone smears a light downwards
  R=vec3(0.);for(int k=0;k<5;k++)R+=min(textureLod(mir,u+vec2(0.,(float(k)-2.)*mix(.03,.0012,pu)),L).rgb,vec3(7.));R*=.2;}
 else R=getIBLRadiance(normalize(vViewPosition),normalize(nonPerturbedNormal+vec3(b*3.,0.)),mix(.3,.06,pu))*mix(.5,.45,pu);
 outgoingLight=outgoingLight*mix(1.,.42,w)*(1.-F*w)+R*F*w;}}`,
];

/* ordinary three.js material, lit only by the stored light */
function bakedPatch(m, { lm, k, u, n }) {
  const road = m.name === "road";
  m.onBeforeCompile = (s) => {
    if (road) Object.assign(s.uniforms, wet);
    Object.assign(s.uniforms, u, { kk: { value: new THREE.Vector2(k[0], k[1] ?? 0) } });
    if (lm) (s.uniforms.lmA = { value: lm[0] }), (s.uniforms.lmB = { value: lm[1] ?? lm[0] });
    const two = n > 1;
    s.vertexShader = s.vertexShader
      .replace("#include <common>", `#include <common>\n${lm ? "attribute vec2 uv1;varying vec2 vL;" : `attribute vec3 lt0;varying vec3 vA;${two ? "attribute vec3 lt1;varying vec3 vB;" : ""}`}`)
      .replace("#include <begin_vertex>", `#include <begin_vertex>\n${lm ? "vL=uv1;" : `vA=lt0*lt0;${two ? "vB=lt1*lt1;" : ""}`}`);
    s.fragmentShader = s.fragmentShader
      .replace("#include <common>", `#include <common>\nuniform vec3 tint,amb;uniform vec2 kk,mixAB;uniform float glow;${lm ? "uniform sampler2D lmA,lmB;varying vec2 vL;" : `varying vec3 vA;${two ? "varying vec3 vB;" : ""}`}`)
      .replace("#include <emissivemap_fragment>", "#include <emissivemap_fragment>\ntotalEmissiveRadiance*=glow;")
      .replace("#include <lights_fragment_begin>", HEAD)
      .replace(
        "#include <lights_fragment_maps>",
        `${lm ? `vec3 A=texture2D(lmA,vL).rgb;A*=A;${two ? "vec3 B=texture2D(lmB,vL).rgb;B*=B;" : ""}` : `vec3 A=vA;${two ? "vec3 B=vB;" : ""}`}
vec3 lit=A*kk.x*mixAB.x*tint${two ? "+B*kk.y*mixAB.y" : ""}+amb;
vec3 toL=normalize((viewMatrix*vec4(.35,1.,.45,0.)).xyz);
float bump=clamp((dot(normal,toL)+.75)/(dot(nonPerturbedNormal,toL)+.75),.45,1.7);
irradiance+=lit*PI*bump;
#if defined( USE_ENVMAP )
float lum=dot(lit,vec3(.3,.6,.1));
radiance+=getIBLRadiance(geometryViewDir,geometryNormal,material.roughness)*clamp(lum*3.,.06,1.);
#endif`
      );
    if (road) {
      s.vertexShader = s.vertexShader.replace("#include <common>", "#include <common>\nvarying vec3 vW;").replace("#include <project_vertex>", "#include <project_vertex>\nvW=(modelMatrix*vec4(transformed,1.)).xyz;");
      s.fragmentShader = s.fragmentShader.replace("#include <lights_physical_pars_fragment>", `#include <lights_physical_pars_fragment>\n${WET[0]}`).replace("#include <opaque_fragment>", `${WET[1]}\n#include <opaque_fragment>`);
    }
  };
  m.customProgramCacheKey = () => `baked${lm ? 1 : 0}${n}${road ? "r" : ""}`;
  return m;
}

const take = picture;
function material(name, d, tl, opt) {
  const rough = tl.rough[d.rough] ?? d.r;
  const m = new THREE[opt.coat && d.coat ? "MeshPhysicalMaterial" : "MeshStandardMaterial"]({ color: new THREE.Color(...d.c), roughness: Math.max(0.05, rough), metalness: opt.coat ? d.m : Math.min(0.72, d.m) });
  m.name = name;
  if (opt.coat && d.coat) (m.clearcoat = d.coat), (m.clearcoatRoughness = 0.12);
  if (d.e && !name.startsWith("folk")) m.emissive.setRGB(...d.e);
  if (name === "field") m.color.multiplyScalar(3.5);
  if (name === "art_chalk_tri") m.emissive.setScalar(0.7);
  if (d.a) (m.transparent = true), (m.opacity = d.a), (m.depthWrite = false);
  const wait = [];
  const cap = small ? 512 : 1024, at = (f) => `${small && !name.startsWith("art_") && tl.small.includes(f) ? "tex_s" : "tex"}/${f}`;
  const picture = (f, o) => (opt.used?.push(f), take(f, o));
  if (d.map && tl.tex[d.map])
    wait.push(picture(at(tl.tex[d.map]), { srgb: true, repeat: true, max: name.startsWith("art_") ? 1024 : cap }).then((t) => {
      m.map = t;
      if (d.e) m.emissiveMap = t;
      if (d.cut || name.startsWith("folk") || name.startsWith("puller")) m.alphaTest = 0.4;
    }));
  if (d.nor && tl.tex[d.nor]) wait.push(picture(at(tl.tex[d.nor]), { repeat: true, max: small ? 512 : 1024 }).then((t) => ((m.normalMap = t), m.normalScale.set(1, -1))));
  if (tl.rm?.[d.rough]) wait.push(picture(at(tl.rm[d.rough]), { repeat: true }).then((t) => ((m.roughnessMap = m.metalnessMap = t), (m.roughness = m.metalness = 1))));
  if (/^(field|cloth|art_cloth|velvet|leaf|awn)|gamcha|ribbon/.test(name)) m.side = THREE.DoubleSide;
  return Promise.all(wait).then(() => m);
}

/* one piece of street, or one room */
export async function loadScene(name, opt) {
  const used = [];
  try {
    return await build(name, opt, used);
  } catch (e) {
    used.forEach(drop);
    throw e;
  }
}
async function build(name, { pmrem, lights }, used) {
  const maps = lights.map((l) => `${name}_${l}${small ? "_s" : ""}.webp`);
  used.push(...maps);
  const [j, tl, ...lm] = await Promise.all([unpack(`${name}.json`), lists(), ...maps.map((f) => picture(f, { max: 2048 }))]);
  const u = { mixAB: { value: new THREE.Vector2(1, 1) }, glow: { value: 1 }, tint: { value: new THREE.Vector3(1, 1, 1) }, amb: { value: new THREE.Vector3() } };
  const pics = j.parts.env.env, sets = lights[1] === "p" ? [[0], [1], [0, 1]] : lights.map((_, i) => [i]); // day, power, both
  const env = sets.map(([a, b]) => {
    const eq = envPicture(pics[a], b && pics[b]), rt = pmrem.fromEquirectangular(eq);
    eq.dispose();
    return rt;
  });
  const group = new THREE.Group(), mats = [];
  for (const part of ["big", "small"]) {
    const p = j.parts[part], big = part === "big";
    const ms = await Promise.all(p.g.map(([m]) => material(m, j.mats[m], tl, { used }).then((x) => ((x.envMap = env[0].texture), bakedPatch(x, { lm: big && lm, k: j.k, u, n: lights.length })))));
    const mesh = new THREE.Mesh(geometry(p), ms);
    mesh.position.set(...p.o);
    mesh.scale.setScalar(p.q / 65535);
    group.add(mesh);
    mats.push(...ms);
  }
  for (const p of Object.values(j.parts)) p.attrs = p.index = p.env = null;
  const free = () => {
    group.removeFromParent();
    group.children.forEach((m) => m.geometry.dispose());
    mats.forEach((m) => m.dispose());
    env.forEach((e) => e.dispose());
    used.splice(0).forEach(drop);
  };
  return { group, u, env, mats, info: j, free };
}

/* lit live: the light comes from the spot of road the rickshaw is on */
let lit;
export function live(m) {
  m.onBeforeCompile = (s) => {
    s.uniforms.shc = { value: lit.sh };
    s.uniforms.glow = lit.glow;
    s.fragmentShader = s.fragmentShader
      .replace("#include <common>", "#include <common>\nuniform vec3 shc[9];uniform float glow;")
      .replace("#include <emissivemap_fragment>", "#include <emissivemap_fragment>\ntotalEmissiveRadiance*=glow;")
      .replace("#include <lights_fragment_maps>", THREE.ShaderChunk.lights_fragment_maps.replace("iblIrradiance += getIBLIrradiance( geometryNormal );", "iblIrradiance += max(vec3(0.),shGetIrradianceAt(inverseTransformDirection(geometryNormal,viewMatrix),shc));"));
  };
  m.customProgramCacheKey = () => "live";
  return m;
}
/* the rickshaw */
export async function loadRickshaw(sh, env, glow) {
  const [j, tl, pj, ao] = await Promise.all([unpack("rickshaw.json"), lists(), get("puller.json").then((r) => r.json()), picture("rick_ao.webp")]);
  ao.channel = 1;
  lit = { sh, glow };
  const root = new THREE.Group(), n = {};
  for (const d of j.nodes) {
    const g = (n[d.n] = new THREE.Group()), p = j.parts[d.n];
    g.position.set(...d.at);
    (d.p ? n[d.p] : root).add(g);
    const ms = await Promise.all(p.g.map(([m]) => material(m, j.mats[m], tl, { coat: true }).then((x) => ((x.aoMap = ao), (x.aoMapIntensity = 0.9), live(x)))));
    const mesh = new THREE.Mesh(geometry(p), ms);
    mesh.position.set(...p.o);
    mesh.scale.setScalar(p.q / 65535);
    mesh.castShadow = mesh.receiveShadow = true;
    g.add(mesh);
  }
  const bytes = Uint8Array.from(atob(pj.glb), (c) => c.charCodeAt(0)).buffer;
  const glb = await new GLTFLoader().parseAsync(bytes, "");
  glb.scene.traverse((o) => {
    if (!o.isMesh) return;
    o.castShadow = o.receiveShadow = true;
    o.frustumCulled = false;
    const m = o.material;
    m.metalness = 0;
    m.emissive.setScalar(0);
    m.emissiveMap = null;
    m.roughness = Math.max(0.55, m.roughness);
    if (m.transparent) (m.transparent = false), (m.depthWrite = true), (m.alphaTest = 0.35);
    live(m);
  });
  root.add(glb.scene);
  const mix = new THREE.AnimationMixer(glb.scene), act = mix.clipAction(glb.animations[0]);
  act.play();
  return { root, n, mix, turn: glb.animations[0].duration };
}
export const lights = lists;
