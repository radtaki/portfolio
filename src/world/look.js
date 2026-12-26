/* How the picture is developed: soft highlights like film, a little contrast, and on larger screens
   a last pass with a touch of sharpness, darker corners and fine grain. */
import * as THREE from "three";
import { ShaderPass } from "three/addons/postprocessing/ShaderPass.js";

THREE.ShaderChunk.tonemapping_pars_fragment = THREE.ShaderChunk.tonemapping_pars_fragment.replace(
  /vec3 CustomToneMapping\(\s*vec3 color\s*\)\s*\{\s*return color;\s*\}/,
  `vec3 CustomToneMapping(vec3 color){
 vec3 c=AgXToneMapping(color*1.32);
 c=pow(c,vec3(1.16));
 float l=dot(c,vec3(.2126,.7152,.0722));
 return max(vec3(0.),mix(vec3(l),c,1.3));
}`
);
export const TONE = THREE.CustomToneMapping;
export function lastPass() {
  const p = new ShaderPass(new THREE.ShaderMaterial({
    toneMapped: true, depthTest: false, depthWrite: false,
    uniforms: { tDiffuse: { value: null }, px: { value: new THREE.Vector2() }, t: { value: 0 }, sharp: { value: 0.32 }, dim: { value: 0.3 }, toneMappingExposure: { value: 1 }, film: { value: 1 } },
    vertexShader: "varying vec2 q;void main(){q=uv;gl_Position=vec4(position.xy,0.,1.);}",
    fragmentShader: `uniform sampler2D tDiffuse;uniform vec2 px;uniform float t,sharp,dim,film;varying vec2 q;
${THREE.ShaderChunk.tonemapping_pars_fragment.replace("uniform float toneMappingExposure;", "uniform float toneMappingExposure;")}
vec3 get(vec2 u){vec3 c=min(texture2D(tDiffuse,u).rgb,vec3(60.));return film>.5?CustomToneMapping(c):c;}
float h(vec2 p){vec3 a=fract(vec3(p.xyx)*.1031);a+=dot(a,a.yzx+33.33);return fract((a.x+a.y)*a.z);}
void main(){
 vec3 c=get(q),n=get(q+vec2(0.,px.y)),s=get(q-vec2(0.,px.y)),e=get(q+vec2(px.x,0.)),w=get(q-vec2(px.x,0.));
 vec3 lo=min(c,min(min(n,s),min(e,w))),hi=max(c,max(max(n,s),max(e,w)));
 c=clamp(c+(c*4.-n-s-e-w)*sharp*.25*(1.-smoothstep(.1,.5,hi-lo)*.6),lo*.92,hi*1.06);
 vec2 v=(q-.5)*vec2(1.,.86);c*=1.-dim*smoothstep(.12,.62,dot(v,v)*1.5);
 vec3 o=sRGBTransferOETF(vec4(c,1.)).rgb;
 float g=h(gl_FragCoord.xy+fract(t)*vec2(311.,173.))+h(gl_FragCoord.yx+fract(t*1.7)*vec2(91.,257.))-1.;
 o+=g*.016*(1.-.6*dot(o,vec3(.33)));
 gl_FragColor=vec4(o,1.);
}`,
  }));
  p.material.toneMapped = false;
  return p;
}
