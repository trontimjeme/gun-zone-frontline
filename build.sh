#!/bin/sh
set -eu
root=$(pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
revision=31ca050d8ce59f4885c01a3237f68cdf186c9b60
if [ -f upstream/build.py ]; then
  cp -R upstream/. "$work/"
else
  curl -fsSL "https://codeload.github.com/BenDBSS/Riposte-Frontline-Source/tar.gz/$revision" | tar -xz --strip-components=1 -C "$work"
fi
cp azone-logo.png "$work/"
cd "$work"
if ! python3 -c 'import PIL' 2>/dev/null; then
  python3 -m pip install --target "$work/vendor" Pillow==11.3.0
  export PYTHONPATH="$work/vendor"
fi
python3 "$root/brand.py"
python3 "$root/localize.py"
python3 "$root/hide_equipment_tutorial.py"
python3 "$root/italy_real.py"
python3 "$root/cs_italy_style.py"
python3 "$root/pulse_h03.py"
python3 "$root/camera/extract.py" "$root/dist/camera"
npm pack --silent --ignore-scripts peerjs@1.5.5 >peer-archive
tar -xzf "$(cat peer-archive)" package/dist/peerjs.min.js package/LICENSE
cp package/dist/peerjs.min.js "$root/dist/camera/peerjs.min.js"
cp package/LICENSE "$root/dist/camera/PeerJS-LICENSE.txt"
npm pack --silent --ignore-scripts @mediapipe/selfie_segmentation@0.1.1675465747 >vision-archive
mkdir -p "$root/dist/camera/vision"
tar -xzf "$(cat vision-archive)" --strip-components=1 -C "$root/dist/camera/vision"
if [ "${VERCEL_GIT_COMMIT_REF:-}" = "feat/gunzone-camera" ]; then
  cp -R "$root/dist/camera/." "$root/dist/"
  # One-off camera preview smoke test
  cd "$root/dist"
  python3 -m http.server 8137 --bind 127.0.0.1 >/dev/null 2>&1 &
  pid=$!
  cd "$work"
  mkdir check && cd check
  npm install --ignore-scripts --no-audit --no-fund @sparticuz/chromium@131.0.1 playwright-core@1.49.1
  node -e "process.stdout.write(require('zlib').brotliDecompressSync(require('fs').readFileSync('node_modules/@sparticuz/chromium/bin/al2023.tar.br')))" | tar -xf - -C /tmp
  export LD_LIBRARY_PATH="/tmp/al2023/lib:/tmp/lib:${LD_LIBRARY_PATH:-}"
  node <<'JS'
const chromium=require('@sparticuz/chromium'),pw=require('playwright-core');
(async()=>{
const b=await pw.chromium.launch({executablePath:await chromium.executablePath(),args:[...chromium.args,'--use-fake-device-for-media-stream','--use-fake-ui-for-media-stream','--enable-unsafe-swiftshader']})
const t=await b.newPage()
t.on('pageerror',e=>console.log('TEST ERR',e.message))
t.on('console',e=>{if(e.type()==='error')console.log('TEST CONSOLE',e.text().slice(0,150))})
await t.goto('http://127.0.0.1:8137/')
console.log('TEST READY',await t.title())
console.log('TEST VISION',await t.evaluate(async()=>{
  setup()
  match={phase:'wait'}
  video.srcObject=await navigator.mediaDevices.getUserMedia({video:true})
  await video.play()
  await prepareVision(match)
  await inspectFrame(match,true)
  const result=[match.processed,match.contact]
  await match.net.close()
  return result
}))
await b.close()
})().catch(e=>{console.error('TEST ERROR',e);process.exit(1)})
JS
  kill "$pid"
  exit 0
fi
python3 "$root/truong8x.py"
curl -fsSL --retry 3 https://texas-eta.vercel.app/audio/theme.mp3 -o dist/menu-theme.mp3
echo '218b40825e8f5a56ed2a65558cd958b2378b45fdf1fa8fa2d5e90082fa207f5b  dist/menu-theme.mp3' | sha256sum -c -
python3 "$root/restore_native_mobile.py"
python3 build.py
cp dist/riposte-frontline.html dist/index.html
python3 "$root/restore_native_mobile.py"
cp LICENSE NOTICE.md assets/sfx/credits.json dist/
mkdir -p "$root/dist"
cp -R dist/. "$root/dist/"

mkdir -p "$root/dist/camera"
cp "$root/camera/index.html" "$root/dist/camera/index.html"
