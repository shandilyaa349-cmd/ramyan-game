import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const SAVE_KEY = 'ramayana_panchavati_save_v1';

// Real glTF Y-up coordinates extracted from Panchavati_VerticalSlice.glb
const WORLD_POINTS = {
  ramaStart: new THREE.Vector3(-2.6, 2.4, 24.5),
  lakshmanaStart: new THREE.Vector3(3.4, 2.4, 24.0),
  hermitage: new THREE.Vector3(0, 2.36, 17.5),
  shrineGate: new THREE.Vector3(35, 2.79, 1),
  shrine: new THREE.Vector3(44, 2.68, -6),
  clearingGate: new THREE.Vector3(29.5, 0.47, -42),
  clearingCenter: new THREE.Vector3(20.5, -2.2, -62.5),
  altarGate: new THREE.Vector3(-12, 3.54, -82),
  altar: new THREE.Vector3(-20, 3.48, -88),
  waterfall: new THREE.Vector3(10.67, 2, -110),
};

const state = {
  mode: 'loading', // loading | menu | cinematic | playing | paused | complete
  lang: 'en',
  graphics: 'medium',
  sensitivity: 1.0,
  hudScale: 1.0,
  audioEnabled: true,
  reducedMotion: false,
  locales: {},
  // Player
  hp: 100,
  maxHp: 100,
  stamina: 100,
  maxStamina: 100,
  arrows: 24,
  herbs: 3,
  vy: 0,
  grounded: true,
  dodgeTimer: 0,
  dodgeDir: new THREE.Vector3(),
  attackCooldown: 0,
  guarding: false,
  guardTimer: 0,
  aiming: false,
  yaw: 0, // camera orbit angle (radians)
  pitch: 0.34,
  hurtFlash: 0,
  invulnTimer: 0,
  // Quest progression
  mainStep: 0, // 0: reach hermitage/talk, 1: reach clearing, 2: defeat raiders, 3: light altar, 4: done
  sideLitCount: 0,
  shrineDiyasLit: [false, false, false, false],
  altarLit: false,
  defeatedCount: 0,
  checkpoint: WORLD_POINTS.ramaStart.clone(),
  dialogueTimer: 0,
  toastTimer: 0,
  cinemaTime: 0,
  cinemaCaptionIdx: -1,
  shake: 0,
  playTime: 0,
  savedExists: false,
};

// DOM references
const el = (id) => document.getElementById(id);
const canvas = el('game-canvas');
const minimapCanvas = el('minimap');
const minimapCtx = minimapCanvas.getContext('2d');

// Audio (Web Audio API synthesis — zero external files)
let audioCtx = null;
function ensureAudio() {
  if (!state.audioEnabled) return null;
  if (!audioCtx) {
    const AC = window.AudioContext || window.webkitAudioContext;
    if (AC) audioCtx = new AC();
  }
  if (audioCtx && audioCtx.state === 'suspended') audioCtx.resume().catch(() => {});
  return audioCtx;
}
function playTone(freq, endFreq, dur, type = 'triangle', gainVal = 0.08) {
  const ctx = ensureAudio();
  if (!ctx) return;
  const now = ctx.currentTime;
  const osc = ctx.createOscillator();
  const g = ctx.createGain();
  osc.type = type;
  osc.frequency.setValueAtTime(freq, now);
  osc.frequency.exponentialRampToValueAtTime(Math.max(30, endFreq), now + dur);
  g.gain.setValueAtTime(gainVal, now);
  g.gain.exponentialRampToValueAtTime(0.0001, now + dur);
  osc.connect(g);
  g.connect(ctx.destination);
  osc.start(now);
  osc.stop(now + dur + 0.02);
}
const sfx = {
  swing: () => playTone(320, 120, 0.12, 'sawtooth', 0.04),
  hit: () => playTone(160, 58, 0.14, 'square', 0.08),
  bow: () => playTone(440, 190, 0.16, 'triangle', 0.07),
  parry: () => { playTone(880, 1320, 0.25, 'sine', 0.09); playTone(1320, 1760, 0.35, 'triangle', 0.05); },
  diya: () => { playTone(523, 784, 0.35, 'sine', 0.08); setTimeout(() => playTone(659, 1046, 0.45, 'sine', 0.07), 90); },
  heal: () => playTone(392, 587, 0.3, 'sine', 0.06),
  jump: () => playTone(180, 310, 0.12, 'sine', 0.04),
  quest: () => { [523, 659, 784, 1046].forEach((f, i) => setTimeout(() => playTone(f, f * 1.01, 0.45, 'sine', 0.07), i * 110)); },
};

// Localization helpers
function t(key, fallback = '') {
  const dict = state.locales[state.lang]?.strings || state.locales.en?.strings || {};
  return dict[key] || state.locales.en?.strings?.[key] || fallback || key;
}
function applyLocaleUI() {
  document.querySelectorAll('[data-loc]').forEach((node) => {
    node.textContent = t(node.dataset.loc, node.textContent);
  });
  document.querySelectorAll('.pill[data-lang]').forEach((btn) => {
    btn.classList.toggle('selected', btn.dataset.lang === state.lang);
  });
  document.documentElement.lang = state.lang === 'hi_devanagari' ? 'hi' : 'en';
  updateQuestBanner();
}
async function loadLocales() {
  for (const code of ['en', 'hi_roman', 'hi_devanagari']) {
    const res = await fetch(`./assets/loc/${code}.json`);
    if (res.ok) state.locales[code] = await res.json();
  }
  applyLocaleUI();
}

function showDialogue(speakerKey, textKey, secs = 5.0) {
  el('dialogue-speaker').textContent = t(speakerKey);
  el('dialogue-text').textContent = t(textKey);
  el('dialogue-box').classList.remove('hidden');
  state.dialogueTimer = secs;
}
function showToast(msg, secs = 2.6) {
  const node = el('toast');
  node.textContent = msg;
  node.classList.remove('hidden');
  state.toastTimer = secs;
}

// Save / Load (offline localStorage)
function saveGame(showMsg = false) {
  try {
    const payload = {
      v: 1,
      lang: state.lang,
      graphics: state.graphics,
      sensitivity: state.sensitivity,
      hudScale: state.hudScale,
      audioEnabled: state.audioEnabled,
      reducedMotion: state.reducedMotion,
      mainStep: state.mainStep,
      shrineDiyasLit: state.shrineDiyasLit,
      altarLit: state.altarLit,
      hp: Math.round(state.hp),
      arrows: state.arrows,
      herbs: state.herbs,
      checkpoint: [state.checkpoint.x, state.checkpoint.y, state.checkpoint.z],
    };
    localStorage.setItem(SAVE_KEY, JSON.stringify(payload));
    state.savedExists = true;
    if (showMsg) showToast(t('ui.common.saved', 'Progress Saved'));
  } catch (_e) {}
}
function loadSaveMeta() {
  try {
    const raw = localStorage.getItem(SAVE_KEY);
    if (!raw) return false;
    const d = JSON.parse(raw);
    if (d && d.v === 1) {
      state.lang = d.lang || state.lang;
      state.graphics = d.graphics || 'medium';
      state.sensitivity = d.sensitivity || 1.0;
      state.hudScale = d.hudScale || 1.0;
      state.audioEnabled = d.audioEnabled !== false;
      state.reducedMotion = Boolean(d.reducedMotion);
      state.savedExists = true;
      return d;
    }
  } catch (_e) {}
  return false;
}

// Three.js Scene Setup
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.12;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;

const scene = new THREE.Scene();
scene.background = new THREE.Color('#f0c892');
scene.fog = new THREE.FogExp2('#e4be8b', 0.0056);

const camera = new THREE.PerspectiveCamera(58, window.innerWidth / window.innerHeight, 0.25, 620);
camera.position.set(14, 16, 48);

function applyGraphicsProfile(profile) {
  state.graphics = profile;
  const dpr = window.devicePixelRatio || 1;
  if (profile === 'low') {
    renderer.setPixelRatio(Math.min(dpr, 1.0));
    renderer.shadowMap.enabled = false;
    scene.fog.density = 0.0068;
  } else if (profile === 'high') {
    renderer.setPixelRatio(Math.min(dpr, 2.0));
    renderer.shadowMap.enabled = true;
    sun.shadow.mapSize.set(2048, 2048);
    scene.fog.density = 0.0048;
  } else {
    renderer.setPixelRatio(Math.min(dpr, 1.4));
    renderer.shadowMap.enabled = true;
    sun.shadow.mapSize.set(1024, 1024);
    scene.fog.density = 0.0056;
  }
  renderer.setSize(window.innerWidth, window.innerHeight, false);
}

// Golden-hour sky dome shader
const skyGeo = new THREE.SphereGeometry(480, 24, 16);
const skyMat = new THREE.ShaderMaterial({
  side: THREE.BackSide,
  depthWrite: false,
  uniforms: {
    topColor: { value: new THREE.Color('#5f87b4') },
    midColor: { value: new THREE.Color('#d9b07e') },
    horizonColor: { value: new THREE.Color('#f8ce8a') },
  },
  vertexShader: `
    varying vec3 vWorldPos;
    void main() {
      vec4 wp = modelMatrix * vec4(position, 1.0);
      vWorldPos = wp.xyz;
      gl_Position = projectionMatrix * viewMatrix * wp;
    }
  `,
  fragmentShader: `
    uniform vec3 topColor;
    uniform vec3 midColor;
    uniform vec3 horizonColor;
    varying vec3 vWorldPos;
    void main() {
      float h = clamp(normalize(vWorldPos).y, 0.0, 1.0);
      vec3 col = mix(horizonColor, midColor, smoothstep(0.0, 0.24, h));
      col = mix(col, topColor, smoothstep(0.24, 0.85, h));
      gl_FragColor = vec4(col, 1.0);
    }
  `,
});
scene.add(new THREE.Mesh(skyGeo, skyMat));

// Golden-hour lights
const hemi = new THREE.HemisphereLight('#c8def5', '#6b5336', 0.9);
scene.add(hemi);

const sun = new THREE.DirectionalLight('#ffd79c', 2.4);
sun.position.set(85, 62, 55);
sun.castShadow = true;
sun.shadow.camera.near = 10;
sun.shadow.camera.far = 260;
const sBound = 95;
sun.shadow.camera.left = -sBound;
sun.shadow.camera.right = sBound;
sun.shadow.camera.top = sBound;
sun.shadow.camera.bottom = -sBound;
sun.shadow.bias = -0.0005;
scene.add(sun);

const rimLight = new THREE.DirectionalLight('#8eb8e0', 0.65);
rimLight.position.set(-70, 35, -90);
scene.add(rimLight);

// Floating golden pollen/dust particles
const pCount = 260;
const pPos = new Float32Array(pCount * 3);
for (let i = 0; i < pCount; i++) {
  pPos[i * 3] = (Math.random() - 0.5) * 140;
  pPos[i * 3 + 1] = Math.random() * 14 - 2;
  pPos[i * 3 + 2] = (Math.random() - 0.5) * 160 - 20;
}
const pGeo = new THREE.BufferGeometry();
pGeo.setAttribute('position', new THREE.BufferAttribute(pPos, 3));
const pMat = new THREE.PointsMaterial({ color: '#ffe5a3', size: 0.35, transparent: true, opacity: 0.65, depthWrite: false });
const pollen = new THREE.Points(pGeo, pMat);
scene.add(pollen);

// Beacon Ring (guides player toward active quest target)
const beaconGroup = new THREE.Group();
const beaconRing = new THREE.Mesh(
  new THREE.RingGeometry(1.1, 1.45, 32),
  new THREE.MeshBasicMaterial({ color: '#ffcf6e', side: THREE.DoubleSide, transparent: true, opacity: 0.85 })
);
beaconRing.rotation.x = -Math.PI / 2;
beaconRing.position.y = 0.2;
const beaconBeam = new THREE.Mesh(
  new THREE.CylinderGeometry(0.12, 0.8, 12, 16, 1, true),
  new THREE.MeshBasicMaterial({ color: '#ffcf6e', side: THREE.DoubleSide, transparent: true, opacity: 0.16, depthWrite: false })
);
beaconBeam.position.y = 6.2;
beaconGroup.add(beaconRing, beaconBeam);
scene.add(beaconGroup);

// Slash Arc VFX
const slashArc = new THREE.Mesh(
  new THREE.TorusGeometry(1.65, 0.09, 6, 20, Math.PI * 1.15),
  new THREE.MeshBasicMaterial({ color: '#ffe49e', transparent: true, opacity: 0 })
);
slashArc.rotation.x = Math.PI / 2;
scene.add(slashArc);
let slashTimer = 0;

// Guard Lotus Aura
const guardAura = new THREE.Mesh(
  new THREE.RingGeometry(1.05, 1.32, 24),
  new THREE.MeshBasicMaterial({ color: '#ffd98a', side: THREE.DoubleSide, transparent: true, opacity: 0 })
);
guardAura.rotation.x = -Math.PI / 2;
scene.add(guardAura);

// Scene objects filled from GLB
let groundMeshes = [];
let ramaObj = null;
let lakshmanaObj = null;
let riverMesh = null;
let arrowTemplate = null;
let enemies = [];
let shrineDiyaLights = [];
let altarDiyaLights = [];
let projectiles = [];
const swayingTrees = [];
const downRay = new THREE.Raycaster();
const downDir = new THREE.Vector3(0, -1, 0);

function getGroundY(x, z, fallbackY = 0) {
  if (!groundMeshes.length) return fallbackY;
  downRay.set(new THREE.Vector3(x, 60, z), downDir);
  const hits = downRay.intersectObjects(groundMeshes, false);
  if (hits.length) return hits[0].point.y;
  return fallbackY;
}

function addDiyaLight(parentPos, color = '#ffaa44', intensity = 4.5, dist = 10) {
  const pl = new THREE.PointLight(color, intensity, dist, 1.5);
  pl.position.copy(parentPos);
  pl.position.y += 0.55;
  scene.add(pl);
  const flame = new THREE.Mesh(
    new THREE.SphereGeometry(0.11, 8, 8),
    new THREE.MeshBasicMaterial({ color: '#ffd573' })
  );
  flame.position.copy(pl.position);
  flame.position.y -= 0.15;
  scene.add(flame);
  return { light: pl, flame, baseIntensity: intensity, lit: false };
}

function buildEnemyRecord(obj, id, nameKey, maxHp, speed, range, damage, windup) {
  return {
    id, nameKey, obj,
    home: obj.position.clone(),
    hp: maxHp, maxHp,
    speed, range, damage, windup,
    state: 'idle', // idle | chase | windup | recover | dead
    timer: 0,
    attackCd: 0.6 + Math.random() * 0.8,
    hitFlash: 0,
    hpBarBg: null,
  };
}

function loadAssets() {
  return new Promise((resolve, reject) => {
    const loader = new GLTFLoader();
    loader.load(
      './assets/SM_Prop_Arrow.glb',
      (gltf) => { arrowTemplate = gltf.scene; },
      undefined,
      () => {}
    );
    loader.load(
      './assets/Panchavati_VerticalSlice.glb',
      (gltf) => {
        const root = gltf.scene;
        scene.add(root);
        root.traverse((obj) => {
          const n = obj.name || '';
          if (obj.isMesh) {
            obj.castShadow = !n.includes('Terrain') && !n.includes('Water') && !n.includes('Path');
            obj.receiveShadow = true;
            if (obj.material) {
              const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
              mats.forEach((m) => {
                if (m.name?.includes('Leaf') || m.name?.includes('Foliage') || m.name?.includes('Reed')) {
                  m.alphaTest = 0.35;
                  m.side = THREE.DoubleSide;
                }
                if (m.map) m.map.colorSpace = THREE.SRGBColorSpace;
              });
            }
          }
          if (n === 'SM_Terrain_Panchavati' || n === 'SM_Bridge_Godavari' || n === 'SM_Path_StoneSlabs') {
            obj.traverse((c) => { if (c.isMesh) groundMeshes.push(c); });
          }
          if (n === 'SM_Water_Godavari') {
            riverMesh = obj;
            obj.traverse((c) => {
              if (c.isMesh && c.material) {
                c.material = new THREE.MeshStandardMaterial({
                  color: '#2c6f69',
                  roughness: 0.42,
                  metalness: 0.16,
                  transparent: true,
                  opacity: 0.90,
                });
              }
            });
          }
          if (n.startsWith('Tree_')) swayingTrees.push({ obj, phase: Math.random() * Math.PI * 2 });
          if (n === 'Char_Rama_Hero') ramaObj = obj;
          if (n === 'Char_Lakshmana_NPC') lakshmanaObj = obj;
          if (n === 'Char_Enemy_Scout_01') enemies.push(buildEnemyRecord(obj, 'scout', 'char.enemy_scout', 60, 4.4, 2.5, 10, 0.72));
          if (n === 'Char_Enemy_Brute_01') enemies.push(buildEnemyRecord(obj, 'brute', 'char.enemy_brute', 120, 3.1, 3.1, 20, 1.05));
          if (n === 'Char_Enemy_Archer_01') enemies.push(buildEnemyRecord(obj, 'archer', 'char.enemy_archer', 55, 3.2, 22, 11, 0.95));
          if (n.startsWith('Shrine_Exploration_Diya_')) {
            const p = new THREE.Vector3();
            obj.getWorldPosition(p);
            const d = addDiyaLight(p, '#ffaa44', 0, 12);
            d.flame.visible = false;
            shrineDiyaLights.push(d);
          }
          if (n.startsWith('Altar_QuestCompletion_Diya_')) {
            const p = new THREE.Vector3();
            obj.getWorldPosition(p);
            const d = addDiyaLight(p, '#ffbe55', 0, 14);
            d.flame.visible = false;
            altarDiyaLights.push(d);
          }
        });

        // Camp diyas always warm-lit
        addDiyaLight(new THREE.Vector3(-1.4, 2.6, 20.6), '#ffae4d', 6, 12).lit = true;
        addDiyaLight(new THREE.Vector3(1.6, 2.6, 20.6), '#ffae4d', 6, 12).lit = true;
        addDiyaLight(WORLD_POINTS.hermitage.clone().add(new THREE.Vector3(0, 1.2, 2.5)), '#ffaa44', 4.5, 14).lit = true;

        // Ground Rama & Lakshmana properly
        if (ramaObj) {
          ramaObj.position.copy(WORLD_POINTS.ramaStart);
          ramaObj.position.y = getGroundY(ramaObj.position.x, ramaObj.position.z, ramaObj.position.y);
          state.checkpoint.copy(ramaObj.position);
        }
        if (lakshmanaObj) {
          lakshmanaObj.position.copy(WORLD_POINTS.lakshmanaStart);
          lakshmanaObj.position.y = getGroundY(lakshmanaObj.position.x, lakshmanaObj.position.z, lakshmanaObj.position.y);
        }
        enemies.forEach((e) => {
          e.obj.position.y = getGroundY(e.obj.position.x, e.obj.position.z, e.obj.position.y);
          e.home.copy(e.obj.position);
        });

        el('load-bar').style.width = '100%';
        resolve();
      },
      (xhr) => {
        if (xhr.total) {
          const pct = Math.min(96, Math.round((xhr.loaded / xhr.total) * 100));
          el('load-bar').style.width = `${pct}%`;
          el('load-status').textContent = `${t('ui.common.loading', 'Entering Panchavati...')} (${pct}%)`;
        }
      },
      reject
    );
  });
}

// Projectiles (arrows from Rama, Lakshmana, or Archer)
function spawnArrow(origin, dir, fromPlayer, damage) {
  let mesh;
  if (arrowTemplate) {
    mesh = arrowTemplate.clone(true);
    mesh.scale.setScalar(1.3);
  } else {
    mesh = new THREE.Mesh(
      new THREE.CylinderGeometry(0.03, 0.03, 1.1, 6),
      new THREE.MeshBasicMaterial({ color: fromPlayer ? '#ffe28f' : '#ff6f52' })
    );
    mesh.rotation.x = Math.PI / 2;
  }
  const wrap = new THREE.Group();
  wrap.position.copy(origin);
  wrap.add(mesh);
  wrap.lookAt(origin.clone().add(dir));
  scene.add(wrap);
  const vel = dir.clone().normalize().multiplyScalar(fromPlayer ? 42 : 21);
  projectiles.push({ mesh: wrap, vel, fromPlayer, damage, life: 3.0 });
}

function getTargetWaypoint() {
  if (state.mainStep === 0 && lakshmanaObj) return lakshmanaObj.position;
  if (state.mainStep === 1) return WORLD_POINTS.clearingGate;
  if (state.mainStep === 2) {
    const alive = enemies.find((e) => e.state !== 'dead');
    return alive ? alive.obj.position : WORLD_POINTS.altar;
  }
  if (state.mainStep === 3) return WORLD_POINTS.altar;
  if (state.sideLitCount < 4) return WORLD_POINTS.shrine;
  return null;
}

function updateQuestBanner() {
  let key = 'quest.main.obj_02_speak_lakshmana';
  if (state.mainStep === 1) key = 'quest.main.obj_03_inspect_marker';
  else if (state.mainStep === 2) key = 'quest.main.obj_04_defeat_raiders';
  else if (state.mainStep === 3) key = 'quest.main.obj_05_restore_altar';
  else if (state.mainStep >= 4) key = 'quest.main.completed';
  el('quest-objective-text').textContent = t(key);
  const wp = getTargetWaypoint();
  if (wp && ramaObj) {
    const dist = Math.round(ramaObj.position.distanceTo(wp));
    el('quest-dist').textContent = `${dist}m${state.mainStep === 2 ? ` • ${enemies.filter((e) => e.state !== 'dead').length}/3` : ''}`;
  } else {
    el('quest-dist').textContent = '';
  }
}

function updateHUDNumbers() {
  el('hp-fill').style.width = `${Math.max(0, (state.hp / state.maxHp) * 100)}%`;
  el('stamina-fill').style.width = `${Math.max(0, (state.stamina / state.maxStamina) * 100)}%`;
  el('arrow-count').textContent = String(state.arrows);
  el('herb-count').textContent = String(state.herbs);
}

// Actions
function doJump() {
  if (state.mode !== 'playing' || !state.grounded) return;
  state.vy = 8.4;
  state.grounded = false;
  sfx.jump();
}

function doDodge() {
  if (state.mode !== 'playing' || state.dodgeTimer > 0 || state.stamina < 22) return;
  state.stamina -= 22;
  state.dodgeTimer = 0.36;
  state.invulnTimer = 0.42;
  const mv = computeMoveVector();
  if (mv.lengthSq() > 0.01) state.dodgeDir.copy(mv.normalize());
  else if (ramaObj) state.dodgeDir.set(Math.sin(ramaObj.rotation.y), 0, Math.cos(ramaObj.rotation.y));
  sfx.swing();
}

function doMeleeOrFire() {
  if (state.mode !== 'playing' || state.attackCooldown > 0) return;
  if (state.aiming) {
    if (state.arrows <= 0) {
      showToast(t('hud.arrows', 'Arrows') + ': 0');
      return;
    }
    state.arrows--;
    state.attackCooldown = 0.38;
    const dir = new THREE.Vector3(0, 0, -1).applyQuaternion(camera.quaternion).normalize();
    const origin = ramaObj.position.clone().add(new THREE.Vector3(0, 1.55, 0));
    spawnArrow(origin, dir, true, 34);
    sfx.bow();
    if (!state.reducedMotion) state.shake = 0.08;
    return;
  }
  // Melee arc
  if (state.stamina < 12) return;
  state.stamina -= 12;
  state.attackCooldown = 0.42;
  slashTimer = 0.2;
  slashArc.position.copy(ramaObj.position).add(new THREE.Vector3(0, 1.25, 0));
  slashArc.rotation.z = -ramaObj.rotation.y;
  sfx.swing();
  // Forward lunge & hit enemies (NEVER hit Lakshmana!)
  const fwd = new THREE.Vector3(Math.sin(ramaObj.rotation.y), 0, Math.cos(ramaObj.rotation.y));
  ramaObj.position.addScaledVector(fwd, 0.75);
  enemies.forEach((e) => {
    if (e.state === 'dead') return;
    const toE = e.obj.position.clone().sub(ramaObj.position);
    if (toE.length() < 4.2 && toE.normalize().dot(fwd) > 0.05) {
      damageEnemy(e, 26);
    }
  });
}

function damageEnemy(e, amt) {
  e.hp -= amt;
  e.hitFlash = 0.22;
  e.state = 'chase';
  sfx.hit();
  if (!state.reducedMotion) state.shake = Math.max(state.shake, 0.14);
  if (e.hp <= 0) {
    e.hp = 0;
    e.state = 'dead';
    e.obj.visible = false;
    state.defeatedCount++;
    state.arrows = Math.min(30, state.arrows + 4);
    showToast(`${t(e.nameKey)} defeated (+4 Arrows)`);
    if (state.mainStep === 2 && enemies.every((en) => en.state === 'dead')) {
      state.mainStep = 3;
      state.checkpoint.copy(ramaObj.position);
      showDialogue('char.rama', 'dlg.rama.combat_win', 5.5);
      sfx.quest();
      saveGame(true);
    }
    updateQuestBanner();
  }
}

function doHeal() {
  if (state.mode !== 'playing' || state.herbs <= 0 || state.hp >= state.maxHp) return;
  state.herbs--;
  state.hp = Math.min(state.maxHp, state.hp + 45);
  sfx.heal();
  showToast('+45 ' + t('hud.health', 'Prana'));
}

function damagePlayer(amt, fromEnemy) {
  if (state.invulnTimer > 0) return;
  if (state.guarding) {
    if (state.guardTimer < 0.45 && fromEnemy) {
      sfx.parry();
      showToast(t('action.parry', 'Parry!'));
      fromEnemy.timer = 1.1;
      fromEnemy.state = 'recover';
      damageEnemy(fromEnemy, 18);
      if (!state.reducedMotion) state.shake = 0.18;
      return;
    }
    amt *= 0.35;
    sfx.hit();
  } else {
    sfx.hit();
    state.hurtFlash = 0.28;
    if (!state.reducedMotion) state.shake = 0.22;
  }
  state.hp -= amt;
  if (state.hp <= 0) {
    state.hp = state.maxHp;
    state.stamina = state.maxStamina;
    ramaObj.position.copy(state.checkpoint);
    state.vy = 0;
    showToast(t('hud.defeated_notice', 'Returning safely to your last resting hearth.'));
  }
}

function getInteractContext() {
  if (!ramaObj || state.mode !== 'playing') return null;
  if (state.mainStep === 0 && lakshmanaObj && ramaObj.position.distanceTo(lakshmanaObj.position) < 6.0) {
    return { kind: 'lakshmana', label: t('action.talk', 'Speak') + ' — ' + t('char.lakshmana') };
  }
  if (state.sideLitCount < 4 && ramaObj.position.distanceTo(WORLD_POINTS.shrine) < 8.5) {
    return { kind: 'shrine', label: t('quest.side.title', 'Light Shrine Lamps') };
  }
  if (state.mainStep === 3 && ramaObj.position.distanceTo(WORLD_POINTS.altar) < 7.5) {
    return { kind: 'altar', label: t('quest.main.obj_05_restore_altar', 'Light Guardian Diya') };
  }
  return null;
}

function doInteract() {
  const ctx = getInteractContext();
  if (!ctx) return;
  if (ctx.kind === 'lakshmana') {
    state.mainStep = 1;
    state.checkpoint.copy(ramaObj.position);
    showDialogue('char.lakshmana', 'dlg.lakshmana.hermitage_01', 5.2);
    sfx.quest();
    saveGame(true);
    updateQuestBanner();
  } else if (ctx.kind === 'shrine') {
    state.shrineDiyasLit = [true, true, true, true];
    state.sideLitCount = 4;
    shrineDiyaLights.forEach((d) => { d.lit = true; d.light.intensity = 8.5; d.flame.visible = true; });
    state.herbs += 2;
    state.arrows = Math.min(36, state.arrows + 6);
    sfx.diya();
    showDialogue('char.lakshmana', 'dlg.lakshmana.side_done', 5.2);
    showToast(t('quest.side.completed', 'Optional Quest Complete!') + ' (+2 Herbs)');
    saveGame(false);
    updateQuestBanner();
  } else if (ctx.kind === 'altar') {
    state.altarLit = true;
    state.mainStep = 4;
    altarDiyaLights.forEach((d) => { d.lit = true; d.light.intensity = 10.5; d.flame.visible = true; });
    sfx.quest();
    saveGame(false);
    updateQuestBanner();
    setTimeout(() => {
      state.mode = 'complete';
      el('complete-stats').textContent = `Defeated: ${state.defeatedCount}/3 • Shrine Lamps: ${state.sideLitCount}/4 • Time: ${Math.floor(state.playTime)}s`;
      el('complete-modal').classList.remove('hidden');
      el('hud').classList.add('hidden');
    }, 1100);
  }
}

// Input state (Keyboard + Touch Joystick + Orbit Drag)
const keys = {};
let joyVec = new THREE.Vector2(0, 0);
let joyTouchId = null;
let joyOrigin = { x: 0, y: 0 };
let lookTouchId = null;
let lookLast = { x: 0, y: 0 };
let mouseDragging = false;

window.addEventListener('keydown', (e) => {
  keys[e.code] = true;
  if (state.mode !== 'playing') return;
  if (e.code === 'Space') { e.preventDefault(); doJump(); }
  if (e.code === 'ShiftLeft' || e.code === 'ShiftRight') doDodge();
  if (e.code === 'KeyJ') doMeleeOrFire();
  if (e.code === 'KeyE') doInteract();
  if (e.code === 'KeyH') doHeal();
  if (e.code === 'KeyF') { state.aiming = !state.aiming; el('crosshair').classList.toggle('hidden', !state.aiming); }
  if (e.code === 'KeyG') { state.guarding = true; state.guardTimer = 0; }
  if (e.code === 'Escape') openSettings();
});
window.addEventListener('keyup', (e) => {
  keys[e.code] = false;
  if (e.code === 'KeyG') state.guarding = false;
});

function computeMoveVector() {
  let x = joyVec.x;
  let y = joyVec.y;
  if (keys.KeyA || keys.ArrowLeft) x -= 1;
  if (keys.KeyD || keys.ArrowRight) x += 1;
  if (keys.KeyW || keys.ArrowUp) y -= 1;
  if (keys.KeyS || keys.ArrowDown) y += 1;
  const v = new THREE.Vector2(x, y);
  if (v.lengthSq() > 1) v.normalize();
  const fwd = new THREE.Vector3(-Math.sin(state.yaw), 0, -Math.cos(state.yaw));
  const right = new THREE.Vector3(Math.cos(state.yaw), 0, -Math.sin(state.yaw));
  return fwd.multiplyScalar(-v.y).addScaledVector(right, v.x);
}

// Joystick touch
const joyBase = el('joystick-base');
const joyKnob = el('joystick-knob');
joyBase.addEventListener('touchstart', (e) => {
  e.preventDefault();
  ensureAudio();
  const touch = e.changedTouches[0];
  joyTouchId = touch.identifier;
  const r = joyBase.getBoundingClientRect();
  joyOrigin = { x: r.left + r.width / 2, y: r.top + r.height / 2 };
}, { passive: false });
window.addEventListener('touchmove', (e) => {
  for (const touch of e.changedTouches) {
    if (touch.identifier === joyTouchId) {
      const dx = touch.clientX - joyOrigin.x;
      const dy = touch.clientY - joyOrigin.y;
      const maxR = 40;
      const dist = Math.hypot(dx, dy);
      const scale = dist > maxR ? maxR / dist : 1;
      joyVec.set((dx * scale) / maxR, (dy * scale) / maxR);
      joyKnob.style.transform = `translate(${dx * scale}px, ${dy * scale}px)`;
    } else if (touch.identifier === lookTouchId && state.mode === 'playing') {
      const dx = touch.clientX - lookLast.x;
      const dy = touch.clientY - lookLast.y;
      lookLast = { x: touch.clientX, y: touch.clientY };
      state.yaw -= dx * 0.006 * state.sensitivity;
      state.pitch = THREE.MathUtils.clamp(state.pitch + dy * 0.004 * state.sensitivity, 0.14, 1.05);
    }
  }
}, { passive: false });
function endTouch(e) {
  for (const touch of e.changedTouches) {
    if (touch.identifier === joyTouchId) {
      joyTouchId = null;
      joyVec.set(0, 0);
      joyKnob.style.transform = '';
    }
    if (touch.identifier === lookTouchId) lookTouchId = null;
  }
}
window.addEventListener('touchend', endTouch);
window.addEventListener('touchcancel', endTouch);

// Canvas look drag (touch & mouse)
canvas.addEventListener('touchstart', (e) => {
  ensureAudio();
  if (state.mode !== 'playing' || lookTouchId !== null) return;
  const touch = e.changedTouches[0];
  lookTouchId = touch.identifier;
  lookLast = { x: touch.clientX, y: touch.clientY };
});
canvas.addEventListener('mousedown', (e) => {
  ensureAudio();
  if (state.mode !== 'playing') return;
  if (e.button === 2) { state.aiming = true; el('crosshair').classList.remove('hidden'); return; }
  mouseDragging = true;
  lookLast = { x: e.clientX, y: e.clientY };
});
window.addEventListener('mousemove', (e) => {
  if (!mouseDragging || state.mode !== 'playing') return;
  const dx = e.clientX - lookLast.x;
  const dy = e.clientY - lookLast.y;
  lookLast = { x: e.clientX, y: e.clientY };
  state.yaw -= dx * 0.005 * state.sensitivity;
  state.pitch = THREE.MathUtils.clamp(state.pitch + dy * 0.004 * state.sensitivity, 0.14, 1.05);
});
window.addEventListener('mouseup', (e) => {
  if (e.button === 2) { state.aiming = false; el('crosshair').classList.add('hidden'); }
  mouseDragging = false;
});
canvas.addEventListener('contextmenu', (e) => e.preventDefault());

// HUD Buttons
el('btn-attack').addEventListener('pointerdown', (e) => { e.preventDefault(); ensureAudio(); doMeleeOrFire(); });
el('btn-jump').addEventListener('pointerdown', (e) => { e.preventDefault(); ensureAudio(); doJump(); });
el('btn-dodge').addEventListener('pointerdown', (e) => { e.preventDefault(); ensureAudio(); doDodge(); });
el('btn-heal').addEventListener('pointerdown', (e) => { e.preventDefault(); ensureAudio(); doHeal(); });
el('btn-interact').addEventListener('pointerdown', (e) => { e.preventDefault(); ensureAudio(); doInteract(); });
el('btn-aim').addEventListener('pointerdown', (e) => {
  e.preventDefault(); ensureAudio();
  if (state.aiming) { doMeleeOrFire(); }
  else { state.aiming = true; el('btn-aim').classList.add('held'); el('crosshair').classList.remove('hidden'); }
});
el('btn-aim').addEventListener('dblclick', () => { state.aiming = false; el('btn-aim').classList.remove('held'); el('crosshair').classList.add('hidden'); });
el('btn-guard').addEventListener('pointerdown', (e) => { e.preventDefault(); ensureAudio(); state.guarding = true; state.guardTimer = 0; el('btn-guard').classList.add('held'); });
window.addEventListener('pointerup', () => { state.guarding = false; el('btn-guard').classList.remove('held'); });

// Journal & Settings
function renderJournal() {
  const c = el('journal-content');
  c.innerHTML = '';
  const mainCard = document.createElement('div');
  mainCard.className = 'journal-card';
  const mainObjs = [
    ['quest.main.obj_02_speak_lakshmana', state.mainStep >= 1],
    ['quest.main.obj_03_inspect_marker', state.mainStep >= 2],
    ['quest.main.obj_04_defeat_raiders', state.mainStep >= 3],
    ['quest.main.obj_05_restore_altar', state.mainStep >= 4],
  ];
  mainCard.innerHTML = `<h3>${t('quest.main.title')}</h3><p>${t('quest.main.desc')}</p>` +
    mainObjs.map(([k, done]) => `<div class="journal-obj ${done ? 'done' : ''}">${done ? '✓' : '○'} ${t(k)}</div>`).join('');
  c.appendChild(mainCard);

  const sideCard = document.createElement('div');
  sideCard.className = 'journal-card';
  sideCard.innerHTML = `<h3>${t('quest.side.title')} (${t('hud.optional')})</h3><p>${t('quest.side.desc')}</p>` +
    `<div class="journal-obj ${state.sideLitCount >= 4 ? 'done' : ''}">${state.sideLitCount >= 4 ? '✓' : '○'} ${t('quest.side.obj_03_light_diyas')} (${state.sideLitCount}/4)</div>`;
  c.appendChild(sideCard);
}
el('btn-journal').addEventListener('click', () => { renderJournal(); el('journal-modal').classList.remove('hidden'); });
el('btn-close-journal').addEventListener('click', () => el('journal-modal').classList.add('hidden'));

function openSettings() {
  if (state.mode === 'playing') state.mode = 'paused';
  el('opt-graphics').value = state.graphics;
  el('opt-sensitivity').value = String(state.sensitivity);
  el('opt-hud-scale').value = String(state.hudScale);
  el('opt-audio').checked = state.audioEnabled;
  el('opt-reduced-motion').checked = state.reducedMotion;
  el('settings-modal').classList.remove('hidden');
}
function closeSettings() {
  el('settings-modal').classList.add('hidden');
  if (state.mode === 'paused') state.mode = 'playing';
}
el('btn-pause').addEventListener('click', openSettings);
el('btn-menu-settings').addEventListener('click', openSettings);
el('btn-close-settings').addEventListener('click', closeSettings);
el('btn-resume').addEventListener('click', closeSettings);
el('btn-checkpoint').addEventListener('click', () => {
  ramaObj?.position.copy(state.checkpoint);
  state.hp = state.maxHp;
  state.stamina = state.maxStamina;
  closeSettings();
  showToast(t('hud.checkpoint_reached'));
});
el('btn-main-menu').addEventListener('click', () => {
  el('settings-modal').classList.add('hidden');
  el('hud').classList.add('hidden');
  el('menu-screen').classList.remove('hidden');
  el('menu-screen').classList.add('active');
  state.mode = 'menu';
});
el('opt-graphics').addEventListener('change', (e) => { applyGraphicsProfile(e.target.value); saveGame(false); });
el('opt-sensitivity').addEventListener('input', (e) => { state.sensitivity = Number(e.target.value); saveGame(false); });
el('opt-hud-scale').addEventListener('input', (e) => {
  state.hudScale = Number(e.target.value);
  document.documentElement.style.setProperty('--hud-scale', String(state.hudScale));
  saveGame(false);
});
el('opt-audio').addEventListener('change', (e) => { state.audioEnabled = e.target.checked; saveGame(false); });
el('opt-reduced-motion').addEventListener('change', (e) => { state.reducedMotion = e.target.checked; saveGame(false); });

document.querySelectorAll('.pill[data-lang]').forEach((btn) => {
  btn.addEventListener('click', () => {
    state.lang = btn.dataset.lang;
    applyLocaleUI();
    saveGame(false);
  });
});

function startNewGame(skipCinema = false) {
  ensureAudio();
  el('menu-screen').classList.remove('active');
  el('menu-screen').classList.add('hidden');
  el('complete-modal').classList.add('hidden');
  state.mainStep = 0;
  state.sideLitCount = 0;
  state.shrineDiyasLit = [false, false, false, false];
  state.altarLit = false;
  state.defeatedCount = 0;
  state.hp = state.maxHp;
  state.stamina = state.maxStamina;
  state.arrows = 24;
  state.herbs = 3;
  state.playTime = 0;
  state.aiming = false;
  el('crosshair').classList.add('hidden');
  shrineDiyaLights.forEach((d) => { d.lit = false; d.light.intensity = 0; d.flame.visible = false; });
  altarDiyaLights.forEach((d) => { d.lit = false; d.light.intensity = 0; d.flame.visible = false; });
  if (ramaObj) { ramaObj.position.copy(WORLD_POINTS.ramaStart); ramaObj.rotation.y = Math.PI; }
  if (lakshmanaObj) lakshmanaObj.position.copy(WORLD_POINTS.lakshmanaStart);
  enemies.forEach((e) => { e.hp = e.maxHp; e.state = 'idle'; e.obj.visible = true; e.obj.position.copy(e.home); });
  state.checkpoint.copy(WORLD_POINTS.ramaStart);
  updateQuestBanner();
  if (skipCinema || state.reducedMotion) enterPlaying();
  else startCinematic();
}

function continueSavedGame() {
  const saved = loadSaveMeta();
  if (!saved) return startNewGame(false);
  ensureAudio();
  el('menu-screen').classList.remove('active');
  el('menu-screen').classList.add('hidden');
  state.mainStep = saved.mainStep || 0;
  state.hp = saved.hp || state.maxHp;
  state.arrows = saved.arrows ?? 24;
  state.herbs = saved.herbs ?? 3;
  state.shrineDiyasLit = saved.shrineDiyasLit || [false, false, false, false];
  state.sideLitCount = state.shrineDiyasLit.filter(Boolean).length;
  state.altarLit = Boolean(saved.altarLit);
  if (state.sideLitCount >= 4) shrineDiyaLights.forEach((d) => { d.lit = true; d.light.intensity = 8.5; d.flame.visible = true; });
  if (state.altarLit) altarDiyaLights.forEach((d) => { d.lit = true; d.light.intensity = 10.5; d.flame.visible = true; });
  if (saved.checkpoint && ramaObj) {
    state.checkpoint.set(saved.checkpoint[0], saved.checkpoint[1], saved.checkpoint[2]);
    ramaObj.position.copy(state.checkpoint);
  }
  if (state.mainStep >= 3) enemies.forEach((e) => { e.state = 'dead'; e.obj.visible = false; });
  updateQuestBanner();
  enterPlaying();
}

function startCinematic() {
  state.mode = 'cinematic';
  state.cinemaTime = 0;
  state.cinemaCaptionIdx = -1;
  el('cinematic-ui').classList.remove('hidden');
}
function enterPlaying() {
  el('cinematic-ui').classList.add('hidden');
  el('hud').classList.remove('hidden');
  state.mode = 'playing';
  state.yaw = 0;
  showDialogue('char.lakshmana', 'dlg.lakshmana.intro_01', 5.0);
  updateQuestBanner();
}
el('btn-play').addEventListener('click', () => startNewGame(false));
el('btn-continue').addEventListener('click', continueSavedGame);
el('btn-skip-cinema').addEventListener('click', enterPlaying);
el('btn-explore-free').addEventListener('click', () => { el('complete-modal').classList.add('hidden'); el('hud').classList.remove('hidden'); state.mode = 'playing'; });
el('btn-replay').addEventListener('click', () => startNewGame(true));

// Minimap renderer
function drawMinimap() {
  if (!ramaObj) return;
  const ctx = minimapCtx;
  const w = minimapCanvas.width;
  const c = w / 2;
  const scale = 0.72;
  ctx.clearRect(0, 0, w, w);
  ctx.fillStyle = 'rgba(26, 20, 14, 0.9)';
  ctx.fillRect(0, 0, w, w);
  // River band hint
  ctx.strokeStyle = 'rgba(72, 160, 148, 0.55)';
  ctx.lineWidth = 10;
  ctx.beginPath();
  ctx.moveTo(c + (-2 - ramaObj.position.x) * scale, 0);
  ctx.lineTo(c + (10 - ramaObj.position.x) * scale, w);
  ctx.stroke();

  const dot = (pos, color, r = 3.5) => {
    const dx = (pos.x - ramaObj.position.x) * scale;
    const dz = (pos.z - ramaObj.position.z) * scale;
    const d = Math.hypot(dx, dz);
    const maxR = c - 7;
    const k = d > maxR ? maxR / d : 1;
    ctx.fillStyle = color;
    ctx.beginPath();
    ctx.arc(c + dx * k, c + dz * k, r, 0, Math.PI * 2);
    ctx.fill();
  };
  dot(WORLD_POINTS.hermitage, '#e0a960', 3.5);
  if (state.sideLitCount < 4) dot(WORLD_POINTS.shrine, '#60d6c2', 3.5);
  if (lakshmanaObj) dot(lakshmanaObj.position, '#6db6ff', 3.2);
  enemies.forEach((e) => { if (e.state !== 'dead') dot(e.obj.position, '#ff5945', 3.2); });
  const wp = getTargetWaypoint();
  if (wp) dot(wp, '#ffe073', 4.5);
  // Player center arrow
  ctx.save();
  ctx.translate(c, c);
  ctx.rotate(-state.yaw);
  ctx.fillStyle = '#fff5d6';
  ctx.beginPath();
  ctx.moveTo(0, -6); ctx.lineTo(4.5, 5); ctx.lineTo(0, 2.5); ctx.lineTo(-4.5, 5); ctx.closePath();
  ctx.fill();
  ctx.restore();
}

// Main Loop
let lastTime = performance.now();
let lakshmanaArrowCd = 1.6;
let hudTick = 0;

function tick(now) {
  requestAnimationFrame(tick);
  const dt = Math.min(0.05, (now - lastTime) / 1000);
  lastTime = now;
  const elapsed = now * 0.001;

  // Ambient world life
  if (riverMesh) {
    riverMesh.position.y = Math.sin(elapsed * 1.4) * 0.04;
  }
  if (!state.reducedMotion) {
    swayingTrees.forEach(({ obj, phase }) => {
      obj.rotation.z = Math.sin(elapsed * 0.7 + phase) * 0.012;
    });
  }
  shrineDiyaLights.forEach((d, i) => {
    if (d.lit) d.light.intensity = d.baseIntensity + Math.sin(elapsed * 9 + i) * 1.2 + 8.0;
  });
  altarDiyaLights.forEach((d, i) => {
    if (d.lit) d.light.intensity = d.baseIntensity + Math.sin(elapsed * 8 + i) * 1.5 + 10.0;
  });
  pollen.position.y = Math.sin(elapsed * 0.35) * 0.6;

  // Waypoint beacon pulse
  const wp = getTargetWaypoint();
  if (wp && state.mode === 'playing') {
    beaconGroup.visible = true;
    beaconGroup.position.set(wp.x, getGroundY(wp.x, wp.z, wp.y), wp.z);
    const pulse = 1 + Math.sin(elapsed * 4) * 0.14;
    beaconRing.scale.setScalar(pulse);
  } else {
    beaconGroup.visible = false;
  }

  // Title orbit camera
  if (state.mode === 'loading' || state.mode === 'menu') {
    const a = elapsed * 0.12;
    camera.position.set(Math.sin(a) * 34 + 6, 15 + Math.sin(elapsed * 0.3) * 1.5, Math.cos(a) * 34 - 2);
    camera.lookAt(0, 3.2, 12);
    renderer.render(scene, camera);
    return;
  }

  // Cinematic flyover
  if (state.mode === 'cinematic') {
    state.cinemaTime += dt;
    const p = Math.min(1, state.cinemaTime / 8.5);
    const cx = THREE.MathUtils.lerp(42, -5.5, p);
    const cy = THREE.MathUtils.lerp(22, 6.2, p);
    const cz = THREE.MathUtils.lerp(-78, 34, p);
    camera.position.set(cx, cy, cz);
    camera.lookAt(
      THREE.MathUtils.lerp(6, WORLD_POINTS.hermitage.x, p),
      THREE.MathUtils.lerp(3.5, 4.0, p),
      THREE.MathUtils.lerp(-25, WORLD_POINTS.hermitage.z, p)
    );
    const capIdx = p < 0.5 ? 0 : 1;
    if (capIdx !== state.cinemaCaptionIdx) {
      state.cinemaCaptionIdx = capIdx;
      el('cinema-caption').textContent = t(capIdx === 0 ? 'cin.intro.caption_1' : 'cin.intro.caption_2');
    }
    if (p >= 1) enterPlaying();
    renderer.render(scene, camera);
    return;
  }

  if (state.mode === 'paused') {
    renderer.render(scene, camera);
    return;
  }

  state.playTime += dt;
  state.attackCooldown = Math.max(0, state.attackCooldown - dt);
  state.invulnTimer = Math.max(0, state.invulnTimer - dt);
  state.hurtFlash = Math.max(0, state.hurtFlash - dt);
  state.shake = Math.max(0, state.shake - dt * 1.2);
  if (state.guarding) state.guardTimer += dt;
  if (!state.guarding) state.stamina = Math.min(state.maxStamina, state.stamina + 20 * dt);
  if (state.dialogueTimer > 0) {
    state.dialogueTimer -= dt;
    if (state.dialogueTimer <= 0) el('dialogue-box').classList.add('hidden');
  }
  if (state.toastTimer > 0) {
    state.toastTimer -= dt;
    if (state.toastTimer <= 0) el('toast').classList.add('hidden');
  }
  if (slashTimer > 0) {
    slashTimer -= dt;
    slashArc.material.opacity = Math.max(0, slashTimer / 0.2);
    slashArc.rotation.z += dt * 14;
  }
  if (ramaObj) {
    guardAura.position.copy(ramaObj.position).add(new THREE.Vector3(0, 0.35, 0));
    guardAura.material.opacity = state.guarding ? 0.65 : 0;
  }

  // Player Movement
  if (ramaObj && state.mode === 'playing') {
    if (state.dodgeTimer > 0) {
      state.dodgeTimer -= dt;
      ramaObj.position.addScaledVector(state.dodgeDir, 15 * dt);
    } else {
      const mv = computeMoveVector();
      const speed = state.aiming ? 4.8 : 9.4;
      if (mv.lengthSq() > 0.001) {
        ramaObj.position.addScaledVector(mv, speed * dt);
        const targetRot = Math.atan2(mv.x, mv.z);
        ramaObj.rotation.y += Math.atan2(Math.sin(targetRot - ramaObj.rotation.y), Math.cos(targetRot - ramaObj.rotation.y)) * Math.min(1, dt * 11);
      } else if (state.aiming) {
        ramaObj.rotation.y = state.yaw + Math.PI;
      }
    }
    // Clamp inside 500x500 playable basin
    ramaObj.position.x = THREE.MathUtils.clamp(ramaObj.position.x, -110, 110);
    ramaObj.position.z = THREE.MathUtils.clamp(ramaObj.position.z, -120, 90);
    const groundY = getGroundY(ramaObj.position.x, ramaObj.position.z, ramaObj.position.y);
    state.vy -= 22 * dt;
    ramaObj.position.y += state.vy * dt;
    if (ramaObj.position.y <= groundY) {
      ramaObj.position.y = groundY;
      state.vy = 0;
      state.grounded = true;
    }

    // Quest trigger auto-advance when arriving at Enemy Clearing
    if (state.mainStep === 1 && ramaObj.position.distanceTo(WORLD_POINTS.clearingGate) < 16) {
      state.mainStep = 2;
      state.checkpoint.copy(ramaObj.position);
      showDialogue('char.lakshmana', 'dlg.lakshmana.combat_start', 4.8);
      saveGame(false);
      updateQuestBanner();
    }

    // Interact prompt
    const ic = getInteractContext();
    if (ic) {
      el('interact-label').textContent = ic.label;
      el('btn-interact').classList.remove('hidden');
    } else {
      el('btn-interact').classList.add('hidden');
    }

    // Third-person / shoulder camera
    const camDist = state.aiming ? 3.8 : 8.6;
    const camHeight = state.aiming ? 2.4 : 4.2 + Math.sin(state.pitch) * 3.8;
    const shoulderOffset = state.aiming ? 1.15 : 0;
    const rightVec = new THREE.Vector3(Math.cos(state.yaw), 0, -Math.sin(state.yaw));
    const desired = new THREE.Vector3(
      ramaObj.position.x + Math.sin(state.yaw) * camDist * Math.cos(state.pitch * 0.45),
      ramaObj.position.y + camHeight,
      ramaObj.position.z + Math.cos(state.yaw) * camDist * Math.cos(state.pitch * 0.45)
    ).addScaledVector(rightVec, shoulderOffset);
    camera.position.lerp(desired, Math.min(1, dt * 10));
    if (state.shake > 0) {
      camera.position.x += (Math.random() - 0.5) * state.shake;
      camera.position.y += (Math.random() - 0.5) * state.shake;
    }
    const lookTarget = ramaObj.position.clone().add(new THREE.Vector3(0, 1.85, 0)).addScaledVector(rightVec, shoulderOffset * 0.9);
    if (state.aiming) {
      lookTarget.x -= Math.sin(state.yaw) * 14;
      lookTarget.z -= Math.cos(state.yaw) * 14;
      lookTarget.y -= Math.sin(state.pitch - 0.34) * 10;
    }
    camera.lookAt(lookTarget);
  }

  // Lakshmana Companion AI
  if (lakshmanaObj && ramaObj) {
    const desiredComp = ramaObj.position.clone().add(new THREE.Vector3(2.8, 0, 1.8));
    const distRama = lakshmanaObj.position.distanceTo(desiredComp);
    if (distRama > 3.5) {
      const dir = desiredComp.sub(lakshmanaObj.position);
      dir.y = 0;
      const spd = distRama > 14 ? 11.5 : 7.2;
      lakshmanaObj.position.addScaledVector(dir.normalize(), spd * dt);
      lakshmanaObj.position.y = getGroundY(lakshmanaObj.position.x, lakshmanaObj.position.z, lakshmanaObj.position.y);
      lakshmanaObj.rotation.y = Math.atan2(dir.x, dir.z);
    }
    const nearest = enemies.find((e) => e.state !== 'dead' && e.obj.position.distanceTo(lakshmanaObj.position) < 22);
    if (nearest && state.mainStep >= 2) {
      el('companion-pill').textContent = t('hud.companion_status_assist');
      lakshmanaArrowCd -= dt;
      if (lakshmanaArrowCd <= 0) {
        lakshmanaArrowCd = 2.4;
        const aimDir = nearest.obj.position.clone().add(new THREE.Vector3(0, 1.2, 0)).sub(lakshmanaObj.position.clone().add(new THREE.Vector3(0, 1.5, 0)));
        spawnArrow(lakshmanaObj.position.clone().add(new THREE.Vector3(0, 1.5, 0)), aimDir, true, 12);
      }
    } else {
      el('companion-pill').textContent = t(distRama > 12 ? 'hud.companion_status_recover' : 'hud.companion_status_follow');
    }
  }

  // Enemy AI
  let closestEnemy = null;
  let closestDist = 999;
  enemies.forEach((e) => {
    if (e.state === 'dead' || !ramaObj) return;
    const toP = ramaObj.position.clone().sub(e.obj.position);
    const dist = Math.hypot(toP.x, toP.z);
    if (dist < closestDist && dist < 24) { closestDist = dist; closestEnemy = e; }
    e.attackCd = Math.max(0, e.attackCd - dt);
    if (e.state === 'idle' && dist < 22) e.state = 'chase';
    if (e.state === 'chase') {
      e.obj.rotation.y = Math.atan2(toP.x, toP.z);
      if (dist > e.range * 0.9) {
        const dir = new THREE.Vector3(toP.x, 0, toP.z).normalize();
        e.obj.position.addScaledVector(dir, e.speed * dt);
        e.obj.position.y = getGroundY(e.obj.position.x, e.obj.position.z, e.obj.position.y);
      } else if (e.attackCd <= 0) {
        e.state = 'windup';
        e.timer = e.windup;
        e.obj.scale.setScalar(1.06);
      }
    } else if (e.state === 'windup') {
      e.timer -= dt;
      e.obj.rotation.y = Math.atan2(toP.x, toP.z);
      if (e.timer <= 0) {
        e.obj.scale.setScalar(1.0);
        if (e.id === 'archer') {
          spawnArrow(e.obj.position.clone().add(new THREE.Vector3(0, 1.5, 0)), toP.add(new THREE.Vector3(0, 1.1, 0)), false, e.damage);
        } else if (dist < e.range + 1.2) {
          damagePlayer(e.damage, e);
        }
        e.attackCd = 1.45;
        e.state = 'recover';
        e.timer = 0.5;
      }
    } else if (e.state === 'recover') {
      e.timer -= dt;
      if (e.timer <= 0) e.state = 'chase';
    }
    if (e.hitFlash > 0) {
      e.hitFlash -= dt;
      e.obj.position.y += Math.sin(e.hitFlash * 50) * 0.04;
    }
  });

  if (closestEnemy) {
    el('enemy-hud').classList.remove('hidden');
    el('enemy-name').textContent = t(closestEnemy.nameKey);
    el('enemy-hp-fill').style.width = `${Math.max(0, (closestEnemy.hp / closestEnemy.maxHp) * 100)}%`;
  } else {
    el('enemy-hud').classList.add('hidden');
  }

  // Projectiles
  for (let i = projectiles.length - 1; i >= 0; i--) {
    const p = projectiles[i];
    p.life -= dt;
    p.vel.y -= 9.5 * dt;
    p.mesh.position.addScaledVector(p.vel, dt);
    p.mesh.lookAt(p.mesh.position.clone().add(p.vel));
    let hit = false;
    if (p.fromPlayer) {
      for (const e of enemies) {
        if (e.state === 'dead') continue;
        if (p.mesh.position.distanceTo(e.obj.position.clone().add(new THREE.Vector3(0, 1.1, 0))) < 1.55) {
          damageEnemy(e, p.damage);
          hit = true;
          break;
        }
      }
    } else if (ramaObj && p.mesh.position.distanceTo(ramaObj.position.clone().add(new THREE.Vector3(0, 1.2, 0))) < 1.25) {
      damagePlayer(p.damage, null);
      hit = true;
    }
    if (hit || p.life <= 0 || p.mesh.position.y < getGroundY(p.mesh.position.x, p.mesh.position.z, -20) - 0.5) {
      scene.remove(p.mesh);
      projectiles.splice(i, 1);
    }
  }

  // Throttled HUD updates
  hudTick += dt;
  if (hudTick > 0.12) {
    hudTick = 0;
    updateHUDNumbers();
    updateQuestBanner();
    drawMinimap();
  }

  renderer.render(scene, camera);
}

window.addEventListener('resize', () => {
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.updateProjectionMatrix();
  applyGraphicsProfile(state.graphics);
});

// Boot
async function boot() {
  const saved = loadSaveMeta();
  await loadLocales();
  document.documentElement.style.setProperty('--hud-scale', String(state.hudScale));
  applyGraphicsProfile(state.graphics);
  if (saved) el('btn-continue').classList.remove('hidden');
  try {
    await loadAssets();
    el('loading-screen').classList.remove('active');
    el('loading-screen').classList.add('hidden');
    el('menu-screen').classList.add('active');
    state.mode = 'menu';
  } catch (err) {
    el('load-status').textContent = `Could not load scene assets: ${err.message}`;
  }
  requestAnimationFrame(tick);
}

boot();
