import * as T from 'three'

// Plants as pictures: each sheet in public/sauna-map holds N x N photos of one scanned plant taken all around the
// upper hemisphere (blender/bake_impostors.py). A flat card faces the viewer and blends the three nearest photos.
const VIEW=`
uniform float uR,uN,uTime,uSway;
varying vec3 vP,vRay;varying float vOrtho;varying vec2 vTurn;varying float vDense;varying float vNear;
flat varying vec2 vF0,vF1,vF2;flat varying vec3 vWeight;
`
const VERTEX_HEAD='attribute float aDense;'+VIEW+`
vec3 toPlant(vec3 v){return vec3(vTurn.x*v.x+vTurn.y*v.z,v.y,vTurn.x*v.z-vTurn.y*v.x);}
vec4 plantCard(){
 vec3 base=instanceMatrix[3].xyz;float h=length(instanceMatrix[1].xyz);vTurn=normalize(instanceMatrix[0].xz);vDense=aDense;
 vec3 mid=base+vec3(0.,.5*h,0.);mat3 V=mat3(viewMatrix);vOrtho=projectionMatrix[3][3]>.5?1.:0.;
 vec3 eye=-(transpose(V)*viewMatrix[3].xyz);vec3 to=vOrtho>.5?vec3(V[0][2],V[1][2],V[2][2]):normalize(eye-mid);
 vec3 right=normalize(cross(vec3(0.,1.,0.),to)+vec3(1e-5,0.,0.)),up=cross(to,right);
 vec3 off=(right*position.x+up*position.y)*uR*1.06;
 vP=toPlant(off);vNear=vOrtho>.5?1.:smoothstep(.55,.95,distance(eye,mid)/h);  // too close, a picture is only a blur: let it dissolve
 vRay=vOrtho>.5?-toPlant(to):toPlant(eye-mid)/h;
 vec3 d=toPlant(to);d.y=max(d.y,0.);d/=abs(d.x)+d.y+abs(d.z)+1e-5;
 vec2 g=(clamp(vec2(d.x+d.z,d.x-d.z)*.5+.5,0.,1.))*(uN-1.),c=min(floor(g),uN-2.),f=g-c;
 vF0=c;vF2=c+1.;vF1=c+(f.x>f.y?vec2(1.,0.):vec2(0.,1.));vWeight=vec3(1.-max(f.x,f.y),abs(f.x-f.y),min(f.x,f.y));vWeight*=vWeight;vWeight/=vWeight.x+vWeight.y+vWeight.z;
 float bend=max(0.,position.y*.5+.5);bend*=bend*uSway*h;float ph=base.x*.05+base.z*.04;
 return vec4(mid+off*h+vec3(sin(uTime*.8+ph)*.7+sin(uTime*1.9+ph*3.)*.25,0.,cos(uTime*.6+ph)*.35)*bend,1.);
}
`
const FRAGMENT_HEAD='uniform sampler2D uSheet;'+VIEW+`
vec2 photoUv(vec2 cell){
 vec2 e=2.*cell/(uN-1.)-1.;vec3 d=vec3((e.x+e.y)*.5,0.,(e.x-e.y)*.5);d.y=1.-abs(d.x)-abs(d.z);d=normalize(d);
 vec3 r=normalize(cross(vec3(0.,1.,0.),d)+vec3(1e-5,0.,0.)),u=cross(d,r),ray=vOrtho>.5?vRay:vP-vRay;
 vec3 q=vP-ray*dot(vP,d)/min(dot(ray,d),-.05);return vec2(dot(q,r),dot(q,u))/uR*.5+.5;}
vec4 photo(sampler2D s,vec2 cell,vec2 uv){vec4 c=texture2D(s,(cell+clamp(uv,.004,.996))/uN);vec2 i=step(0.,uv)*step(uv,vec2(1.));c.a*=i.x*i.y;return c;}
`
// three.js uses "map" sampling points; the plant picture is resolved right after them.
const SAMPLE=`
vec2 p0=photoUv(vF0),p1=photoUv(vF1),p2=photoUv(vF2);
vec4 s0=photo(uSheet,vF0,p0),s1=photo(uSheet,vF1,p1),s2=photo(uSheet,vF2,p2);
vec3 aw=vec3(s0.a,s1.a,s2.a)*vWeight;float cover=aw.x+aw.y+aw.z;
// Shrunken copies lose thin twigs; give them some weight back so distant trees stay full.
vec2 texel=fwidth(p0)*vec2(textureSize(uSheet,0))/uN;float lod=max(0.,log2(max(texel.x,texel.y)));cover*=(1.+.22*min(lod,4.))*vNear;
`
const place=s=>s.replace('#include <begin_vertex>','vec4 card=plantCard();vec3 transformed=position;').replace('#include <project_vertex>','vec4 mvPosition=viewMatrix*card;gl_Position=projectionMatrix*mvPosition;')

export function createPlants({renderer,scene,low,uTime,snow}){
 const loader=new T.TextureLoader()
 const load=(file,srgb,then)=>loader.load('/sauna-map/'+file+'.webp',t=>{t.colorSpace=srgb?T.SRGBColorSpace:T.NoColorSpace;t.anisotropy=low?1:4;then(t)})
 // list: [x, y, z, height, turn, dense] per plant; dense = 1 inside the forest, where little sun reaches the trunks.
 return function plants(name,list,{views,radius,sway=.006,cast=true,gain=1,tint=.12,random=Math.random}){
  const uniforms={uSheet:{value:null},uNormals:{value:null},uR:{value:radius},uN:{value:views},uTime,uSway:{value:sway},uGain:{value:gain}}
  const material=new T.MeshStandardMaterial({roughness:.95,side:T.DoubleSide,alphaTest:.42,alphaToCoverage:true})
  material.customProgramCacheKey=()=>'plant'
  material.onBeforeCompile=s=>{Object.assign(s.uniforms,uniforms,snow)
   s.vertexShader=place(s.vertexShader.replace('#include <common>','#include <common>\n'+VERTEX_HEAD))
   s.fragmentShader=s.fragmentShader.replace('#include <common>','#include <common>\nuniform sampler2D uNormals;uniform float uGain,uSnow;uniform vec3 uSnowColor;\n'+FRAGMENT_HEAD)
    .replace('#include <color_fragment>',`#include <color_fragment>\n${SAMPLE}
     vec3 pn=(photo(uNormals,vF0,p0).xyz*aw.x+photo(uNormals,vF1,p1).xyz*aw.y+photo(uNormals,vF2,p2).xyz*aw.z)/max(aw.x+aw.y+aw.z,1e-4)*2.-1.;pn=vec3(pn.x,pn.z,-pn.y);  // Blender axes -> three.js axes
     vec3 plantN=normalize(pn+normalize(vec3(vP.x*2.2,vP.y+.45,vP.z*2.2))*.9);plantN=vec3(vTurn.x*plantN.x-vTurn.y*plantN.z,plantN.y,vTurn.y*plantN.x+vTurn.x*plantN.z);
     diffuseColor.rgb*=(s0.rgb*aw.x+s1.rgb*aw.y+s2.rgb*aw.z)/max(aw.x+aw.y+aw.z,1e-4)*uGain;
     diffuseColor.rgb*=mix(1.,.3+.7*smoothstep(-.35,.25,vP.y),vDense);
     diffuseColor.rgb=mix(diffuseColor.rgb,uSnowColor,uSnow*.85*smoothstep(.15,.75,pn.y+(diffuseColor.g-.1)*.6));
     diffuseColor.a=cover;`)
    .replace('#include <normal_fragment_begin>','vec3 normal=normalize((viewMatrix*vec4(plantN,0.)).xyz);vec3 nonPerturbedNormal=normal;')}
  const depth=new T.MeshDepthMaterial({depthPacking:T.RGBADepthPacking});depth.customProgramCacheKey=()=>'plantDepth'
  depth.onBeforeCompile=s=>{Object.assign(s.uniforms,uniforms)
   s.vertexShader=place(s.vertexShader.replace('#include <common>','#include <common>\n'+VERTEX_HEAD))
   s.fragmentShader=s.fragmentShader.replace('#include <common>','#include <common>\n'+FRAGMENT_HEAD).replace('#include <map_fragment>',SAMPLE+'diffuseColor.a=cover;')}
  const geometry=new T.PlaneGeometry(2,2);geometry.setAttribute('aDense',new T.InstancedBufferAttribute(Float32Array.from(list,p=>p[5]||0),1))
  const mesh=new T.InstancedMesh(geometry,material,Math.max(1,list.length)),o=new T.Object3D(),c=new T.Color()
  list.forEach(([x,y,z,h,turn],i)=>{o.position.set(x,y,z);o.rotation.set(0,turn,0);o.scale.setScalar(h);o.updateMatrix();mesh.setMatrixAt(i,o.matrix);mesh.setColorAt(i,c.setRGB(1-tint+random()*tint*2,1-tint+random()*tint*2,1-tint+random()*tint*1.6))})
  mesh.count=list.length;mesh.castShadow=cast;mesh.receiveShadow=false;mesh.customDepthMaterial=depth;mesh.frustumCulled=false;mesh.userData.noAO=true
  // The group follows the season; the mesh itself appears once its pictures have arrived.
  const group=new T.Group();mesh.visible=false;group.add(mesh);scene.add(group)
  const ready=()=>{if(!uniforms.uSheet.value||!uniforms.uNormals.value)return;mesh.visible=true;renderer.shadowMap.needsUpdate=true}
  load(name+(low?'-m':''),true,t=>{uniforms.uSheet.value=t;ready()});load(name+(low?'-n-m':'-n'),false,t=>{uniforms.uNormals.value=t;ready()})
  return group}
}

// A photographed surface that tiles; until it loads, the average colour stands in for it.
export function surface(file,average){
 const c=new T.Color(average).convertLinearToSRGB(),uniform={value:new T.DataTexture(Uint8Array.from([c.r*255,c.g*255,c.b*255,255]),1,1)};uniform.value.colorSpace=T.SRGBColorSpace;uniform.value.needsUpdate=true
 new T.TextureLoader().load('/sauna-map/tex-'+file+'.webp',t=>{t.colorSpace=T.SRGBColorSpace;t.wrapS=t.wrapT=T.RepeatWrapping;t.anisotropy=8;uniform.value.dispose();uniform.value=t})
 return uniform}
