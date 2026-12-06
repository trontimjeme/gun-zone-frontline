"""Replace slot 7's green pulse visual with the optimized supplied game asset."""
from pathlib import Path
import base64,gzip,json,struct
ROOT=Path(__file__).resolve().parent
d=json.loads(gzip.decompress(base64.b64decode((ROOT/'assets/azone-slot7-sniper.gz.b64').read_bytes(),validate=True)))
low=d
d=json.loads(gzip.decompress(base64.b64decode((ROOT/'assets/azone-slot7-sniper-hd.gz.b64').read_bytes(),validate=True)))
d['near']=low['hi']
for lod in ('hi','near','lo'):
 m=d[lod]; v,t=m['vertices'],m['triangles']; ib=m.get('indexBytes',2)
 if ib not in (2,4):raise RuntimeError('invalid index width')
 for k,n in [('p',v*6),('n',v*3),('uv',v*4),('i',t*3*ib)]:
  if len(base64.b64decode(m[k],validate=True))!=n:raise RuntimeError('invalid slot7 '+lod+' '+k)
 if max(i[0] for i in struct.iter_unpack('<H' if ib==2 else '<I',base64.b64decode(m['i'])))>=v:raise RuntimeError('slot7 index')
assert len(d['maps'])==3
def replace(path,old,new):
 p=Path('src')/path;s=p.read_text();n=s.count(old)
 if n!=1:raise RuntimeError(f'Slot7 {path}: expected 1 match, got {n}: {old[:80]}')
 p.write_text(s.replace(old,new,1))
p=Path('src/06lb-pulse-h03.js')
s=p.read_text();a=s.index('const PULSE_MESH = ');b=s.index('const RED_PULSE_MESH = ',a)
s=s[:a]+s[b:]
a=s.index("defineGun('pulse_h03',");b=s.index("defineGun('pulse_red',",a)
code=r'''
const AZONE_SLOT7 = __ASSET__;
const azoneSlot7Geos={};
const azoneSlot7Mats={};
let azoneSlot7World=false;
function azoneSlot7Geometry(lod){
  if(azoneSlot7Geos[lod]) return azoneSlot7Geos[lod];
  const d=AZONE_SLOT7[lod],read=(k,T)=>new T(Uint8Array.from(atob(d[k]),c=>c.charCodeAt(0)).buffer);
  const g=new THREE.BufferGeometry();
  g.setAttribute('position',new THREE.BufferAttribute(Float32Array.from(read('p',Int16Array),v=>v/10000),3));
  g.setAttribute('normal',new THREE.BufferAttribute(Float32Array.from(read('n',Int8Array),v=>v/127),3));
  g.setAttribute('uv',new THREE.BufferAttribute(read('uv',Uint16Array),2,true));
  g.setIndex(new THREE.BufferAttribute(read('i',d.indexBytes===4?Uint32Array:Uint16Array),1));
  g.normalizeNormals();g.computeBoundingBox();g.computeBoundingSphere();
  g.userData.shared=true;
  return azoneSlot7Geos[lod]=g;
}
function azoneSlot7Material(lod='hi'){
  const k=lod==='hi'?'hi':'lo';
  if(azoneSlot7Mats[k])return azoneSlot7Mats[k];
  const maps=k==='hi'?AZONE_SLOT7.maps:AZONE_SLOT7.loMaps;
  const loader=new THREE.TextureLoader();
  const get=(i,srgb=false)=>{
    const t=loader.load('data:image/jpeg;base64,'+maps[i]);
    t.flipY=false;if(srgb)t.encoding=THREE.sRGBEncoding;
    t.anisotropy=4;return t;
  };
  const rm=get(2);
  const azoneSlot7Mat=new THREE.MeshStandardMaterial({map:get(1,true),normalMap:get(0),roughnessMap:rm,metalnessMap:rm,roughness:1,metalness:0.8,side:THREE.DoubleSide});
  azoneSlot7Mat.userData.shared=true;
  return azoneSlot7Mats[k]=azoneSlot7Mat;
}
defineGun('pulse_h03','rifle',({g,info})=>{
  const lod=azoneSlot7World?'near':'hi';
  g.add(new THREE.Mesh(azoneSlot7Geometry(lod),azoneSlot7Material(lod)));
  info.gripR.set(0,-.078,.013);
  info.gripL.set(0,-.035,-.237);
  info.butt=[0,0,.26];
  info.muzzle.position.set(0,.02,-.623);
  info.sightY=.105;
  info.adsZ=.17;
});
'''.replace('__ASSET__',json.dumps(d,separators=(',',':')))
p.write_text(s[:a]+code+'\n'+s[b:])
replace('06i-armes.js',"name: 'Pulse H-03', type: 'Laser hạng nặng'","name: 'AZONE Sniper', type: 'Laser xanh'")
replace('06i-armes.js',"model: 'pulse_h03', sound: 'sniper', auto: false, rpm: 20, recharge: 3","model: 'pulse_h03', sound: 'sniper', auto: false, rpm: 30, recharge: 2")
replace('06i-armes.js',"Một tia xanh hạ địch khi bắn trúng. Tự hồi năng lượng sau 3 giây.","Một tia xanh hạ địch khi bắn trúng. Tự hồi năng lượng sau 2 giây.")
replace('06-weapons.js',"const WORLD_GUN_KEYS = ['pulseEnergy',","const WORLD_GUN_KEYS = ['azoneSlot7','pulseEnergy',")
replace('06-weapons.js',"  info.group.updateMatrixWorld(true);\n  const L = { hi: {}, lo: {} };", """  info.group.updateMatrixWorld(true);
  if(gunSpec(key).model==='pulse_h03'){
    WORLD_GUN_MATS.azoneSlot7=azoneSlot7Material('lo');
    return WORLD_GUN_GEO[key]={muzzle:info.muzzle.position.clone(),kind:info.kind,grips:gunGrips(info),
      hi:{azoneSlot7:azoneSlot7Geometry('near')},lo:{azoneSlot7:azoneSlot7Geometry('lo')}};
  }
  const L = { hi: {}, lo: {} };""")
replace('06-weapons.js',"  const info = buildGunModel(key);\n  info.group.updateMatrixWorld(true);","""  let info;
  if(gunSpec(key).model==='pulse_h03'){
    azoneSlot7World=true;
    try{info=buildGunModel(key);}finally{azoneSlot7World=false;}
  }else info=buildGunModel(key);
  info.group.updateMatrixWorld(true);""")
print('AZONE slot7 HD: high detail first person, near/far LOD, original texture resolution and 2s recharge installed')
