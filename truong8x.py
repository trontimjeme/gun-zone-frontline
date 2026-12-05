"""Convert the CS GUNZONE COLLADA scene during the production build."""
from pathlib import Path
import gzip, json, math, shutil, xml.etree.ElementTree as ET
from PIL import Image, ImageDraw
source=Path(__file__).resolve().parent/"assets/CS_GUNZONE"
dest=Path("dist/truong8x")
dest.mkdir(parents=True,exist_ok=True)
with gzip.open(source/"cs-gunzone.dae.gz") as dae:
    root=ET.parse(dae).getroot()
ns={"c":root.tag.split("}")[0][1:]}
def q(e,s): return e.find(s,ns)
def qa(e,s): return e.findall(s,ns)
ids={e.get("id"):e for e in root.iter() if e.get("id")}
def ref(s): return ids[s.lstrip("#")]
def mul(a,b): return [sum(a[i*4+k]*b[k*4+j] for k in range(4)) for i in range(4) for j in range(4)]
I=[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1]
scale=float(q(root,"c:asset/c:unit").get("meter"))
assert q(root,"c:asset/c:up_axis").text.strip()=="Z_UP"
# Reuse the project's Italy surfaces for selected architectural details.
italy_surfaces = {
    "AZONE_MAT_TRIM": ("limestone_trim", 1.5),
    "AZONE_MAT_WOOD": ("aged_wood", 1.4),
    "AZONE_MAT_ROOF": ("terracotta_roof", 1.8),
    "AZONE_MAT_STONE": ("stone_blocks", 2),
    "Color_D01": ("plaster_cream", 2),
    "Pavers_Flagstone_Gray": ("floor_stone", 2),
    "Groundcover_Rock_Crushed_2_inch": ("earth", 1.5),
    "Pavers_Stone_Walk": ("cobblestone", 1.5),
}
materials={}
for material in qa(root,"c:library_materials/c:material"):
    effect=ref(q(material,"c:instance_effect").get("url"))
    color=q(effect,".//c:diffuse/c:color")
    surface=italy_surfaces.get(material.get("name"))
    if surface:
        texture, repeat=surface
        filename=f"italy_{texture}.png"
        shutil.copy2(source.parent/"Truong8x"/"textures"/filename,dest/filename)
        materials[material.get("id")]=((255,255,255),filename,repeat)
    else:
        assert color is not None, f"Missing material for {material.get('name')}"
        rgb=tuple(max(0,min(255,round(float(v)*255))) for v in color.text.split()[:3])
        materials[material.get("id")]=(rgb,None,0)
cellar_floor=[]
meshes_by_key={}
vertices_by_key={}
boxes=set()
structural_faces={}

def add_render_face(key, pts, axis, face):
    row=meshes_by_key.setdefault(key,[key,[],[],[]])
    vertices=vertices_by_key.setdefault(key,{})
    for point in pts:
        vertex=(point,face)
        if vertex not in vertices:
            vertices[vertex]=len(row[1])
            row[1].append(list(point))
            if key[1]:
                row[3].extend(round(point[a]/key[2],4) for a in range(3) if a!=axis)
        row[2].append(vertices[vertex])

def submerged_cellar_cap(name, pts):
    # The floors already cover these coplanar end caps at the foot of the arches.
    # Keep the side faces and all of the collision geometry.
    return (name in {"TUONG_HAM_5_VOM_THONG", "TUONG_SAU_HAM"}
            and all(abs(point[1]+3)<.001 for point in pts))

def add_box(lo,hi):
    if sum(high-low>.001 for low,high in zip(lo,hi))>=2:
        boxes.add(tuple(round(v,3) for a in range(3) for v in (lo[a]-.015,hi[a]+.015)))

def array(s):
    a=q(s,"c:float_array"); ac=q(s,"c:technique_common/c:accessor")
    v=list(map(float,a.text.split())); stride=int(ac.get("stride","1")); off=int(ac.get("offset","0"))
    return [v[off+i*stride:off+(i+1)*stride] for i in range(int(ac.get("count")))]
cache={}
def geometry(g):
    if g.get("id") in cache:return cache[g.get("id")]
    mesh=q(g,"c:mesh"); out=[]
    for t in qa(mesh,"c:triangles"):
        inputs=qa(t,"c:input"); stride=max(int(i.get("offset","0")) for i in inputs)+1
        vi=next(i for i in inputs if i.get("semantic")=="VERTEX")
        pi=next(i for i in qa(ref(vi.get("source")),"c:input") if i.get("semantic")=="POSITION")
        pos=array(ref(pi.get("source")))
        idx=list(map(int,q(t,"c:p").text.split()))
        out.append((t.get("material"),pos,idx[int(vi.get("offset","0"))::stride]))
    cache[g.get("id")]=out
    return out
def walk(node,parent,depth=0):
    assert depth<100
    mat=q(node,"c:matrix")
    world=mul(parent,list(map(float,mat.text.split()))) if mat is not None else parent
    for inst in qa(node,"c:instance_geometry"):
        binds={m.get("symbol"):materials[m.get("target").lstrip("#")] for m in qa(inst,".//c:instance_material")}
        name=node.get("name","")
        decorative=name.startswith("fruit_")
        paver=name.startswith("paver_")
        for symbol,positions,indices in geometry(ref(inst.get("url"))):
            key=binds[symbol]
            transformed=[]
            for point in positions:
                x,y,z=[sum(world[a*4+b]*point[b] for b in range(3))+world[a*4+3] for a in range(3)]
                transformed.append(tuple(round(v*scale,3) for v in (x,z,-y)))
            if name=="SAN_HAM_MO_RONG":
                cellar_floor.extend(transformed)
            if paver:
                add_box([min(p[a] for p in transformed) for a in range(3)],
                        [max(p[a] for p in transformed) for a in range(3)])
            for start in range(0,len(indices),3):
                pts=[transformed[i] for i in indices[start:start+3]]
                u,v=([p[a]-pts[0][a] for a in range(3)] for p in pts[1:])
                normal=[u[(a+1)%3]*v[(a+2)%3]-u[(a+2)%3]*v[(a+1)%3] for a in range(3)]
                if not any(normal):
                    continue
                axis=max(range(3),key=lambda a:abs(normal[a]))
                face=axis if normal[axis]>0 else axis+3
                if decorative:
                    add_render_face(key,pts,axis,face)
                elif not submerged_cellar_cap(name,pts):
                    # Opposite windings are the same surface with DoubleSide.
                    # Prefer upward-facing floors, then a textured surface.
                    signature=tuple(sorted(pts))
                    rank=(axis==1 and face==1, bool(key[1]))
                    previous=structural_faces.get(signature)
                    if previous is None or rank>previous[0]:
                        structural_faces[signature]=(rank,key,pts,axis,face)
                if not decorative and not paver:
                    add_box([min(p[a] for p in pts) for a in range(3)],
                            [max(p[a] for p in pts) for a in range(3)])
    for child in qa(node,"c:node"):walk(child,world,depth+1)
    for inst in qa(node,"c:instance_node"):walk(ref(inst.get("url")),world,depth+1)
scene=ref(q(root,"c:scene/c:instance_visual_scene").get("url"))
for node in qa(scene,"c:node"):walk(node,I)
for _,key,pts,axis,face in structural_faces.values():
    add_render_face(key,pts,axis,face)
meshes=list(meshes_by_key.values())
assert meshes and boxes
points=[p for row in meshes for p in row[1]]
lo=[min(p[a] for p in points) for a in range(3)]
hi=[max(p[a] for p in points) for a in range(3)]
cx=(lo[0]+hi[0])/2;cz=(lo[2]+hi[2])/2
for p in points:
    p[0]=round(p[0]-cx,3)
    p[2]=round(p[2]-cz,3)
boxes=[[round(value-offset,3) for value,offset in zip(box,(cx,cx,0,0,cz,cz))]
       for box in sorted(boxes)]
hx=(hi[0]-lo[0])/2;hz=(hi[2]-lo[2])/2
assert hx>2 and hz>2
hx=math.ceil(hx)
hz=math.ceil(hz)
bounds={"x0":-hx-1,"x1":hx+1,"z0":-hz-1,"z1":hz+1}
assert all(isinstance(v,int) for v in bounds.values())
assert (2*hx+2)*(2*hz+2)<250000, 'Map navigation grid too large'
teams={t:[[sign*hx*.7,0,hz*f] for f in (-.4,-.2,0,.2,.4)] for t,sign in (("CT",-1),("T",1))}
assert cellar_floor, "Missing SAN_HAM_MO_RONG in CS GUNZONE"
cellar = {
    "x0": round(min(p[0] for p in cellar_floor)-cx,3),
    "x1": round(max(p[0] for p in cellar_floor)-cx,3),
    "z0": round(min(p[2] for p in cellar_floor)-cz,3),
    "z1": round(max(p[2] for p in cellar_floor)-cz,3),
    "y": max(p[1] for p in cellar_floor),
}
render_meshes=[[color,texture,[v for point in positions for v in point],indices,uv]
               for (color,texture,_),positions,indices,uv in meshes]
(dest/"cs-gunzone-cellars-fixed.json").write_text(json.dumps([render_meshes,boxes],separators=(",",":")))
print("CS GUNZONE cellar floor",cellar)
im=Image.new("RGB",(960,540),(40,47,45))
d=ImageDraw.Draw(im)
s=min(440/hx,240/hz)
for x0,x1,y0,y1,z0,z1 in sorted(boxes,key=lambda b:b[3]):
    if y1<.1:continue
    c=max(60,min(180,85+int(y1*5)))
    d.rectangle((480+x0*s,270+z0*s,480+x1*s,270+z1*s),fill=(c,int(c*.84),int(c*.66)))
Path("assets/maps").mkdir(parents=True,exist_ok=True)
im.save("assets/maps/truong8x.webp",quality=88)
print("CS GUNZONE",len(meshes),"materials,",len(boxes),"colliders",bounds,"elevation",lo[1],hi[1])

def patch(path, old, new):
    p=Path(path); s=p.read_text()
    if s.count(old)!=1: raise RuntimeError(f"Expected one patch target in {path}: {old}")
    p.write_text(s.replace(old,new,1))

js=r"""
const truong8xBases=__BASES__;
const gunzoneCellar=__CELLAR__;
let gunzoneTeamNodes=null;
function gunzoneInCellar(x,y,z){
  const c=gunzoneCellar;
  return x>=c.x0 && x<=c.x1 && z>=c.z0 && z<=c.z1 && Math.abs(y-c.y)<.22;
}
function truong8xPlaceTeams(){
  gunzoneTeamNodes=[[],[]];
  for(let i=0;i<NAV.count;i++){
    if(NAV.comp[i]!==NAV.mainComp || NAV.adjStart[i+1]-NAV.adjStart[i]<2)continue;
    const x=NAV.nx[i],y=NAV.ny[i],z=NAV.nz[i];
    if(gunzoneInCellar(x,y,z))gunzoneTeamNodes[0].push(i);
    else if(x>2 && y>gunzoneCellar.y+1)gunzoneTeamNodes[1].push(i);
  }
  for(let team=0;team<2;team++){
    const nodes=gunzoneTeamNodes[team];
    if(!nodes.length)throw new Error('CS GUNZONE: thiếu điểm xuất phát cho đội '+team);
    const slots=[];
    const bases=truong8xBases[team];
    for(const [x,y,z] of [...bases,...bases.map(([x,y,z])=>[x+(team?-2:2),y,z])]){
      let best=-1,score=Infinity;
      for(const i of nodes){
        const nx=NAV.nx[i],nz=NAV.nz[i],ny=NAV.ny[i];
        if(slots.some(([sx,sz])=>(sx-nx)**2+(sz-nz)**2<2.25))continue;
        const distance=(nx-x)**2+(nz-z)**2+4*(ny-y)**2;
        if(distance<score){score=distance;best=i;}
      }
      if(best>=0)slots.push([NAV.nx[best],NAV.nz[best]]);
    }
    SPAWNS[team]=slots;
  }
}
function truong8xRandomSpawn(e){
  if(!gunzoneTeamNodes)return null;
  const ctx=spawnCtx(e);
  const nodes=MATCH.mode==='ffa'?gunzoneTeamNodes.flat():gunzoneTeamNodes[e.team];
  if(!nodes?.length)return null;
  const start=Math.floor(Math.random()*nodes.length);
  for(let pass=0;pass<3;pass++){
    for(let k=0;k<nodes.length;k++){
      const i=nodes[(start+k)%nodes.length],x=NAV.nx[i],y=NAV.ny[i],z=NAV.nz[i];
      if(entities.some(o=>o!==e&&o.alive&&!o.off&&Math.abs(o.pos.y-y)<1.8&&Math.hypot(o.pos.x-x,o.pos.z-z)<1.25))continue;
      if(pass<2&&ctx.foes.some(o=>Math.abs(o.pos.y-y)<2.5&&Math.hypot(o.pos.x-x,o.pos.z-z)<6))continue;
      if(!pass&&spawnSeen(ctx,x,z,y))continue;
      return new V3(x,y,z);
    }
  }
  // A crowded base still keeps its team on the correct floor.
  const i=nodes[start];
  return new V3(NAV.nx[i],NAV.ny[i],NAV.nz[i]);
}
MAPS.push({id:'truong8x',name:'CS GUNZONE',tag:'Đối kháng',desc:'Hai đội đối kháng.',nostalgia:'CS GUNZONE',ok:true});
MAP_DEFS.truong8x={
  type:'mid',bounds:__BOUNDS__,void:{kill:__KILL__},
  splat:__SPLAT__,
  textures:MAP_DEFS.sable.textures,skyPhoto:{...MAP_DEFS.italy.skyPhoto,horizonDrop:.16},atmo:{...MAP_DEFS.italy.atmo},
  spawns:truong8xBases[0].map(([x,y,z])=>[x,z]),
  poi:[[0,0,0,'M']],zones:[['Đối kháng',__ZONE__]],
  lane:x=>x < -15?'L':x>15?'E':'M',
  sniper:[0,0,0],coverZ:25,heli:[45,27],cam:52,surface:()=> 'concrete',
  async build(){
    const res=await fetch('truong8x/cs-gunzone-cellars-fixed.json');
    if(!res.ok)throw new Error('Không tải được CS GUNZONE: '+res.status);
    const [meshes,boxes]=await res.json();
    const loader=new THREE.TextureLoader();
    const textures=new Map(await Promise.all([...new Set(meshes.map(row=>row[1]).filter(Boolean))].map(async file=>{
      const texture=await loader.loadAsync('truong8x/'+file);
      texture.wrapS=texture.wrapT=THREE.RepeatWrapping;
      texture.encoding=THREE.sRGBEncoding;
      return [file,texture];
    })));
    const unowned=new Set(textures.keys());
    for(const [[r,g,b],file,positions,indices,uv] of meshes){
      const geometry=new THREE.BufferGeometry();
      geometry.setAttribute('position',new THREE.Float32BufferAttribute(positions,3));
      geometry.setIndex(indices);geometry.computeVertexNormals();geometry.computeBoundingSphere();
      const color=new THREE.Color((r<<16)|(g<<8)|b).convertSRGBToLinear();
      const map=textures.get(file) || null;
      if(map)geometry.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2));
      const material=new THREE.MeshStandardMaterial({color,map,roughness:1,side:THREE.DoubleSide});
      if(map && unowned.delete(file))material.addEventListener('dispose',()=>map.dispose());
      const mesh=new THREE.Mesh(geometry,material);mesh.receiveShadow=true;mapAdd(mesh);
    }
    for(const [x0,x1,y0,y1,z0,z1] of boxes)COL.push({x0,x1,y0,y1,z0,z1,m:'stone',ray:false});
  }
};
"""
p=Path("src/02yz-italy.js")
p.write_text(p.read_text()+"\n"+js.replace("__BASES__",json.dumps([teams["CT"],teams["T"]])).replace("__CELLAR__",json.dumps(cellar)).replace("__BOUNDS__",json.dumps(bounds)).replace("__KILL__",str(math.floor(lo[1])-3)).replace("__SPLAT__",json.dumps(dict(x0=-hx-2,z0=-hz-2,w=2*hx+4,d=2*hz+4,ppm=4))).replace("__ZONE__",','.join(map(str,[-hx,hx,-hz,hz]))))
patch("src/09a-loading.js","if (id === 'italy' || id === 'csdrone') italyPlaceTeams();","if (id === 'italy' || id === 'csdrone') italyPlaceTeams(); else if (id === 'truong8x') truong8xPlaceTeams();")
patch("src/01-core.js","['italy', 'simoun'].includes(Settings.map)","['italy', 'simoun', 'csdrone', 'truong8x'].includes(Settings.map)")
patch("src/09e-menus.js","MAPS.filter(m=>m.id==='italy'||m.id==='csdrone')","MAPS.filter(m=>m.id==='italy'||m.id==='csdrone'||m.id==='truong8x')")
patch("src/09e-menus.js","title.textContent=m.id==='csdrone'?'CS DRONE':'CS ITALY 1.6'","title.textContent=m.id==='truong8x'?'CS GUNZONE':m.id==='csdrone'?'CS DRONE':'CS ITALY 1.6'")
patch("src/09e-menus.js","(m.id==='csdrone'?'CS DRONE':'CS ITALY')","(m.id==='truong8x'?'CS GUNZONE':m.id==='csdrone'?'CS DRONE':'CS ITALY')")
patch("src/09a-loading.js","function mapUnload() {","function mapUnload() {\n  gunzoneTeamNodes=null;")

# Force the CPU/GPU text overlay off globally without touching dynamic resolution.
p=Path("shell.html")
p.write_text(p.read_text().replace("</style>","#perf{display:none!important}</style>",1))
patch("src/09-game.js","if (Settings.perf) updatePerfHud();","if (false) updatePerfHud();")
patch("src/09zo-perfs.js","PFR.on = !!Settings.perf;","PFR.on = false;")
patch("src/09i-modes.js","function chooseSpawn(e) {","function chooseSpawn(e) {\n  if(CURMAP.id==='truong8x'){const p=truong8xRandomSpawn(e);if(p)return p;}")

# Offset this map's visible panorama while keeping the HDRI lighting orientation.
patch("src/02z-load.js", "P.gain || 1, 0, 0", "P.gain || 1, 0, P.horizonDrop || 0")
patch("src/01-core.js",
      "if (h > -0.01) {\n        vec2 st =",
      "float photoHeight = h + uSkyP.w;\n      if (photoHeight > -0.01) {\n        vec2 st =")
patch("src/01-core.js", "asin(clamp(h, 0.0, 1.0)) * 0.63661977",
      "asin(clamp(photoHeight, 0.0, 1.0)) * 0.63661977")
patch("src/01-core.js", "smoothstep(-0.005, 0.035, h) * (1.0 - uSkyP.z)",
      "smoothstep(-0.005, 0.035, photoHeight) * (1.0 - uSkyP.z)")

print("CS GUNZONE registered in map slot 3.")
