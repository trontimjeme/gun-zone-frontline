import {NullGraph,Camera,SourceTexture} from './src/core/index.ts';
import {StandardLayout} from './src/extras/geometry/index.ts';
import {StandardPBRMaterial,buildPBRShader} from './src/extras/materials/index.ts';
const c=document.querySelector('canvas'),s=document.querySelector('#status'),f=document.querySelector('iframe');
const say=x=>s.textContent=x;
async function run(){
 c.width=Math.min(innerWidth*devicePixelRatio,1920);c.height=c.width*innerHeight/innerWidth;
 const E=new NullGraph(),r=await E.init(c);if(!r.success)throw Error(r.error);
 E.device.addEventListener('uncapturederror',e=>say(e.error.message));
 say('Đang nạp map ITALY REAL...');
 let data;
 for(let i=0;i<240;i++){if(f.contentWindow.azoneUltraMap){data=await f.contentWindow.azoneUltraMap();if(data)break;}await new Promise(r=>setTimeout(r,500));}
 if(!data)throw Error('Map nguồn không sẵn sàng');
 const {root,THREE:T,art}=data, groups=new Map(),p=new T.Vector3(),n=new T.Vector3(),M=new T.Matrix4(),I=new T.Matrix4(),N=new T.Matrix3();
 let tris=0;
 root.traverse(o=>{
 if(!o.isMesh||!o.visible||!o.geometry||o.isSkinnedMesh)return;
 const g=o.geometry,a=g.attributes.position,b=g.attributes.normal,u=g.attributes.uv;
 if(!a||!b)return;
 const mats=Array.isArray(o.material)?o.material:[o.material];
 for(let j=0;j<(o.isInstancedMesh?o.count:1);j++){
 M.copy(o.matrixWorld);if(o.isInstancedMesh){o.getMatrixAt(j,I);M.multiply(I);}N.getNormalMatrix(M);const flip=M.determinant()<0;
 for(const gr of g.groups.length?g.groups:[{start:0,count:g.index?g.index.count:a.count,materialIndex:0}]){
 const m=mats[gr.materialIndex||0];if(!m||m.visible===false||m.transparent&&m.opacity<.35)continue;
 let z=groups.get(m.uuid);if(!z){z={m,v:[],ix:[]};groups.set(m.uuid,z);}
 const tex=m.map;if(tex&&tex.matrixAutoUpdate)tex.updateMatrix();const tm=tex&&tex.matrix&&tex.matrix.elements;
 for(let k=gr.start;k+2<Math.min(gr.start+gr.count,g.index?g.index.count:a.count);k+=3){
 const start=z.v.length/8;
 for(let h=0;h<3;h++){const q=g.index?g.index.getX(k+h):k+h;p.fromBufferAttribute(a,q).applyMatrix4(M);n.fromBufferAttribute(b,q).applyMatrix3(N).normalize();let x=u?u.getX(q):p.x*.2,y=u?u.getY(q):p.z*.2;if(tm){const t=x;x=tm[0]*t+tm[3]*y+tm[6];y=tm[1]*t+tm[4]*y+tm[7];}z.v.push(p.x,p.y,p.z,n.x,n.y,n.z,x,y);}
 z.ix.push(start,start+(flip?2:1),start+(flip?1:2));tris++;
 }
 }}
 });
 if(!tris)throw Error('Không có hình học');
 const pass=E.createPass({name:'Italy',isMainScreenPass:true,clearValue:{r:.4,g:.5,b:.62,a:1}}),shader=buildPBRShader({useSkinning:false}),hold=[],cache=new Map();let mapped=0;
 function tex(t,sRGB){if(!t?.image)return;let key=t.uuid+sRGB;if(cache.has(key))return cache.get(key);try{const q=new SourceTexture(E.device,t.image,{sRGB,flipY:!!t.flipY,premultipliedAlpha:false});hold.push(q);cache.set(key,q.view);return q.view;}catch(e){console.warn(e);cache.set(key,undefined);}}
 for(const z of groups.values()){
 if(!z.ix.length)continue;const m=z.m,col=m.color||{r:1,g:1,b:1},albedo=tex(m.map,true),normal=tex(m.normalMap,false);if(albedo)mapped++;
 const mat=new StandardPBRMaterial(E,{albedoMap:albedo,normalMap:normal,baseColor:[col.r,col.g,col.b,1],metallicMultiplier:m.metalness||0,roughnessMultiplier:m.roughness??.85});
 const batch=E.createBatch(pass,{shaderCode:shader,strideFloats:14,maxInstances:1,vertexLayouts:StandardLayout.getWebGPUDescriptor(),depthWriteEnabled:true,cullMode:'none'});
 mat.applyToBatch(batch);const vb=E.bufferManager.createVertexBuffer(new Float32Array(z.v)),ib=E.bufferManager.createIndexBuffer(new Uint32Array(z.ix));
 E.setBatchGeometry(batch,vb,ib,z.ix.length,'uint32');const d=new Float32Array(14);d[7]=1;d.fill(1,8);E.updateBatchData(batch,d,1);hold.push(mat,vb,ib);z.v=[];z.ix=[];
 }
 await E.device.queue.onSubmittedWorkDone();f.remove();
 const cam=new Camera(art.fov||58,c.width/c.height,.1,350);let P=[...art.cam],yaw,pitch;function reset(){P=[...art.cam];let x=art.look[0]-P[0],y=art.look[1]-P[1],z=art.look[2]-P[2];yaw=Math.atan2(x,z);pitch=Math.atan2(y,Math.hypot(x,z));}reset();
 document.querySelector('#reset').onclick=reset;
 const keys=new Set();onkeydown=e=>keys.add(e.key.toLowerCase());onkeyup=e=>keys.delete(e.key.toLowerCase());onblur=()=>keys.clear();let drag=false,X,Y;c.onpointerdown=e=>{drag=true;X=e.clientX;Y=e.clientY;c.setPointerCapture(e.pointerId);};c.onpointerup=c.onpointercancel=()=>drag=false;c.onpointermove=e=>{if(!drag)return;yaw-=(e.clientX-X)*.004;pitch=Math.max(-1.4,Math.min(1.4,pitch-(e.clientY-Y)*.004));X=e.clientX;Y=e.clientY;};
 for(const [id,k] of [['forward','w'],['back','s']]){let b=document.getElementById(id);b.onpointerdown=e=>{b.setPointerCapture(e.pointerId);keys.add(k);};b.onpointerup=b.onpointercancel=()=>keys.delete(k);}
 let prev=performance.now(),fcount=0,elapsed=0;const seq=[pass];function tick(t){let dt=Math.min(.05,(t-prev)/1000);prev=t;let x=Math.sin(yaw),z=Math.cos(yaw),d=dt*7;for(const k of keys){if(k==='w'||k==='s'){let a=k==='w'?1:-1;P[0]+=x*d*a;P[2]+=z*d*a;}if(k==='a'||k==='d'){let a=k==='a'?1:-1;P[0]+=z*d*a;P[2]-=x*d*a;}}cam.updateView(P,[P[0]+x*Math.cos(pitch),P[1]+Math.sin(pitch),P[2]+z*Math.cos(pitch)]);E.updateCamera(cam);E.render(seq);elapsed+=dt;fcount++;if(elapsed>.7){say('NullGraph · '+Math.round(fcount/elapsed)+' FPS · '+tris.toLocaleString()+' triangles · '+mapped+' textured materials');elapsed=0;fcount=0;}requestAnimationFrame(tick);}requestAnimationFrame(tick);
}
run().catch(e=>{console.error(e);say('Lỗi: '+e.message);});