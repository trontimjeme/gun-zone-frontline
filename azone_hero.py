"""AZONE HERO v2: replace old imported model with male and female native-rig skins."""
from pathlib import Path
import base64,gzip,json,struct
ROOT=Path(__file__).resolve().parent
def asset(name):
 d=json.loads(gzip.decompress(base64.b64decode((ROOT/f'assets/azone-{name}.gz.b64').read_bytes())))
 v,t=d['vertices'],d['triangles']
 for k,n in [('p',v*6),('uv',v*4),('b',v*4),('w',v*4),('i',t*6),('tex',512*512),('pal',768)]:
  if len(base64.b64decode(d[k]))!=n:raise RuntimeError(f'AZONE {name}: invalid {k}')
 if max(base64.b64decode(d['b']))>=31:raise RuntimeError('invalid bone index')
 if max(x[0] for x in struct.iter_unpack('<H',base64.b64decode(d['i'])))>=v:raise RuntimeError('invalid triangle index')
 return d
def replace(path,anchor,value):
 p=Path(path);t=p.read_text();n=t.count(anchor)
 if n!=1:raise RuntimeError(f'AZONE HERO: {path}: expected one anchor, got {n}')
 p.write_text(t.replace(anchor,value,1))
code=r'''
const azHeroData = AZ_HERO_DATA;
SKINS.jinna.name='AZONE HERO NAM';
SKINS.jinna.role='Team AZONE';
SKINS.jinna.tone=[[1,1,1],[1,1,1]];
SKINS.jinnaFemale={...SKINS.jinna,name:'AZONE NỮ',role:'Team AZONE'};
SKIN_IDS.push('jinnaFemale');
const azHeroAtlases={};
function azHeroGeometry(skin,lod){
  const key='azoneHero_'+skin;
  if(SOLDIER_GEOS[key])return SOLDIER_GEOS[key];
  const d=azHeroData[skin],read=(k,T)=>new T(chibiBytes(d[k]).buffer);
  const g=new THREE.BufferGeometry();
  g.setAttribute('position',new THREE.BufferAttribute(Float32Array.from(read('p',Int16Array),v=>v/14000),3));
  g.setAttribute('uv',new THREE.BufferAttribute(read('uv',Uint16Array),2,true));
  g.setAttribute('skinIndex',new THREE.BufferAttribute(read('b',Uint8Array),4));
  const raw=read('w',Uint8Array),w=new Float32Array(raw.length);
  for(let i=0;i<raw.length;i+=4){const s=raw[i]+raw[i+1]+raw[i+2]+raw[i+3]||1;for(let j=0;j<4;j++)w[i+j]=raw[i+j]/s;}
  g.setAttribute('skinWeight',new THREE.BufferAttribute(w,4));
  g.setIndex(new THREE.BufferAttribute(read('i',Uint16Array),1));
  g.computeVertexNormals();g.computeBoundingBox();
  g.boundingSphere=new THREE.Sphere(new V3(0,0.1,0),1.6);g.userData.shared=true;
  return SOLDIER_GEOS[key]=g;
}
function azHeroMaterial(skin,mode){
  if(!azHeroAtlases[skin]){
    const d=azHeroData[skin],tex=chibiBytes(d.tex),pal=chibiBytes(d.pal),rgba=new Uint8Array(tex.length*4);
    for(let i=0;i<tex.length;i++){const k=tex[i]*3;rgba[i*4]=pal[k];rgba[i*4+1]=pal[k+1];rgba[i*4+2]=pal[k+2];rgba[i*4+3]=255;}
    const m=new THREE.DataTexture(rgba,512,512);
    m.encoding=THREE.sRGBEncoding;m.generateMipmaps=true;
    m.minFilter=THREE.LinearMipmapLinearFilter;m.magFilter=THREE.LinearFilter;m.needsUpdate=true;
    azHeroAtlases[skin]=m;
  }
  const m=new THREE.MeshStandardMaterial({map:azHeroAtlases[skin],roughness:.9,metalness:0,side:THREE.DoubleSide});
  m.userData.skU={tag:{value:new THREE.Color()},glow:{value:0},neon:{value:0}};
  if(mode==='tp')volumeLit(m);
  return m;
}
'''.replace('AZ_HERO_DATA',json.dumps({'jinna':asset('male'),'jinnaFemale':asset('female')},separators=(',',':')))
replace('src/06ga-tenues.js','const SKIN_REL =',code+'\nconst SKIN_REL =')
replace('src/06g-body.js',"function soldierGeometry(skin, lod) {", "function soldierGeometry(skin, lod) {\n  if(skin === 'jinna' || skin === 'jinnaFemale') return azHeroGeometry(skin,lod);")
replace('src/06e-gear.js',"function gearMaterial(skin, mode) {", "function gearMaterial(skin, mode) {\n  if((skin === 'jinna' || skin === 'jinnaFemale') && mode !== 'fp') return azHeroMaterial(skin,mode);")
replace('src/06s-defis.js',"return jinnaTeamSkin(PL.ent?.team);","return PL.ent?.team === 1 ? 'jinnaBlack' : Settings.skin === 'jinnaFemale' ? 'jinnaFemale' : 'jinna';")
replace('src/06ga-tenues.js',"const skinOf = (e) => (jinnaTeamSkin(e.team));","const skinOf = (e) => e === PL.ent ? skinMine() : e.team === 1 ? 'jinnaBlack' : e.skin === 'jinnaFemale' ? 'jinnaFemale' : 'jinna';")
replace('src/09u-tenues.js',"const skinListed = () => ['jinna'];","const skinListed = () => ['jinna','jinnaFemale'];")
replace('src/09c-net.js',"return jinnaTeamSkin(P.t === 1 ? 1 : 0);","return P.t === 1 ? 'jinnaBlack' : P.sk === 'jinnaFemale' ? 'jinnaFemale' : 'jinna';")
print('AZONE HERO v2 native male/female skins installed')
