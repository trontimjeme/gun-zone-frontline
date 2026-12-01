const PULSE_MESH = __PULSE_MESH__;
const PULSE_MODEL_SCALE = 0.75;
let pulseParts;

defineGun('pulse_h03', 'rifle', ({ g, info }) => {
  if (!pulseParts) {
    pulseParts = PULSE_MESH.map(([[rgb, metalness, roughness, emission], coordinates, indices]) => {
      const color = new THREE.Color(...rgb);
      const material = new THREE.MeshStandardMaterial({
        color, metalness, roughness, emissive: color, emissiveIntensity: emission > 0 ? 0.85 : 0,
      });
      if (emission > 0) material.userData.pulseEnergy = true;
      const geometry = new THREE.BufferGeometry();
      geometry.setAttribute('position', new THREE.Float32BufferAttribute(coordinates.map((n) => n * PULSE_MODEL_SCALE / 10000), 3));
      geometry.setIndex(indices);
      geometry.computeVertexNormals();
      return [geometry, material];
    });
  }
  for (const [geometry, material] of pulseParts) g.add(new THREE.Mesh(geometry, material));
  info.gripR.set(0, -0.083, 0.068).multiplyScalar(PULSE_MODEL_SCALE);
  info.gripL.set(0, -0.054, -0.285).multiplyScalar(PULSE_MODEL_SCALE);
  info.butt = [0, 0, 0.34 * PULSE_MODEL_SCALE];
  info.muzzle.position.set(0, 0.033, -0.686).multiplyScalar(PULSE_MODEL_SCALE);
  info.sightY = 0.168 * PULSE_MODEL_SCALE;
  info.adsZ = 0.19 * PULSE_MODEL_SCALE;
});

defineGun('pulse_red', 'rifle', ({ g, info }) => {
  const armor = new THREE.MeshStandardMaterial({ color: 0x4f5740, roughness: 0.52, metalness: 0.4 });
  const graphite = new THREE.MeshStandardMaterial({ color: 0x202328, roughness: 0.37, metalness: 0.6 });
  const energy = new THREE.MeshStandardMaterial({ color: 0xff2010, emissive: 0xff1408, emissiveIntensity: 1.1 });
  const box = (material, size, position, tilt = 0) => {
    const mesh = new THREE.Mesh(new THREE.BoxGeometry(...size), material);
    mesh.position.set(...position);
    mesh.rotation.x = tilt;
    g.add(mesh);
  };
  const tube = (material, radius, length, y, z) => {
    const mesh = new THREE.Mesh(new THREE.CylinderGeometry(radius, radius, length, 12), material);
    mesh.rotation.x = Math.PI / 2;
    mesh.position.set(0, y, z);
    g.add(mesh);
  };
  box(armor, [0.105, 0.105, 0.33], [0, 0, -0.08]);
  box(graphite, [0.08, 0.075, 0.26], [0, 0.016, -0.32]);
  box(armor, [0.082, 0.10, 0.20], [0, -0.012, 0.235]);
  box(graphite, [0.087, 0.106, 0.03], [0, -0.012, 0.34]);
  box(graphite, [0.052, 0.11, 0.061], [0, -0.078, 0.06], 0.25);
  box(graphite, [0.065, 0.08, 0.09], [0, -0.077, -0.125]);
  for (const x of [-0.053, 0.053]) {
    box(energy, [0.005, 0.013, 0.20], [x, 0.018, -0.11]);
  }
  tube(graphite, 0.022, 0.17, 0.018, -0.51);
  tube(armor, 0.032, 0.075, 0.018, -0.585);
  tube(energy, 0.019, 0.007, 0.018, -0.626);
  box(graphite, [0.047, 0.045, 0.10], [0, 0.065, -0.035]);
  tube(graphite, 0.032, 0.19, 0.10, -0.04);
  tube(graphite, 0.041, 0.055, 0.10, -0.145);
  tube(graphite, 0.039, 0.048, 0.10, 0.061);
  info.gripR.set(0, -0.067, 0.06);
  info.gripL.set(0, -0.03, -0.27);
  info.butt = [0, 0, 0.35];
  info.muzzle.position.set(0, 0.018, -0.631);
  info.sightY = 0.10;
  info.adsZ = 0.16;
});

const PULSE_BEAM_DURATION = 0.25;
const PULSE_BEAMS = [];
function pulseShotFx(from, to, impact, red = false) {
  const dir = to.clone().sub(from), distance = dir.length();
  if (distance > 0.001) {
    let beam = PULSE_BEAMS.find((b) => !b.mesh.visible);
    if (!beam && PULSE_BEAMS.length < 16) {
      const mesh = new THREE.Mesh(new THREE.CylinderGeometry(1, 1, 1, 8),
        new THREE.MeshBasicMaterial({ color: 0x39ff14, transparent: true, depthWrite: false, toneMapped: false }));
      scene.add(mesh);
      beam = { mesh, time: 0 };
      PULSE_BEAMS.push(beam);
    }
    beam ||= PULSE_BEAMS.reduce((oldest, b) => b.time < oldest.time ? b : oldest);
    beam.time = PULSE_BEAM_DURATION;
    beam.mesh.visible = true;
    beam.mesh.material.opacity = 1;
    beam.mesh.material.color.setHex(red ? 0xff2314 : 0x39ff14);
    beam.mesh.position.copy(from).lerp(to, 0.5);
    beam.mesh.quaternion.setFromUnitVectors(UP, dir.multiplyScalar(1 / distance));
    beam.mesh.scale.set(0.045, distance, 0.045);
  }
  if (!impact) return;
  if (red) {
    explosionFx(to);
    sfxExplosion(to);
    return;
  }
  FX.add.spawn(to.x, to.y, to.z, 0, 0, 0, 0.14, 0.34, 1.06, 0.24, 3.4, 0.78, 1, 0);
  for (let i = 0; i < 18; i++) {
    FX.add.spawn(to.x, to.y, to.z, rand(-6, 6), rand(-4, 6), rand(-6, 6),
      rand(0.15, 0.34), 0.036, 0.008, 0.34, 3.6, 0.88, 0.94, 0, 2, 2);
  }
  flashLight(to, 5, 10, 0.18, 0x39ff14);
}
function pulseUpdateFx(dt) {
  for (const beam of PULSE_BEAMS) {
    if (!beam.mesh.visible) continue;
    beam.time -= dt;
    beam.mesh.visible = beam.time > 0;
    beam.mesh.material.opacity = Math.max(0, beam.time / PULSE_BEAM_DURATION);
  }
}

function pulseSlotSeven() {
  const ent = PL.ent;
  if (MATCH.state !== 'playing' || !ent?.alive || busy() || PL.knifeOut ||
      PL.knifeT > 0 || PILOT.d || MECHA_P.me || KS.mode) return;
  const arms = ent.arms;
  if (arms.switching > 0) return;
  const current = armsW(ent);
  let id = 'pulse_h03';
  if (italyRpg.on) {
    italyGunOff();
  } else if (current.def.id === 'pulse_red') {
    switchWeapon(arms.beforePulse ?? 0);
    return;
  } else if (current.def.id === 'pulse_h03') {
    id = 'pulse_red';
  } else {
    arms.beforePulse = arms.cur;
    if (CURMAP.id === 'italy') {
      italyGunToggle();
      return;
    }
  }
  let slot = arms.slots.findIndex((weapon) => weapon.def.id === id);
  if (slot < 0) {
    const readyAt = arms.pulseReadyAt?.[id] ?? 0;
    slot = arms.slots.push({
      def: weaponDef(id), mag: readyAt > MATCH.time ? 0 : 1,
      reserve: 0, readyAt,
    }) - 1;
  }
  switchWeapon(slot);
}
