"""Build the camera catalogue from the same patched Gun Zone source tree."""
from pathlib import Path
import sys, shutil, re
out = Path(sys.argv[1])
out.mkdir(exist_ok=True, parents=True)
for f in ['LICENSE','NOTICE.md','assets/vendor/three-r147.js',Path(__file__).with_name('index.html')]:
    shutil.copy(f,out)
src=Path('src')
def read(name):
    return (src/(name+'.js')).read_text()
w=read('06-weapons')
parts=['''(function(){
const TAU=2*Math.PI,hyp3=Math.hypot;
const SHELL_RED=new THREE.MeshStandardMaterial({color:0x9c2a1c,roughness:0.5});
function underGrip({info},shape,frame){info.gripDef.L.push(shape);if(frame){info.gripL.set(...shape.c);info.lFrame=frame}}
const hyp=Math.hypot,_t=s=>s,V3=THREE.Vector3, clamp=THREE.MathUtils.clamp, lerp=THREE.MathUtils.lerp,
hasKey=(o,k)=>Object.prototype.hasOwnProperty.call(o,k);
function camoMaterials(){return gunMaterials()}
function attachAll(){}
''',w.split('const WORLD_GUN_GEO')[0].replace('return kind ? gunWear(t, kind) : t;', 'return t;'),
re.search(r'const VM_HIP = .*?\n};',w,re.S)[0],
read('06c-models').split('function buildGrenadeModel')[0],
read('06i-armes').split('const NADE_COUNT')[0]]
for file in sorted(src.glob('06*.js')):
    code=file.read_text()
    if file.name.startswith('06j') or 'defineGun(' in code:
        print(file.name,flush=True)
        parts.append(code.split('const PULSE_BEAM_DURATION')[0])
parts.append('window.armory={WEAPONS,buildGunModel,VM_HIP};})();')
(out/'guns.js').write_text('\n'.join(parts))
