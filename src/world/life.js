/* Everyone else on the street: people, animals and traffic.
   Shapes and movements come from tools/blender (crowd.py, moves.py, animals.py, traffic.py).
   Each kind is drawn in one go, however many of them there are, and is lit by the light measured along the road. */
import * as THREE from "three";
import { file, picture, small } from "./assets.js";

/* ---- unpacking, in a worker ---- */
async function open(j) {
  const bytes = Uint8Array.from(atob(j.bin), (c) => c.charCodeAt(0));
  const b = new Uint8Array(await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream("deflate"))).arrayBuffer());
  j.bin = null;
  const T = { i16: Int16Array, u16: Uint16Array, u8: Uint8Array, i8: Int8Array }, move = [];
  const arr = ([t, c, n, off, k]) => {
    const out = new T[t](n * c);
    for (let q = 0; q < c; q++) {
      let v = 0;
      for (let i = 0, o = off + q * n; i < n; i++, o++) {
        let z = b[o];
        if (k > 1) z += b[o + n * c] * 256;
        if (k > 2) z += b[o + 2 * n * c] * 65536;
        v += z & 1 ? -((z + 1) / 2) : z / 2;
        out[i * c + q] = v;
      }
    }
    move.push(out.buffer);
    return out;
  };
  const walk = (o) => { for (const k in o) if (Array.isArray(o[k]) && typeof o[k][0] === "string") o[k] = arr(o[k]); else if (o[k] && typeof o[k] === "object") walk(o[k]); };
  walk(j);
  // every bone of everyone, in every frame, ready for the graphics card
  const nb = 22, par = [-1, 0, 1, 2, 3, 4, 3, 6, 7, 8, 0, 10, 11, 12, 3, 14, 15, 16, 0, 18, 19, 20], f32 = new Float32Array(1), u32 = new Uint32Array(f32.buffer);
  const half = (x) => { f32[0] = x; const u = u32[0], s = (u >>> 16) & 0x8000, e = ((u >>> 23) & 255) - 112, m = (u >>> 13) & 0x3ff; return e <= 0 ? s : e > 30 ? s | 0x7bff : s | (e << 10) | m; };
  for (const n in j.people) {
    const { H } = j.people[n], sc = H[0][1] / j.ref, tex = new Uint16Array(j.rows * nb * 3 * 4), P = new Float32Array(nb * 3), R = new Float32Array(nb * 9), hands = new Float32Array(j.rows * 9), feet = new Float32Array(j.rows * 8);
    for (let r = 0; r < j.rows; r++) {
      for (let i = 0; i < nb; i++) {
        const q = (r * nb + i) * 4;
        let x = j.q[q], y = j.q[q + 1], z = j.q[q + 2], w = j.q[q + 3];
        const l = 1 / Math.hypot(x, y, z, w);
        x *= l; y *= l; z *= l; w *= l;
        const m = [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w), 2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], p = par[i];
        R.set(m, i * 9);
        for (let a = 0; a < 3; a++) {
          if (p < 0) P[a] = H[0][a] + (j.p[r * 3 + a] / 10000) * sc;
          else P[i * 3 + a] = P[p * 3 + a] + R[p * 9 + a * 3] * (H[i][0] - H[p][0]) + R[p * 9 + a * 3 + 1] * (H[i][1] - H[p][1]) + R[p * 9 + a * 3 + 2] * (H[i][2] - H[p][2]);
          const t = P[i * 3 + a] - m[a * 3] * H[i][0] - m[a * 3 + 1] * H[i][1] - m[a * 3 + 2] * H[i][2], o = ((r * nb + i) * 3 + a) * 4;
          tex[o] = half(m[a * 3]); tex[o + 1] = half(m[a * 3 + 1]); tex[o + 2] = half(m[a * 3 + 2]); tex[o + 3] = half(t);
        }
      }
      for (let a = 0; a < 3; a++) (hands[r * 9 + a] = P[9 * 3 + a]), (hands[r * 9 + 3 + a] = P[17 * 3 + a]), (hands[r * 9 + 6 + a] = P[5 * 3 + a]);
      // where each foot is, how far it is off the ground and which way it points
      [12, 20].forEach((f, k) => { const b = f + 1, o = r * 8 + k * 4; feet[o] = (P[f * 3] + P[b * 3]) / 2; feet[o + 1] = (P[f * 3 + 1] + P[b * 3 + 1] - H[f][1] - H[b][1]) / 2; feet[o + 2] = (P[f * 3 + 2] + P[b * 3 + 2]) / 2; feet[o + 3] = Math.atan2(P[b * 3] - P[f * 3], P[b * 3 + 2] - P[f * 3 + 2]); });
    }
    j.people[n].bones = tex;
    j.people[n].hands = hands;
    j.people[n].feet = feet;
    move.push(tex.buffer, hands.buffer, feet.buffer);
  }
  for (const n in j.animals) {
    const a = j.animals[n], w = a.n, h = a.f + 1, P = new Uint16Array(w * h * 4), N = new Uint8Array(w * h * 4);
    for (let v = 0; v < w; v++) for (let f = 0; f < h; f++) {
      const s = (v * h + f) * 3, d = (f * w + v) * 4;
      for (let c = 0; c < 3; c++) (P[d + c] = half((a.pos[s + c] / 4095) * a.m)), (N[d + c] = Math.round((a.nor[s + c] / 31) * 127 + 128));
      P[d + 3] = 15360;
    }
    a.P = P; a.N = N; a.pos = a.nor = null;
    move.push(P.buffer, N.buffer);
  }
  j.q = j.p = null;
  return [j, move.filter((x) => x.byteLength)];
}
function unpack(j) {
  try {
    const w = new Worker(URL.createObjectURL(new Blob([`const open=${open.toString()};onmessage=async(e)=>{try{const [r,m]=await open(e.data);const live=new Set();(function f(o){for(const k in o)if(ArrayBuffer.isView(o[k]))live.add(o[k].buffer);else if(o[k]&&typeof o[k]==="object")f(o[k])})(r);postMessage(r,[...live])}catch(x){postMessage({err:String(x)})}}`], { type: "text/javascript" })));
    return new Promise((ok, no) => {
      w.onmessage = ({ data }) => (w.terminate(), data.err ? no(new Error(data.err)) : ok(data));
      w.onerror = (e) => (w.terminate(), no(e));
      w.postMessage(j);
    });
  } catch {
    return open(j).then((r) => r[0]);
  }
}

/* ---- how they are drawn ---- */
const LIGHT = `
uniform sampler2D probes;uniform float power,pn;uniform vec3 sunc,sund;uniform vec3 segT[10];uniform float segE[10];
varying vec3 vE,vS,vR;varying float vFade;
#ifdef SKIN
varying vec3 vC1,vC2,vC3;
#endif
void lightAt(float s,vec3 n,vec3 r){
 float u=(clamp((s+16.)/4.,0.,pn-1.)+.5)/pn;
 vec3 T=segT[9];for(int i=9;i>=0;i--)if(s<segE[i])T=segT[i];
 #define PR(k) (texture2D(probes,vec2(u,(k+.5)/20.)).rgb*T+texture2D(probes,vec2(u,(k+9.5)/20.)).rgb*power)
 vec3 c0=PR(0.),c1=PR(1.),c2=PR(2.),c3=PR(3.),c6=PR(6.);
 vE=max(vec3(.0),c0*.886227+2.*.511664*(c1*n.y+c2*n.z+c3*n.x)+c6*(.743125*n.z*n.z-.247708));
 vR=max(vec3(.0),c0*.282095+.488603*(c1*r.y+c2*r.z+c3*r.x));
 vS=sunc*texture2D(probes,vec2(u,18.5/20.)).r;
 #ifdef SKIN
 vC1=c1;vC2=c2;vC3=c3;
 #endif
}`;
const NOISE = "float dith(vec2 p){return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715))));}";
const FRAG = `
uniform sampler2D map;uniform vec3 sund;uniform float shine;
varying vec2 vUv;varying vec3 vN,vV,vE,vS,vR,vTint;varying float vFade,vAo,vM;
#ifdef SKIN
uniform sampler2D nmap;varying vec3 vC1,vC2,vC3;varying mat3 vT;varying float vK;
#endif
#include <common>
#include <fog_pars_fragment>
${NOISE}
void main(){
 if(vFade<.99&&dith(gl_FragCoord.xy)>vFade)discard;
 vec3 n=normalize(vN);vec3 v=normalize(vV);vec4 px=texture2D(map,vUv);vec3 E=vE;
 #ifdef SKIN
 bool hair=vK>3.5&&vK<4.5,eye=vK>4.5,skin=vK<.5;
 if(hair&&px.a<.36)discard;
 vec3 t=texture2D(nmap,vUv).rgb;
 // folds, creases and the shape of the face, kept in a picture
 if(dot(t,t)>.06)n=normalize(vT*(t*2.-1.));
 vec3 dn=n-normalize(vN);E=max(E*.45,E+1.023*1.5*(vC1*dn.y+vC2*dn.z+vC3*dn.x));
 #endif
 #ifdef TWO
 if(!gl_FrontFacing)n=-n;
 #endif
 vec3 a=px.rgb*vTint;float nl=dot(n,sund),nv=max(dot(n,v),0.);
 float ao=vAo*vAo*.75+vAo*.25;
 #ifdef CLOTH
 float d=max(0.,(nl+.12)/1.12);
 #else
 float d=max(0.,nl);
 #endif
 vec3 dd=vec3(d);
 #ifdef SKIN
 if(hair)a*=.42;
 // light goes a little way round a cheek, and comes out redder
 if(skin)dd=mix(dd,clamp((nl+vec3(.42,.2,.13))/vec3(1.42,1.2,1.13),0.,1.),.8);
 #endif
 vec3 c=a*.3183*(E*ao+vS*dd*mix(1.,ao,.5));
 vec3 h=normalize(sund+v);float sp=pow(max(dot(n,h),0.),mix(18.,90.,vM));
 float fr=pow(1.-nv,5.);
 c+=(vR*ao*mix(.02+.10*fr,.05+.55*fr,vM)*mix(1.,1.6,vM)+vS*sp*max(nl,0.)*mix(.016,.35,vM))*shine;
 #ifdef SKIN
 float s0=max(nl,0.);
 if(skin)c+=(vS*s0*pow(max(dot(n,h),0.),26.)*.05+vR*ao*(.012+.05*fr))*shine;
 else if(eye)c+=(vS*s0*pow(max(dot(n,h),0.),220.)*1.6+vR*.05)*shine;
 else if(hair)c+=(vS*pow(max(0.,1.-abs(dot(n,h)-.86)*5.),2.)*s0*.02+vR*ao*.009)*vec3(1.,.93,.86)*shine;
 else c+=a*E*ao*fr*.16;
 #endif
 gl_FragColor=vec4(c,1.);
 #include <tonemapping_fragment>
 #include <colorspace_fragment>
 #include <fog_fragment>
}`;
/* what each kind does to its points. Leaves p and n in its own space */
const KIND = {
  person: {
    head: `uniform sampler2D bones;uniform vec2 bs;attribute vec4 bi,bw;attribute vec2 ex;
mat4 bone(float i,float v){float x=i*3.;vec4 a=texture2D(bones,vec2((x+.5)/bs.x,v)),b=texture2D(bones,vec2((x+1.5)/bs.x,v)),c=texture2D(bones,vec2((x+2.5)/bs.x,v));return mat4(a.x,b.x,c.x,0.,a.y,b.y,c.y,0.,a.z,b.z,c.z,0.,a.w,b.w,c.w,1.);}`,
    body: `float fv=(iB.x+iB.y+.5)/bs.y;mat4 k=bone(bi.x,fv)*bw.x+bone(bi.y,fv)*bw.y+bone(bi.z,fv)*bw.z+bone(bi.w,fv)*bw.w;p=(k*vec4(p,1.)).xyz;n=mat3(k)*n;`,
    tint: "vTint=ex.x<.5?mix(vec3(1.),vec3(iD.w),.8)*1.28:ex.x<1.5?iC.rgb:ex.x<2.5?iD.rgb:ex.x<3.5?vec3(1.1,.34,.3):ex.x>5.5?iC.rgb:vec3(1.);vAo=max(ex.y/255.,.34);vM=0.;\n#ifdef SKIN\nvK=ex.x>5.5?1.:ex.x;float yc=cos(iA.w),ys=sin(iA.w);vT=mat3(yc,0.,-ys,0.,1.,0.,ys,0.,yc)*mat3(k);\n#endif\n",
  },
  animal: {
    head: "uniform sampler2D vp,vn;uniform vec2 bs;",
    body: "vec2 t=vec2((float(gl_VertexID)+.5)/bs.x,(iB.y+.5)/bs.y);p=texture2D(vp,t).xyz;n=texture2D(vn,t).xyz*2.-1.0039;",
    tint: "vTint=iC.rgb;vAo=.55+.45*clamp(n.y*.5+.5+p.y,0.,1.);vM=0.;",
  },
  car: {
    head: "attribute vec3 ex;uniform vec2 piv[3];",
    body: "if(ex.x>.5){vec2 c=ex.x<1.5?piv[0]:ex.x<2.5?piv[1]:piv[2];float a=iB.x*(ex.x>2.5?.42:.355/c.y);vec2 q=vec2(p.y-c.y,p.z+c.x);float s=sin(a),o=cos(a);q=mat2(o,-s,s,o)*q;p.y=q.x+c.y;p.z=q.y-c.x;vec2 m=mat2(o,-s,s,o)*n.yz;n.yz=m;}",
    tint: "vTint=iC.rgb;vAo=ex.y/255.;vM=ex.z;",
  },
};
const PLACE = `attribute vec4 iA,iB,iC,iD;
vec3 put(vec3 p,float s){float c=cos(iA.w),q=sin(iA.w);p*=s;return vec3(p.x*c+p.z*q,p.y,-p.x*q+p.z*c);}`;
function materials(kind, u, shared, opt = {}) {
  const K = KIND[kind];
  const uniforms = { ...THREE.UniformsUtils.clone(THREE.UniformsLib.fog), ...shared, ...u, shine: { value: 1 } };
  const m = new THREE.ShaderMaterial({
    fog: true, uniforms, side: opt.two ? THREE.DoubleSide : THREE.FrontSide, defines: { ...(opt.two && { TWO: 1 }), ...(kind !== "car" && { CLOTH: 1 }), ...(kind === "person" && { SKIN: 1 }) },
    vertexShader: `${K.head}\n${PLACE}\nvarying vec2 vUv;varying vec3 vN,vV,vTint;varying float vAo,vM;\n#ifdef SKIN\nvarying mat3 vT;varying float vK;\n#endif\n#include <common>\n#include <fog_pars_vertex>\n${LIGHT}
void main(){vec3 p=position,n=normal;vUv=uv;${K.body}${K.tint}vFade=iC.w;
p=put(p,iB.w);n=normalize(put(n,1.));vec3 w=p+iA.xyz;vN=n;vV=cameraPosition-w;lightAt(iB.z,n,reflect(-normalize(vV),n));
vec4 mvPosition=viewMatrix*vec4(w,1.);gl_Position=projectionMatrix*mvPosition;
#ifdef SKIN
if(ex.x>5.5){ // trousers stay behind the kurta worn over them
  vec4 b=projectionMatrix*(mvPosition-vec4(0.,0.,.16*(1.-smoothstep(.45,.75,ex.y/255.)),0.));gl_Position.z=b.z/b.w*gl_Position.w;
}
#endif
#include <fog_vertex>
}`,
    fragmentShader: FRAG,
  });
  // where the sun reaches the road, a second flat copy lies on the ground as the shadow
  const sh = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, uniforms: { ...shared, ...u }, side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2,
    stencilWrite: true, stencilFunc: THREE.NotEqualStencilFunc, stencilRef: 1, stencilZPass: THREE.ReplaceStencilOp,
    vertexShader: `${K.head}\n${PLACE}\nuniform sampler2D probes;uniform float pn;uniform vec3 sund,sunc;varying float vK,vH;
void main(){vec3 p=position,n=normal;${K.body}p=put(p,iB.w);vec3 w=p+iA.xyz;float g=iD.x<-1.?-iD.x-2.:iA.y;float h=max(0.,w.y-g);w.xz-=sund.xz/max(sund.y,.25)*h;w.y=g+.012;vH=h;
vK=texture2D(probes,vec2((clamp((iB.z+16.)/4.,0.,pn-1.)+.5)/pn,18.5/20.)).r*iC.w*smoothstep(.2,1.,max(sunc.r,sunc.g))*(1.-smoothstep(30.,60.,distance(w,cameraPosition)));gl_Position=vK<.02?vec4(2.,2.,2.,1.):projectionMatrix*viewMatrix*vec4(w,1.);}`,
    fragmentShader: "varying float vK,vH;void main(){gl_FragColor=vec4(.02,.022,.045,.62*vK*mix(1.,.6,smoothstep(.1,1.8,vH)));}",
  });
  return [m, sh];
}
const tex = (d, w, h, type, f = THREE.LinearFilter) => {
  const t = new THREE.DataTexture(d, w, h, THREE.RGBAFormat, type);
  t.minFilter = t.magFilter = f;
  t.needsUpdate = true;
  return t;
};
/* many of one thing */
class Many {
  constructor(geo, mats, max, scene) {
    this.max = max;
    this.n = 0;
    this.a = ["iA", "iB", "iC", "iD"].map((k) => {
      const b = new THREE.InstancedBufferAttribute(new Float32Array(max * 4), 4);
      b.setUsage(THREE.DynamicDrawUsage);
      geo.setAttribute(k, b);
      return b;
    });
    this.geo = geo;
    this.mesh = mats.map((m, i) => {
      const o = new THREE.Mesh(geo, m);
      o.frustumCulled = false;
      if (i) o.renderOrder = 2;
      scene.add(o);
      return o;
    });
  }
  begin() { this.n = 0; }
  add(A, B, C, D) {
    if (this.n >= this.max) return;
    const o = this.n++ * 4;
    [A, B, C, D].forEach((v, i) => this.a[i].array.set(v, o));
  }
  end() {
    this.geo.instanceCount = this.n;
    this.mesh.forEach((m) => (m.visible = this.n > 0));
    if (this.n) this.a.forEach((b) => (b.clearUpdateRanges(), b.addUpdateRange(0, this.n * 4), (b.needsUpdate = true)));
  }
}
function geo(d, extra) {
  const g = new THREE.InstancedBufferGeometry();
  const at = (k, a, c, norm) => g.setAttribute(k, new THREE.BufferAttribute(a, c, norm));
  const P = new Float32Array(d.pos.length);
  for (let i = 0; i < P.length; i++) P[i] = (d.pos[i] / 32767) * d.m;
  const N = new Int8Array((d.nor.length / 3) * 4);
  for (let i = 0; i < d.nor.length / 3; i++) for (let c = 0; c < 3; c++) N[i * 4 + c] = d.nor[i * 3 + c] * 2;
  at("position", P, 3); at("normal", N, 4, true);
  extra(at);
  g.setIndex(new THREE.BufferAttribute(d.ix, 1));
  return g;
}
const uvs = (a, k) => Float32Array.from(a, (x) => x / k);

export const lib = () => (lib.p ??= file(small ? "life_s.json" : "life.json").then((r) => r.json()).then(unpack));
export function shared() {
  const probes = tex(new Uint16Array(83 * 20 * 4), 83, 20, THREE.HalfFloatType);
  return { probes: { value: probes }, pn: { value: 83 }, power: { value: 1 }, sunc: { value: new THREE.Color(1, 1, 1) }, sund: { value: new THREE.Vector3(0.3, 1, 0.3) },
    segT: { value: Array.from({ length: 10 }, () => new THREE.Vector3(1, 1, 1)) }, segE: { value: [19, 49, 80, 120, 151, 181, 215, 245, 282, 999] } };
}
export async function person(L, name, S, scene, max, lods = [0, 1], shadow = true) {
  const p = L.people[name], max_ = small ? 512 : 1024, [map, nmap] = await Promise.all([picture(`life_${name}.webp`, { srgb: true, max: max_ }), picture(`life_${name}_n.webp`, { max: max_ })]);
  p.tex ??= tex(p.bones, 66, L.rows, THREE.HalfFloatType);
  p.bones = null;
  const mats = materials("person", { map: { value: map }, nmap: { value: nmap }, bones: { value: p.tex }, bs: { value: new THREE.Vector2(66, L.rows) } }, S, { two: true });
  return lods.map((l) => {
    const d = p.lod[l];
    return new Many(geo(d, (at) => { at("uv", uvs(d.uv, 2047), 2); at("bi", d.bi, 4); at("bw", d.bw, 4, true); at("ex", d.ex, 2); }), shadow ? mats : mats.slice(0, 1), max, scene);
  });
}
async function animal(L, name, S, scene, max) {
  const a = L.animals[name], map = await picture(`life_${name}.webp`, { srgb: true, max: 512 }), w = a.n, h = a.f + 1;
  const g = new THREE.InstancedBufferGeometry();
  g.setAttribute("position", new THREE.BufferAttribute(new Float32Array(w * 3), 3));
  g.setAttribute("normal", new THREE.BufferAttribute(new Int8Array(w * 4), 4, true));
  g.setAttribute("uv", new THREE.BufferAttribute(uvs(a.uv, 2047), 2));
  g.setIndex(new THREE.BufferAttribute(a.ix, 1));
  return new Many(g, materials("animal", { map: { value: map }, vp: { value: tex(a.P, w, h, THREE.HalfFloatType) }, vn: { value: tex(a.N, w, h, THREE.UnsignedByteType) }, bs: { value: new THREE.Vector2(w, h) } }, S, { two: true }), max, scene);
}
async function vehicle(L, name, S, scene, max) {
  const d = L.traffic[name], map = await picture(`life_${name}.webp`, { srgb: true, max: 1024 });
  return new Many(geo(d, (at) => { at("uv", uvs(d.uv, 4095), 2); at("ex", d.ex, 3); }), materials("car", { map: { value: map }, piv: { value: d.piv.map((v) => new THREE.Vector2(...v)) } }, S, { two: true }), max, scene);
}

/* ---- who lives here ---- */
const rnd = (a) => () => { a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
const C = (h, k = 1.45) => { const c = new THREE.Color(h); return [c.r * k, c.g * k, c.b * k]; };
const SHIRT = ["#e9e4d6", "#9fb7c9", "#c9a66b", "#7d9a86", "#d8d2c4", "#b06a50", "#5f7f9e", "#e2c9a0", "#8a5a6a"].map((x) => C(x)), LUNGI = ["#3d6a8a", "#7a3b46", "#3f6b52", "#a3703a", "#5a4a7a", "#8a8f96"].map((x) => C(x, 1.7)), SAREE = ["#b3203c", "#1f6f6a", "#c9791c", "#5b2a6e", "#0f5f8f", "#a8326e", "#3f7a3a", "#d4a92a"].map((x) => C(x, 1.5)), PALE = ["#f2efe6", "#dfe6ea", "#efe2cc", "#d9e4d4", "#cfd6e6"].map((x) => C(x, 1.5)), DARK = ["#2b2e3a", "#3a2a30", "#26382f", "#4a3a2a", "#1f2f4a"].map((x) => C(x, 1.6));
const WEAR = {
  lungi: [SHIRT, LUNGI], seller: [PALE, LUNGI], panjabi: [PALE, PALE], panjabi2: [[...SHIRT, ...SAREE], PALE], jeans: [[[1, 1, 1], [0.55, 0.75, 1], [1, 0.8, 0.5], [0.6, 0.9, 0.7], [0.35, 0.38, 0.45]], [[1, 1, 1]]], shirt: [[[1, 1, 1], [1.2, 1.3, 1.6], [0.8, 1.1, 0.9]], [[1, 1, 1]]],
  saree: [SAREE, SAREE], salwar: [SAREE, [...PALE, ...SAREE]], hijab: [[...DARK, ...SAREE], [...PALE, ...SAREE]], boy: [[...SHIRT, ...SAREE], DARK],
};
const MEN = ["lungi", "panjabi2", "jeans", "shirt", "panjabi", "seller"], WOMEN = ["saree", "salwar", "hijab"];
const WALKS = { lungi: "walk2", seller: "walk3", panjabi: "walks", panjabi2: "walk1", jeans: "walk1", shirt: "walk3", saree: "walk3", salwar: "walkw", hijab: "walks", boy: "walk1" };
const clamp = (v, a, b) => Math.max(a, Math.min(b, v)), sm = (t) => ((t = clamp(t, 0, 1)), t * t * (3 - 2 * t));

export class Life {
  /* frame(s) gives the road at s; lane(s) says which side the camera is on there; spots come from the street itself */
  constructor(scene, { frame, lane, spots, still }) {
    Object.assign(this, { scene, frame, lane, still, S: shared(), many: {}, on: false, t: 40 });
    this.group = new THREE.Group();
    scene.add(this.group);
    this.spots = spots;
  }
  async load() {
    const L = (this.L = await lib()), g = this.group, n = small ? 10 : 22;
    const kinds = small ? ["lungi", "panjabi2", "saree", "salwar", "seller"] : Object.keys(L.people);
    this.kinds = kinds;
    await Promise.all([
      ...kinds.map((k) => person(L, k, this.S, g, n, small ? [0, 0] : [0, 1]).then((m) => (this.many[k] = m))),
      ...["dog", "dogsit", "doglie", "cat", "cow", "coweat"].map((k) => animal(L, k, this.S, g, 6).then((m) => (this.many[k] = m))),
      animal(L, "crow", this.S, g, 40).then((m) => (this.many.crow = m)), animal(L, "pigeon", this.S, g, 24).then((m) => (this.many.pigeon = m)),
      vehicle(L, "rick", this.S, g, 4).then((m) => (this.many.rick = m)), vehicle(L, "cng", this.S, g, 3).then((m) => (this.many.cng = m)),
    ]);
    this.blobs();
    this.cast();
    this.on = true;
  }
  /* the soft darkness where feet and wheels meet the ground */
  blobs() {
    const g = new THREE.InstancedBufferGeometry().copy(new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2));
    const b = (this.blob = new Many(g, [new THREE.ShaderMaterial({ transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -1,
      vertexShader: `${PLACE}varying vec2 q;varying float k;void main(){q=uv*2.-1.;k=iC.w;vec3 p=put(position*vec3(iB.x,1.,iB.y),1.)+iA.xyz;gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);}`,
      fragmentShader: "varying vec2 q;varying float k;void main(){float d=dot(q,q);if(d>1.)discard;float a=1.-d;gl_FragColor=vec4(.012,.01,.02,a*a*k);}" })], small ? 200 : 420, this.group));
    b.mesh[0].renderOrder = 1;
  }
  look(k, r) {
    const [a, b] = WEAR[k], sk = 0.78 + r() * 0.3;
    return { a: a[Math.floor(r() * a.length)], b: b[Math.floor(r() * b.length)], sk, size: 0.95 + r() * 0.09 };
  }
  pick(r, from) { const f = from.filter((k) => this.kinds.includes(k)); return f[Math.floor(r() * f.length)] ?? this.kinds[0]; }
  cast() {
    const r = rnd(5), N = small ? 15 : 46;
    // passers-by: they keep to the edges of the road and the pavements, both ways
    this.walkers = Array.from({ length: N }, (_, i) => {
      const w = r(), k = i % 9 === 4 ? this.pick(r, ["boy", "jeans"]) : w < 0.6 ? this.pick(r, MEN) : this.pick(r, WOMEN), carry = i % 11 === 3, dir = r() < 0.5 ? 1 : -1;
      const kind = carry ? this.pick(r, ["lungi", "seller"]) : k, clip = carry ? "carry" : k === "boy" && i % 2 ? "run" : WALKS[k];
      return { k: kind, clip, carry, ...this.look(kind, r), s: -20 + (i / N) * 100, side: (i % 2 ? 1 : -1) * (3.35 + r() * 1.0), dir, ph: r(), pace: 0.88 + r() * 0.2, wob: r() * 6 };
    });
    // some go in pairs, chatting
    for (let i = 5; i < N - 1; i += 7) Object.assign(this.walkers[i + 1], { s: this.walkers[i].s + 0.15, side: this.walkers[i].side + 0.62 * Math.sign(3.9 - Math.abs(this.walkers[i].side)) * Math.sign(this.walkers[i].side), dir: this.walkers[i].dir, pace: this.walkers[i].pace, clip: this.walkers[i].clip === "carry" || this.walkers[i].clip === "run" ? WALKS[this.walkers[i + 1].k] : this.walkers[i].clip, carry: false, pair: this.walkers[i] });
    // those who stay put: at the stalls, at shop fronts, on benches
    this.stay = this.spots.map((q, i) => { const R = rnd(100 + i), k = this.pick(R, q.who ? [].concat(q.who) : R() < 0.55 ? MEN : WOMEN); return { ...q, k, ...this.look(k, R), ph: R(), pace: 0.92 + R() * 0.16 }; });
    this.cars = (small ? [["rick", 24], ["rick", 62]] : [["rick", 18], ["cng", 46], ["rick", 74]]).map(([k, s], i) => ({ k, s, d: 0, dir: -1, i, v: k === "cng" ? 5.2 : 3.3, rider: this.look("lungi", rnd(60 + i)), ride: this.look("saree", rnd(70 + i)) }));
    const pets = [["dog", 12], ["cat", 27], ["dogsit", 41], ["dog", 58], ["doglie", 73], ["cat", 88], ["cow", 118], ["dogsit", 126], ["dog", 150], ["cat", 158], ["dogsit", 178], ["cow", 207], ["dog", 214], ["cat", 240], ["dog", 252], ["doglie", 276], ["coweat", 306], ["dog", 288]];
    this.pets = pets.map(([k, s], i) => ({ k, s0: s, s, side: (i % 2 ? 1 : -1) * (k.startsWith("cow") ? 3.0 : k === "cat" ? 4.25 : 3.0 + (i % 3) * 0.45), dir: i % 4 < 2 ? 1 : -1, ph: i * 0.37, tint: k === "dog" ? [[1, 1, 1], [0.62, 0.55, 0.5], [1.15, 1.1, 1.0]][i % 3] : k === "cat" ? [[1, 1, 1], [0.5, 0.5, 0.55], [1.2, 1.25, 1.35]][i % 3] : [1, 1, 1], wait: 0 }));
    const R = rnd(9);
    this.birds = [];
    for (let i = 0; i < (small ? 10 : 24); i++) this.birds.push({ k: "crow", s: 5 + (i * 290) / 24 + R() * 6, side: (i % 2 ? 1 : -1) * (1.6 + R() * 2.4), y: 0, ph: R(), up: 0, sc: 1 + R() * 0.15, yaw: R() * 6.3 });
    for (let i = 0; i < (small ? 8 : 18); i++) this.birds.push({ k: "pigeon", s: [20, 78, 150, 212, 250, 290][Math.floor(i / 3)] + R() * 2.4, side: (Math.floor(i / 3) % 2 ? 1 : -1) * (2.4 + R() * 1.3), y: 0, ph: R(), up: 0, sc: 1, yaw: R() * 6.3 });
    this.sky = Array.from({ length: small ? 4 : 11 }, (_, i) => ({ r: 14 + R() * 26, h: 15 + R() * 14, v: (0.1 + R() * 0.09) * (i % 2 ? 1 : -1), a: R() * 6.3, ds: -10 + R() * 70, big: i % 3 === 0, x: (R() - 0.5) * 30 }));
  }
  /* people the buildings ask for: [x, z, height, turn, who], with folk0 at the tea stall making the tea */
  settle(i, list) {
    this.stay = this.stay.filter((q) => q.seg !== i);
    list.forEach(([x, z, y, turn, who], n) => {
      const R = rnd(300 + i * 17 + n), s = -z, f = this.frame(s), side = (x - f.x) / f.rx, cook = i === 9 && who === "folk0";
      const k = cook ? this.pick(R, ["seller", "lungi"]) : this.pick(R, n % 2 ? WOMEN : MEN), l = this.look(k, R);
      const clip = cook ? "tea" : i === 9 ? "sip" : ["talk1", "idle2", "talk2", "idle1"][n % 4];
      this.stay.push({ seg: i, k, ...l, clip, s: s + (f.rz * side) , side, yaw: turn - f.h, y: y > 0.3 ? y : undefined, ph: R(), pace: 0.95 + R() * 0.1 });
    });
  }
  /* the measured light, as a small picture: one column every 4 metres */
  light(pr, tint) {
    const d = this.S.probes.value.image.data, half = THREE.DataUtils.toHalfFloat;
    for (const p of pr) {
      const x = Math.round((p.s + 16) / 4);
      if (x < 0 || x > 82) continue;
      for (let k = 0; k < 9; k++) for (let c = 0; c < 3; c++) (d[((k) * 83 + x) * 4 + c] = half(p.a[k][c])), (d[((k + 9) * 83 + x) * 4 + c] = half(p.p[k][c]));
      d[(18 * 83 + x) * 4] = half(p.sunc[0] > 1 ? p.sun : 0);
    }
    this.S.probes.value.needsUpdate = true;
  }
  ground(side) { const a = Math.abs(side); return a > 3.05 ? 0.155 + 0.02 * clamp((a - 3.2) / 2, 0, 1) : 0.004 + 0.05 * (1 - (a / 3.1) ** 2); }
  put(m, s, side, yaw, f, clip, frame, look, fade, y) {
    const F = this.frame(s), x = F.x + F.rx * side, z = F.z + F.rz * side, gy = y ?? this.ground(side);
    m.add([x, gy, z, yaw], [clip, frame, s, look.size ?? 1], [...(look.a ?? [1, 1, 1]), fade], [...(look.b ?? [1, 1, 1]), look.sk ?? 1]);
    return [x, gy, z];
  }
  human(o, s, side, yaw, clip, fr, fade, y) {
    const F = this.frame(s), x = F.x + F.rx * side, z = F.z + F.rz * side, d = Math.hypot(x - this.eye.x, z - this.eye.z);
    // nobody walks through the camera
    const near = sm((d - 0.9) / 0.9);
    fade = Math.min(fade, near);
    if (fade < 0.02) return;
    const c = this.L.clips[clip], m = this.many[o.k];
    if (!m || !this.seen(x, z, d)) return;
    this.put(m[d < 8.5 ? 0 : 1], s, side, yaw, 0, c[0], ((fr % c[1]) + c[1]) % c[1], o, fade, y);
    if (y == null) this.blob.add([x, this.ground(side) + 0.008, z, yaw], [0.66, 0.6, 0, 0], [0, 0, 0, 0.36 * fade], [0, 0, 0, 0]);
    // and a small dark one under each foot, gone while it is in the air
    if (y == null && d < 22) {
      const F = this.L.people[o.k].feet, r = (c[0] + Math.round(((fr % c[1]) + c[1]) % c[1])) * 8, q = Math.cos(yaw), p = Math.sin(yaw), z0 = o.size ?? 1;
      for (let i = r; i < r + 8; i += 4) {
        const k = 1 - F[i + 1] / 0.13;
        if (k <= 0) continue;
        const a = (F[i] * q + F[i + 2] * p) * z0, b = (F[i + 2] * q - F[i] * p) * z0;
        this.blob.add([x + a, this.ground(side) + 0.009, z + b, yaw + F[i + 3]], [0.2, 0.38, 0, 0], [0, 0, 0, 0.8 * Math.min(1, k) * fade], [0, 0, 0, 0]);
      }
    }
    return [x, z];
  }
  /* roughly inside the picture? a wide margin, so long shadows never pop */
  seen(x, z, d) {
    if (d < 7) return true;
    const e = this.eye, w = this.dir;
    return (x - e.x) * w.x + (z - e.z) * w.z > d * 0.42;
  }
  step(dt, S0, v0, cam, power, sun) {
    if (!this.on) return;
    const { L, S } = this, t = (this.t += this.still ? 0 : dt), move = this.still ? 0 : dt;
    this.eye = cam.position;
    this.dir = (this.dir ?? new THREE.Vector3());
    cam.getWorldDirection(this.dir);
    S.power.value = power;
    S.sunc.value.copy(sun.color).multiplyScalar(sun.k);
    S.sund.value.copy(sun.dir);
    for (const k in this.many) [].concat(this.many[k]).forEach((m) => m.begin());
    this.blob.begin();
    const far = small ? 58 : 82, back = 22, span = far + back, edge = (s) => sm((s - S0 + back) / 4) * sm((S0 + far - s) / 10) * sm((s + 17) / 3) * sm((330 - s) / 8);
    /* passers-by, who step aside for each other */
    const W = this.walkers;
    for (const w of W) w.want = 0;
    for (let i = 0; i < W.length; i++) for (let k = i + 1; k < W.length; k++) {
      const a = W[i], b = W[k], ds = Math.abs(a.s - b.s), dx = (a.now ?? a.side) - (b.now ?? b.side);
      if (ds > 1.9 || Math.abs(dx) > 0.72) continue;
      const p = (0.74 - Math.abs(dx)) * sm((1.9 - ds) / 1.2) * 0.75 * (dx < 0 ? -1 : 1);
      a.want += p; b.want -= p;
    }
    for (const w of W) {
      w.off = (w.off ?? 0) + (clamp(w.want + (w.off ?? 0) * 0.55, -0.7, 0.7) - (w.off ?? 0)) * Math.min(1, dt * 2.4);
      const c = L.clips[w.clip], sp = c[3] * w.pace;
      w.s += w.dir * sp * move;
      while (w.s < S0 - back) w.s += span;
      while (w.s > S0 + far) w.s -= span;
      const f = this.frame(w.s), wob = Math.sin(w.s * 0.21 + w.wob) * 0.16;
      let side = w.side + wob + w.off;
      for (const q of this.hard) if (Math.abs(q[0] - w.s) < q[2] + 1.6 && side * q[1] > 0) side += (q[1] * q[3] - side) * sm((q[2] + 1.6 - Math.abs(q[0] - w.s)) / 1.4);
      const drift = w.now == null || !move ? 0 : clamp((side - w.now) / move / Math.max(0.6, sp), -0.6, 0.6);
      w.tw = (w.tw ?? 0) + (drift - (w.tw ?? 0)) * Math.min(1, dt * 5);
      w.now = clamp(side, -4.55, 4.55);
      side = w.now;
      const yaw = f.h + (w.dir > 0 ? Math.PI - w.tw : w.tw) + Math.cos(w.s * 0.21 + w.wob) * 0.03 * -w.dir;
      this.human(w, w.s, side, yaw, w.clip, (t + w.ph * 9) * c[2] * w.pace, edge(w.s));
    }
    /* people who stay */
    for (const q of this.stay) {
      if (q.s < S0 - back || q.s > S0 + far) continue;
      const c = L.clips[q.clip], f = this.frame(q.s);
      this.human(q, q.s, q.side, f.h + q.yaw, q.clip, (t * q.pace + q.ph * 30) * c[2], edge(q.s), q.y == null ? undefined : q.y);
    }
    /* traffic keeps to the side the camera is not on */
    for (const c of this.cars) {
      const lead = this.cars.filter((o) => o !== c && o.s < c.s && c.s - o.s < 9).length;
      const v = lead ? Math.min(c.v, 3.2) : c.v;
      c.s -= v * move;
      c.d += v * move;
      while (c.s < S0 - back) c.s += span + 6;
      while (c.s > S0 + far + 6) c.s -= span + 6;
      const L0 = this.lane(c.s), side = L0 * 2.05, f = this.frame(c.s), g = this.frame(c.s - 1.5), yaw = f.h + Math.PI + (this.lane(c.s - 1.5) * 2.05 - side) * 0.55, x = f.x + f.rx * side, z = f.z + f.rz * side, d = Math.hypot(x - this.eye.x, z - this.eye.z), fade = Math.min(edge(c.s), sm((d - 1.4) / 1.2)) * sm((Math.abs(L0) - 0.72) / 0.2);
      if (fade < 0.02 || !this.seen(x, z, d)) continue;
      const bob = Math.sin(c.d * 3.1 + c.i) * 0.006;
      this.many[c.k].add([x, 0.03 + bob, z, yaw], [c.d / 0.355, 0, c.s, 1], [1, 1, 1, fade], [1, 1, 1, 1]);
      this.blob.add([x, 0.036, z, yaw], c.k === "cng" ? [1.9, 2.9, 0, 0] : [1.7, 2.6, 0, 0], [0, 0, 0, 0.62 * fade], [0, 0, 0, 0]);
      const at = (fw, sd) => [c.s - fw, side + sd];
      const face = yaw + Math.PI;
      if (c.k === "rick") {
        const cy = L.clips.cycle;
        this.rider("lungi", c.rider, x, z, face, 0, 0, "cycle", ((c.d / 0.355) * 0.42 / (Math.PI * 2)) * cy[1], c.s, fade, 0.03 + bob, d);
        this.rider("saree", c.ride, x, z, face, 0.02, 0.16, "sit1", t * 15 + 40, c.s, fade, 0.03 + 0.27 + bob, d);
      } else {
        this.rider("jeans", c.rider, x, z, face, 0.74, 0, "sit1", t * 15, c.s, fade, 0.03 + 0.3 + bob, d);
        this.rider("panjabi2", c.ride, x, z, face, -0.08, -0.24, "sit2", t * 15 + 60, c.s, fade, 0.03 + 0.33 + bob, d);
      }
    }
    /* dogs, cats, a cow */
    for (const p of this.pets) {
      if (p.s < S0 - back || p.s > S0 + far) continue;
      const a = L.animals[p.k], walk = p.k === "dog" || p.k === "cat" || p.k === "cow", sp = p.k === "cat" ? 0.62 : p.k === "cow" ? 0.7 : 1.05;
      if (walk) {
        p.s += p.dir * sp * move;
        if (Math.abs(p.s - p.s0) > 9) p.dir = Math.sign(p.s0 - p.s);
        p.turn = (p.turn ?? p.dir) + (p.dir - (p.turn ?? p.dir)) * Math.min(1, move * 2.2);
      }
      const f = this.frame(p.s), m = this.many[p.k], side = p.side + (walk ? Math.sin(p.s * 0.5) * 0.12 : 0), y = this.ground(side), yaw = f.h + (walk ? Math.PI * (0.5 + 0.5 * p.turn) : p.side > 0 ? -1.2 : 1.9), x = f.x + f.rx * side, z = f.z + f.rz * side, d = Math.hypot(x - this.eye.x, z - this.eye.z), fade = Math.min(edge(p.s), sm((d - 0.6) / 0.7));
      if (fade < 0.02 || !this.seen(x, z, d)) continue;
      m.add([x, y, z, yaw], [0, (((t + p.ph) * a.fps * (p.k === "dogsit" ? 0.5 : 1)) % a.f), p.s, 1], [...p.tint, fade], [1, 1, 1, 1]);
      const big = p.k.startsWith("cow");
      this.blob.add([x, y + 0.006, z, yaw], big ? [1.0, 2.2, 0, 0] : p.k === "doglie" ? [0.9, 0.7, 0, 0] : [0.42, p.k === "dogsit" ? 0.6 : 0.85, 0, 0], [0, 0, 0, 0.5 * fade], [0, 0, 0, 0]);
    }
    /* and the one who won't move */
    if (this.cow && this.cow.s > S0 - back && this.cow.s < S0 + far) {
      const c = this.cow, k = c.walk ? "cow" : "coweat", a = L.animals[k], f = this.frame(c.s), x = f.x + f.rx * c.side, z = f.z + f.rz * c.side, y = this.ground(c.side), d = Math.hypot(x - this.eye.x, z - this.eye.z), yaw = f.h + (c.out * Math.PI) / 2, fade = Math.min(edge(c.s), sm((d - 0.6) / 0.7));
      if (fade > 0.02 && this.seen(x, z, d)) {
        this.many[k].add([x, y, z, yaw], [0, (t * a.fps) % a.f, c.s, 1], [1.1, 1.0, 0.92, fade], [1, 1, 1, 1]);
        this.blob.add([x, y + 0.006, z, yaw], [1.0, 2.2, 0, 0], [0, 0, 0, 0.55 * fade], [0, 0, 0, 0]);
      }
    }
    /* birds hop about, and scatter when the rickshaw comes */
    for (const b of this.birds) {
      if (b.s < S0 - 12 || b.s > S0 + 60) { b.up = 0; b.gone = 0; continue; }
      const gap = b.s - S0, crow = b.k === "crow", m = this.many[b.k], a = L.animals[b.k];
      if (!b.gone && gap < 5.5 + b.ph * 3 && gap > -3 && Math.abs(v0) > 0.6) b.gone = 0.001;
      if (b.gone) b.gone += move;
      const u = b.gone || 0;
      if (u > 9) { b.gone = 0; b.s += 0.5 * (b.ph - 0.5); }
      const hop = u ? 0 : Math.max(0, Math.sin(t * 5.3 + b.ph * 40)) * (Math.sin(t * 0.7 + b.ph * 20) > 0.75 ? 0.05 : 0);
      const rise = u < 5 ? u : 9 - u > 4 ? 5 : Math.max(0, ((9 - u) / 4) * 5), out = Math.sign(b.side), side = b.side + out * Math.min(rise, 3) * 0.5 + Math.sin(u * 1.4 + b.ph * 6) * 0.5 * Math.min(1, u) * (u < 8 ? 1 : 0), y = this.ground(b.side) + hop + 5.6 * sm(rise / 3.4) + 0.4 * Math.sin(u * 2.1) * Math.min(1, u) * (rise > 1 ? 1 : 0), s = b.s + rise * (1.2 + b.ph);
      const f = this.frame(s), x = f.x + f.rx * side, z = f.z + f.rz * side, d = Math.hypot(x - this.eye.x, z - this.eye.z);
      if (!this.seen(x, z, d)) continue;
      const fr = u ? (crow ? 84 + ((t * 26 + b.ph * 30) % 30) : 6 + ((t * 24 + b.ph * 12) % 16)) : crow ? ((t * 9 + b.ph * 70) % 78) : 0;
      const yaw = u ? f.h + Math.PI + out * -0.5 : b.yaw + Math.floor(t * 0.3 + b.ph * 5) * 0.9, lift = u && !crow ? -0.42 : 0;
      m.add([x, y + lift, z, yaw], [0, fr, s, b.sc], [1, 1, 1, edge(s)], [u ? -2 - this.ground(side) : 1, 1, 1, 1]);
      if (!u) this.blob.add([x, this.ground(side) + 0.006, z, yaw], [0.2, 0.36, 0, 0], [0, 0, 0, 0.45], [0, 0, 0, 0]);
    }
    /* kites and crows turning high above */
    for (const k of this.sky) {
      k.a += k.v * move;
      const f = this.frame(S0 + k.ds), x = f.x + k.x + Math.cos(k.a) * k.r, z = f.z + Math.sin(k.a) * k.r, glide = k.big || Math.sin(t * 0.5 + k.ds) > 0;
      this.many.crow.add([x, k.h + Math.sin(k.a * 3) * 1.2, z, Math.atan2(-Math.sin(k.a) * Math.sign(k.v), Math.cos(k.a) * Math.sign(k.v))], [0, glide ? 100.5 : 84 + ((t * 22 + k.ds) % 30), S0, k.big ? 2.7 : 1.25], [...(k.big ? [2.4, 1.6, 1.0] : [1, 1, 1]), 1], [-102, 1, 1, 1]);
    }
    for (const k in this.many) [].concat(this.many[k]).forEach((m) => m.end());
    this.blob.end();
  }
  /* the bell: every bird nearby takes off */
  startle(S0) {
    for (const b of this.birds ?? []) if (!b.gone && b.s > S0 - 6 && b.s < S0 + 26) b.gone = 0.001;
  }
  /* somebody sitting on something that moves */
  rider(k, look, x, z, yaw, fwd, sd, clip, fr, s, fade, y, d) {
    const m = this.many[k] ?? this.many[this.kinds[0]], c = this.L.clips[clip], sn = Math.sin(yaw), cs = Math.cos(yaw);
    m[d < 8.5 ? 0 : 1].add([x - 0 + sn * -fwd * -1 + cs * sd, y, z + cs * fwd - sn * sd, yaw], [c[0], ((fr % c[1]) + c[1]) % c[1], s, 1], [...look.a, fade], [...look.b, look.sk]);
  }
  get hard() { return this._hard ?? []; }
  set hard(v) { this._hard = v; }
}
