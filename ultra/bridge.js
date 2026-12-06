window.azoneUltraMap=async function(){if(typeof MATCH==='undefined'||MATCH.state!=='menu')return null;await mapEnsure('italyreal');if(!MAPL.root||MAPL.state!=='ready')throw Error('Map not ready');MAPL.root.updateMatrixWorld(true);return {root:MAPL.root,THREE,art:MAP_DEFS.italyreal.art};};

/* BLUE 01 local GLB audition. Opt-in only, no combat or network changes. */
if(new URLSearchParams(location.search).has('blue-test')) {
 const launch=()=>{
  const panel=document.createElement('section');panel.style.cssText='position:fixed;z-index:2147483646;top:12px;left:12px;max-width:calc(100vw - 24px);padding:14px;background:#15171aeb;color:#fff;border:1px solid #bc9a54;border-radius:8px;font:14px system-ui;pointer-events:auto';
  panel.innerHTML='<b style="color:#dfb85d">AZONE / BLUE 01 · ITALY REAL</b><p id="azBlueStatus">Chọn GLB test đã tải về.</p><input id="azBlueFile" type="file" accept=".glb"><div id="azBlueClips" style="display:flex;gap:5px;flex-wrap:wrap;margin-top:10px"></div><small>WASD: di chuyển tự do · Chuột: kéo xoay camera · Chỉ test animation, không collision.</small>';
  document.body.appendChild(panel);
  const status=panel.querySelector('#azBlueStatus'),say=x=>status.textContent=x;
  let actor,mixer,clips={},active=null,clipName='Idle',clock=performance.now(),origin,az=0,drag=false,px=0,keys=new Set(),running=false;
  async function load(file){
   const ab=await file.arrayBuffer(),dv=new DataView(ab);
   if(dv.getUint32(0,true)!==0x46546c67)throw Error('GLB không hợp lệ');
   const jl=dv.getUint32(12,true),g=JSON.parse(new TextDecoder().decode(new Uint8Array(ab,20,jl))),off=28+jl;
   const types={5126:Float32Array,5123:Uint16Array,5125:Uint32Array,5121:Uint8Array},sizes={SCALAR:1,VEC2:2,VEC3:3,VEC4:4,MAT4:16};
   const ac=i=>{const a=g.accessors[i],v=g.bufferViews[a.bufferView];return new types[a.componentType](ab,off+(v.byteOffset||0)+(a.byteOffset||0),a.count*sizes[a.type]);};
   const pr=g.meshes[0].primitives[0],a=pr.attributes,geo=new THREE.BufferGeometry();
   for(const [key,name,size] of [['POSITION','position',3],['NORMAL','normal',3],['TEXCOORD_0','uv',2],['JOINTS_0','skinIndex',4],['WEIGHTS_0','skinWeight',4]])geo.setAttribute(name,new THREE.BufferAttribute(ac(a[key]),size));
   geo.setIndex(new THREE.BufferAttribute(ac(pr.indices),1));geo.computeBoundingSphere();
   async function tex(i,color){const img=g.images[g.textures[i].source],v=g.bufferViews[img.bufferView],url=URL.createObjectURL(new Blob([new Uint8Array(ab,off+(v.byteOffset||0),v.byteLength)],{type:img.mimeType}));try{const t=await new THREE.TextureLoader().loadAsync(url);t.flipY=false;t.encoding=color?THREE.sRGBEncoding:THREE.LinearEncoding;t.needsUpdate=true;return t;}finally{URL.revokeObjectURL(url);}}
   const m=g.materials[pr.material],p=m.pbrMetallicRoughness||{},map=await tex(p.baseColorTexture.index,true),normal=await tex(m.normalTexture.index,false),arm=await tex(p.metallicRoughnessTexture.index,false);
   const material=new THREE.MeshStandardMaterial({map,normalMap:normal,roughnessMap:arm,metalnessMap:arm,roughness:1,metalness:1});
   const mesh=new THREE.SkinnedMesh(geo,material);mesh.castShadow=true;mesh.receiveShadow=true;mesh.frustumCulled=false;
   const skin=g.skins[0],bones=new Map();
   for(const i of skin.joints){const n=g.nodes[i],bone=new THREE.Bone();bone.name=n.name;bone.position.fromArray(n.translation||[0,0,0]);if(n.rotation)bone.quaternion.fromArray(n.rotation);bones.set(i,bone);}
   const child=new Set();for(const [i,bone] of bones)for(const c of g.nodes[i].children||[])if(bones.has(c)){bone.add(bones.get(c));child.add(c);}
   for(const [i,bone] of bones)if(!child.has(i))mesh.add(bone);
   mesh.updateMatrixWorld(true);const inv=ac(skin.inverseBindMatrices),sk=new THREE.Skeleton(skin.joints.map(i=>bones.get(i)),skin.joints.map((_,i)=>new THREE.Matrix4().fromArray(inv,i*16)));mesh.bind(sk,new THREE.Matrix4());
   const animations=g.animations.map(x=>new THREE.AnimationClip(x.name,-1,x.channels.map(c=>{const sm=x.samplers[c.sampler],name=g.nodes[c.target.node].name+(c.target.path==='rotation'?'.quaternion':'.position');return c.target.path==='rotation'?new THREE.QuaternionKeyframeTrack(name,ac(sm.input),ac(sm.output)):new THREE.VectorKeyframeTrack(name,ac(sm.input),ac(sm.output));})));
   return {mesh,animations};
  }
  function play(n){if(!clips[n])return;if(active)active.fadeOut(.10);active=mixer.clipAction(clips[n]);active.reset().fadeIn(.10).play();clipName=n;say('ITALY REAL · '+n+' · thử rig, không phải trận đấu');}
  function tick(now){if(!actor)return;const dt=Math.min(.05,(now-clock)/1000);clock=now;let x=(keys.has('d')?1:0)-(keys.has('a')?1:0),z=(keys.has('w')?1:0)-(keys.has('s')?1:0);if(x||z){actor.position.x+=x*dt*1.8;actor.position.z+=z*dt*1.8;actor.rotation.y=Math.atan2(x,z);if(clipName==='Idle')play('Walk');}else if(clipName==='Walk'&&running)play('Idle');running=!!(x||z);mixer.update(dt);camera.position.set(actor.position.x+Math.sin(az)*3.6,actor.position.y+1.9,actor.position.z+Math.cos(az)*3.6);camera.lookAt(actor.position.x,actor.position.y+.95,actor.position.z);requestAnimationFrame(tick);}
  document.addEventListener('keydown',e=>{if(e.target.tagName!=='INPUT')keys.add(e.key.toLowerCase());});document.addEventListener('keyup',e=>keys.delete(e.key.toLowerCase()));window.addEventListener('blur',()=>keys.clear());
  document.addEventListener('pointerdown',e=>{if(e.target.tagName==='CANVAS'){drag=true;px=e.clientX;}});document.addEventListener('pointerup',()=>drag=false);document.addEventListener('pointermove',e=>{if(drag){az+=(px-e.clientX)*.006;px=e.clientX;}});
  panel.querySelector('#azBlueFile').onchange=async e=>{try{if(actor)throw Error('Tải lại trang để đổi model');if(!e.target.files[0])return;say('Nạp map ITALY REAL...');await mapEnsure('italyreal');if(MAPL.state!=='ready')throw Error('Map chưa sẵn sàng');const result=await load(e.target.files[0]);const art=MAP_DEFS.italyreal.art,dir=new THREE.Vector3(...art.look).sub(new THREE.Vector3(...art.cam)).normalize();actor=new THREE.Group();actor.add(result.mesh);origin=new THREE.Vector3(...art.cam).addScaledVector(dir,5);origin.y=0;actor.position.copy(origin);scene.add(actor);mixer=new THREE.AnimationMixer(result.mesh);for(const clip of result.animations)clips[clip.name]=clip;
   for(const e of entities)if(e.model)e.model.root.visible=false;VM.root.visible=false;MATCH.state='capture';document.querySelectorAll('body > *:not(canvas)').forEach(e=>{if(e!==panel)e.style.display='none';});camera.fov=58;camera.updateProjectionMatrix();
   const wrap=panel.querySelector('#azBlueClips');for(const name of Object.keys(clips)){const button=document.createElement('button');button.textContent=name;button.style.cssText='padding:8px;background:#292b2e;color:white;border:1px solid #8d784b;border-radius:4px';button.onclick=()=>play(name);wrap.appendChild(button);}play('Idle');clock=performance.now();requestAnimationFrame(tick);
  }catch(err){say('Lỗi: '+err.message);console.error(err);}};
 };
 const ready=setInterval(()=>{if(typeof MATCH!=='undefined'&&MATCH.state==='menu'){clearInterval(ready);launch();}},500);
}
