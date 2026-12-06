"""Build hook: execute after localize.py, inside pinned upstream working directory."""
from pathlib import Path
import base64,gzip,json
ROOT=Path(__file__).resolve().parent
asset=gzip.decompress(base64.b64decode((ROOT/'assets/azone-hero.gz.b64').read_bytes())).decode()
json.loads(asset)
def replace(path,anchor,value):
 p=Path(path); t=p.read_text(); n=t.count(anchor)
 if n!=1: raise RuntimeError(f'AZONE HERO: {path}: expected one anchor, got {n}')
 p.write_text(t.replace(anchor,value,1))
code=r'''
const azHeroData = AZ_HERO_DATA;
SKINS.jinna.name='AZONE HERO';
SKINS.jinna.role='Team AZONE';
let azHeroAtlas;
function azHeroGeometry(lod){
  const key='azoneHero';
  if(SOLDIER_GEOS[key])return SOLDIER_GEOS[key];
  const read=(k,T)=>new T(chibiBytes(azHeroData[k]).buffer);
  const g=new THREE.BufferGeometry();
  g.setAttribute('position',new THREE.BufferAttribute(read('p',Float32Array),3));
  g.setAttribute('uv',new THREE.BufferAttribute(read('uv',Float32Array),2));
  g.setAttribute('skinIndex',new THREE.BufferAttribute(read('b',Uint8Array),4));
  g.setAttribute('skinWeight',new THREE.BufferAttribute(read('w',Float32Array),4));
  g.setIndex(new THREE.BufferAttribute(read('i',Uint16Array),1));
  g.computeVertexNormals();g.computeBoundingBox();
  g.boundingSphere=new THREE.Sphere(new V3(0,0.1,0),1.6);g.userData.shared=true;
  return SOLDIER_GEOS[key]=g;
}
function azHeroMaterial(mode){
  if(!azHeroAtlas){
    const tex=chibiBytes(azHeroData.tex),pal=chibiBytes(azHeroData.pal),rgba=new Uint8Array(tex.length*4);
    for(let i=0;i<tex.length;i++){const k=tex[i]*3;rgba[i*4]=pal[k];rgba[i*4+1]=pal[k+1];rgba[i*4+2]=pal[k+2];rgba[i*4+3]=255;}
    azHeroAtlas=new THREE.DataTexture(rgba,512,512);
    azHeroAtlas.encoding=THREE.sRGBEncoding;azHeroAtlas.generateMipmaps=true;
    azHeroAtlas.minFilter=THREE.LinearMipmapLinearFilter;azHeroAtlas.magFilter=THREE.LinearFilter;azHeroAtlas.needsUpdate=true;
  }
  const m=new THREE.MeshStandardMaterial({map:azHeroAtlas,roughness:.9,metalness:0,side:THREE.DoubleSide});
  m.userData.skU={tag:{value:new THREE.Color()},glow:{value:0},neon:{value:0}};
  if(mode==='tp')volumeLit(m);
  return m;
}
'''.replace('AZ_HERO_DATA',asset)
replace('src/06ga-tenues.js','const SKIN_REL =',code+'\nconst SKIN_REL =')
replace('src/06g-body.js',"function soldierGeometry(skin, lod) {", "function soldierGeometry(skin, lod) {\n  if(skin === 'jinna') return azHeroGeometry(lod);")
replace('src/06e-gear.js',"function gearMaterial(skin, mode) {", "function gearMaterial(skin, mode) {\n  if(skin === 'jinna' && mode !== 'fp') return azHeroMaterial(mode);")
print('AZONE HERO native skin hooks installed (jinna only)')
