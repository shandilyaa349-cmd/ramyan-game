import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const SAVE_KEY = 'ramayana_panchavati_save_v1';

// Real glTF Y-up coordinates aligned with Panchavati_VerticalSlice.glb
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
  wasGrounded: true,
  dodgeTimer: 0,
  dodgeDir: new THREE.Vector3(),
  attackCooldown: 0,
  guarding: false,
  guardTimer: 0,
  aiming: false,
  aimCharge: 0,
  lockedEnemy: null,
  yaw: 0,
  pitch: 0.34,
  hurtFlash: 0,
  invulnTimer: 0,
  hitstopTimer: 0,
  walkPhase: 0,
  lastStepSign: 1,
  landSquash: 0,
  meleeLunge: 0,
  ramaRecoil: 0,
  // Quest progression
  mainStep: 0, // 0: talk Lakshmana, 1: reach clearing, 2: defeat raiders, 3: light altar, 4: done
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
const popupLayer = el('damage-popups');
const hurtVignette = el('hurt-vignette');

// Audio (Web Audio API synthesis — zero external files)
let audioCtx = null;
let ambienceGain = null;
let ambienceStarted = false;
let noiseBuffer = null;

function buildNoiseBuffer(ctx) {
  const len = ctx.sampleRate * 2;
  const buf = ctx.createBuffer(1, len, ctx.sampleRate);
  const data = buf.getChannelData(0);
  let last = 0;
  for (let i = 0; i < len; i++) {
    const white = Math.random() * 2 - 1;
    // Soft pink/brownish filtered noise for natural water & wind texture
    last = (last + 0.03 * white) / 1.03;
    data[i] = last * 3.0;
  }
  return buf;
}

function ensureAudio() {
  if (!audioCtx) {
    const AC = window.AudioContext || window.webkitAudioContext;
    if (AC) {
      audioCtx = new AC();
      noiseBuffer = buildNoiseBuffer(audioCtx);
    }
  }
  if (!audioCtx) return null;
  if (audioCtx.state === 'suspended') audioCtx.resume().catch(() => {});
  if (state.audioEnabled && !ambienceStarted) {
    startAmbience(audioCtx);
  }
  updateAmbienceGain();
  return state.audioEnabled ? audioCtx : null;
}

function startAmbience(ctx) {
  if (!noiseBuffer || ambienceStarted) return;
  ambienceStarted = true;
  const master = ctx.createGain();
  master.gain.value = 0.0001;
  master.connect(ctx.destination);
  ambienceGain = master;

  // River murmur bed (low bandpass)
  const river = ctx.createBufferSource();
  river.buffer = noiseBuffer;
  river.loop = true;
  const riverFilter = ctx.createBiquadFilter();
  riverFilter.type = 'bandpass';
  riverFilter.frequency.value = 420;
  riverFilter.Q.value = 0.55;
  const riverGain = ctx.createGain();
  riverGain.gain.value = 0.09;
  river.connect(riverFilter).connect(riverGain).connect(master);
  river.start();

  // Gentle breeze swell (slow LFO modulating high-shelf/bandpass)
  const breeze = ctx.createBufferSource();
  breeze.buffer = noiseBuffer;
  breeze.loop = true;
  const breezeFilter = ctx.createBiquadFilter();
  breezeFilter.type = 'bandpass';
  breezeFilter.frequency.value = 880;
  breezeFilter.Q.value = 0.8;
  const lfo = ctx.createOscillator();
  lfo.type = 'sine';
  lfo.frequency.value = 0.14;
  const lfoAmt = ctx.createGain();
  lfoAmt.gain.value = 320;
  lfo.connect(lfoAmt).connect(breezeFilter.frequency);
  const breezeGain = ctx.createGain();
  breezeGain.gain.value = 0.035;
  breeze.connect(breezeFilter).connect(breezeGain).connect(master);
  breeze.start();
  lfo.start();
}

function updateAmbienceGain() {
  if (!audioCtx || !ambienceGain) return;
  const now = audioCtx.currentTime;
  const active = state.audioEnabled && state.mode !== 'paused';
  ambienceGain.gain.cancelScheduledValues(now);
  ambienceGain.gain.setTargetAtTime(active ? 0.9 : 0.0001, now, 0.35);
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
  osc.connect(g).connect(ctx.destination);
  osc.start(now);
  osc.stop(now + dur + 0.02);
}

function playFootstep() {
  const ctx = ensureAudio();
  if (!ctx || !noiseBuffer) return;
  const now = ctx.currentTime;
  const src = ctx.createBufferSource();
  src.buffer = noiseBuffer;
  const filter = ctx.createBiquadFilter();
  filter.type = 'bandpass';
  filter.frequency.value = 260 + Math.random() * 140;
  filter.Q.value = 1.4;
  const g = ctx.createGain();
  g.gain.setValueAtTime(0.05, now);
  g.gain.exponentialRampToValueAtTime(0.0001, now + 0.085);
  src.connect(filter).connect(g).connect(ctx.destination);
  src.start(now, Math.random() * 1.2, 0.09);
}

const sfx = {
  swing: () => playTone(320, 120, 0.12, 'sawtooth', 0.045),
  hit: () => playTone(160, 58, 0.14, 'square', 0.08),
  bow: () => playTone(460, 195, 0.17, 'triangle', 0.07),
  block: () => playTone(420, 220, 0.11, 'triangle', 0.07),
  parry: () => {
    playTone(880, 1320, 0.25, 'sine', 0.095);
    playTone(1320, 1760, 0.35, 'triangle', 0.055);
  },
  diya: () => {
    playTone(523, 784, 0.35, 'sine', 0.08);
    setTimeout(() => playTone(659, 1046, 0.45, 'sine', 0.07), 90);
  },
  heal: () => playTone(392, 587, 0.3, 'sine', 0.06),
  jump: () => playTone(180, 310, 0.12, 'sine', 0.04),
  step: () => playFootstep(),
  quest: () => {
    [523, 659, 784, 1046].forEach((f, i) => setTimeout(() => playTone(f, f * 1.01, 0.45, 'sine', 0.07), i * 110));
  },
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
    try {
      const res = await fetch(`./assets/loc/${code}.json`);
      if (res.ok) state.locales[code] = await res.json();
    } catch (_e) {}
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

// Floating screen-space damage/feedback popups
function spawnDamagePopup(worldPos, label, kind = 'melee') {
  if (!popupLayer) return;
  const proj = worldPos.clone();
  proj.y += 1.95;
  proj.project(camera);
  if (proj.z > 1 || proj.z < -1) return;
  const x = (proj.x * 0.5 + 0.5) * window.innerWidth;
  const y = (-proj.y * 0.5 + 0.5) * window.innerHeight;
  const node = document.createElement('div');
  node.className = `dmg-popup ${kind}`;
  node.textContent = label;
  node.style.left = `${x + (Math.random() - 0.5) * 18}px`;
  node.style.top = `${y}px`;
  popupLayer.appendChild(node);
  setTimeout(() => node.remove(), 880);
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
scene.fog = new THREE.FogExp2('#e4be8b', 0.0054);

const camera = new THREE.PerspectiveCamera(58, window.innerWidth / window.innerHeight, 0.25, 620);
camera.position.set(14, 16, 48);

function applyGraphicsProfile(profile) {
  state.graphics = profile;
  const dpr = window.devicePixelRatio || 1;
  if (profile === 'low') {
    renderer.setPixelRatio(Math.min(dpr, 1.0));
    renderer.shadowMap.enabled = false;
    scene.fog.density = 0.0066;
  } else if (profile === 'high') {
    renderer.setPixelRatio(Math.min(dpr, 2.0));
    renderer.shadowMap.enabled = true;
    sun.shadow.mapSize.set(2048, 2048);
    scene.fog.density = 0.0046;
  } else {
    renderer.setPixelRatio(Math.min(dpr, 1.4));
    renderer.shadowMap.enabled = true;
    sun.shadow.mapSize.set(1024, 1024);
    scene.fog.density = 0.0054;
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
const hemi = new THREE.HemisphereLight('#c8def5', '#6b5336', 0.92);
scene.add(hemi);

const sun = new THREE.DirectionalLight('#ffd79c', 2.45);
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

// Animated Godavari river GLSL ShaderMaterial (ripples, jade depth, capped golden shimmer, bank foam)
const riverUniforms = {
  uTime: { value: 0 },
  uSunDir: { value: sun.position.clone().normalize() },
  uFogColor: { value: scene.fog.color.clone() },
  uFogDensity: { value: scene.fog.density },
};
const riverShaderMat = new THREE.ShaderMaterial({
  transparent: true,
  depthWrite: false,
  uniforms: riverUniforms,
  vertexShader: `
    uniform float uTime;
    varying vec3 vWorldPos;
    varying float vWave;
    void main() {
      vec4 wp = modelMatrix * vec4(position, 1.0);
      float w = sin(wp.x * 0.24 + uTime * 1.45) * 0.04 + cos(wp.z * 0.19 - uTime * 1.1) * 0.035;
      wp.y += w;
      vWorldPos = wp.xyz;
      vWave = w;
      gl_Position = projectionMatrix * viewMatrix * wp;
    }
  `,
  fragmentShader: `
    uniform float uTime;
    uniform vec3 uSunDir;
    uniform vec3 uFogColor;
    uniform float uFogDensity;
    varying vec3 vWorldPos;
    varying float vWave;
    void main() {
      vec2 uv = vWorldPos.xz;
      float r1 = sin(uv.x * 0.52 + uTime * 1.2 + sin(uv.y * 0.18 + uTime * 0.5) * 1.6);
      float r2 = cos(uv.y * 0.44 - uTime * 1.55 + sin(uv.x * 0.28 - uTime * 0.7) * 1.2);
      float ripple = (r1 + r2) * 0.5;
      vec3 normal = normalize(vec3(r1 * 0.12, 1.0, r2 * 0.12));

      vec3 deepJade = vec3(0.08, 0.29, 0.29);
      vec3 shallowTeal = vec3(0.18, 0.49, 0.46);
      vec3 foamTint = vec3(0.84, 0.88, 0.82);

      vec3 viewDir = normalize(cameraPosition - vWorldPos);
      float fresnel = pow(1.0 - max(dot(normal, viewDir), 0.0), 3.0);
      vec3 col = mix(deepJade, shallowTeal, clamp(ripple * 0.42 + 0.52 + fresnel * 0.35, 0.0, 1.0));

      // Gentle foam ribbons along current crests
      float foam = smoothstep(0.62, 0.92, sin(uv.y * 0.34 - uTime * 1.8 + r1 * 1.1));
      col = mix(col, foamTint, foam * 0.22);

      // Soft capped golden sun shimmer (zero harsh white blowout)
      vec3 halfVec = normalize(uSunDir + viewDir);
      float spec = pow(max(dot(normal, halfVec), 0.0), 44.0);
      col += vec3(0.95, 0.78, 0.46) * min(spec * 0.55, 0.42);

      // Match exponential valley haze
      float dist = length(cameraPosition - vWorldPos);
      float fogFactor = 1.0 - exp(-uFogDensity * uFogDensity * dist * dist);
      col = mix(col, uFogColor, clamp(fogFactor, 0.0, 1.0));

      gl_FragColor = vec4(col, 0.89);
    }
  `,
});

// Scrolling animated waterfall foam ShaderMaterial
const waterfallUniforms = {
  uTime: { value: 0 },
  uFogColor: { value: scene.fog.color.clone() },
  uFogDensity: { value: scene.fog.density },
};
const waterfallShaderMat = new THREE.ShaderMaterial({
  transparent: true,
  side: THREE.DoubleSide,
  depthWrite: false,
  uniforms: waterfallUniforms,
  vertexShader: `
    varying vec2 vUv;
    varying vec3 vWorldPos;
    void main() {
      vUv = uv;
      vec4 wp = modelMatrix * vec4(position, 1.0);
      vWorldPos = wp.xyz;
      gl_Position = projectionMatrix * viewMatrix * wp;
    }
  `,
  fragmentShader: `
    uniform float uTime;
    uniform vec3 uFogColor;
    uniform float uFogDensity;
    varying vec2 vUv;
    varying vec3 vWorldPos;
    void main() {
      float flowY = vUv.y * 3.5 + uTime * 1.45;
      float streak1 = sin(vUv.x * 26.0 + sin(flowY * 2.1) * 1.2) * 0.5 + 0.5;
      float streak2 = cos(vUv.x * 15.0 - flowY * 3.2) * 0.5 + 0.5;
      float foam = smoothstep(0.28, 0.9, streak1 * 0.65 + streak2 * 0.45);
      vec3 jade = vec3(0.24, 0.56, 0.54);
      vec3 cream = vec3(0.86, 0.90, 0.86);
      vec3 col = mix(jade, cream, foam * 0.78);
      // Soft frothy mist edge at bottom & top crest
      float bottomMist = smoothstep(0.0, 0.22, vUv.y);
      float topFade = smoothstep(1.0, 0.88, vUv.y);
      float alpha = (0.58 + foam * 0.30) * mix(0.65, 1.0, bottomMist) * mix(0.82, 1.0, topFade);

      float dist = length(cameraPosition - vWorldPos);
      float fogFactor = 1.0 - exp(-uFogDensity * uFogDensity * dist * dist);
      col = mix(col, uFogColor, clamp(fogFactor, 0.0, 1.0));
      gl_FragColor = vec4(col, alpha);
    }
  `,
});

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
const pMat = new THREE.PointsMaterial({ color: '#ffe5a3', size: 0.35, transparent: true, opacity: 0.62, depthWrite: false });
const pollen = new THREE.Points(pGeo, pMat);
scene.add(pollen);

// Pooled spark burst particles (reused — zero GC churn on mobile!)
const SPARK_POOL_SIZE = 64;
const sparkGeo = new THREE.BoxGeometry(0.11, 0.11, 0.11);
const sparkPool = [];
for (let i = 0; i < SPARK_POOL_SIZE; i++) {
  const mat = new THREE.MeshBasicMaterial({ color: '#ffd98a', transparent: true, opacity: 0, depthWrite: false });
  const mesh = new THREE.Mesh(sparkGeo, mat);
  mesh.visible = false;
  scene.add(mesh);
  sparkPool.push({ mesh, mat, vel: new THREE.Vector3(), life: 0, maxLife: 0.4 });
}
let sparkCursor = 0;
function emitSparks(origin, colorHex = '#ffcf6b', count = 10, speed = 7.5) {
  if (state.reducedMotion) count = Math.min(count, 4);
  for (let i = 0; i < count; i++) {
    const s = sparkPool[sparkCursor];
    sparkCursor = (sparkCursor + 1) % SPARK_POOL_SIZE;
    s.mesh.position.copy(origin);
    s.mesh.visible = true;
    s.mat.color.set(colorHex);
    s.mat.opacity = 1;
    s.life = 0.25 + Math.random() * 0.25;
    s.maxLife = s.life;
    const ang = Math.random() * Math.PI * 2;
    const spd = speed * (0.45 + Math.random() * 0.75);
    s.vel.set(Math.cos(ang) * spd, 2.2 + Math.random() * 4.8, Math.sin(ang) * spd);
  }
}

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

// Glowing curved blade slash ribbon
const slashGroup = new THREE.Group();
const slashOuter = new THREE.Mesh(
  new THREE.TorusGeometry(1.75, 0.12, 6, 24, Math.PI * 1.18),
  new THREE.MeshBasicMaterial({ color: '#ffe59c', transparent: true, opacity: 0, side: THREE.DoubleSide, depthWrite: false })
);
const slashInner = new THREE.Mesh(
  new THREE.TorusGeometry(1.55, 0.06, 6, 24, Math.PI * 1.08),
  new THREE.MeshBasicMaterial({ color: '#ffaa44', transparent: true, opacity: 0, side: THREE.DoubleSide, depthWrite: false })
);
slashOuter.rotation.x = Math.PI / 2;
slashInner.rotation.x = Math.PI / 2;
slashGroup.add(slashOuter, slashInner);
scene.add(slashGroup);
let slashTimer = 0;

// Guard Lotus Aura
const guardAura = new THREE.Mesh(
  new THREE.RingGeometry(1.05, 1.38, 28),
  new THREE.MeshBasicMaterial({ color: '#ffd98a', side: THREE.DoubleSide, transparent: true, opacity: 0, depthWrite: false })
);
guardAura.rotation.x = -Math.PI / 2;
scene.add(guardAura);

// Scene & collision data filled from GLB
let groundMeshes = [];
let terrainMeshes = [];
let bridgeMeshes = [];
let waterMeshes = [];
const circleColliders = []; // { x, z, r }
const boxColliders = [];    // { minX, maxX, minZ, maxZ }

let ramaObj = null;
let ramaBaseScale = new THREE.Vector3(1, 1, 1);
let lakshmanaObj = null;
let lakshmanaBaseScale = new THREE.Vector3(1, 1, 1);
let lakshmanaWalkPhase = 0;
let riverMesh = null;
let arrowTemplate = null;
let enemies = [];
let shrineDiyaLights = [];
let altarDiyaLights = [];
let projectiles = [];
const swayingTrees = [];
const downRay = new THREE.Raycaster();
const downDir = new THREE.Vector3(0, -1, 0);
const tempVec = new THREE.Vector3();

function getGroundY(x, z, fallbackY = 0) {
  if (!groundMeshes.length) return fallbackY;
  tempVec.set(x, 60, z);
  downRay.set(tempVec, downDir);
  const hits = downRay.intersectObjects(groundMeshes, false);
  if (hits.length) return hits[0].point.y;
  return fallbackY;
}

function isDeepWater(x, z) {
  if (!waterMeshes.length) return false;
  tempVec.set(x, 60, z);
  downRay.set(tempVec, downDir);
  // Bridge & stone path slabs ALWAYS take priority (smooth crossing!)
  if (bridgeMeshes.length) {
    const bHits = downRay.intersectObjects(bridgeMeshes, false);
    if (bHits.length) return false;
  }
  const wHits = downRay.intersectObjects(waterMeshes, false);
  if (!wHits.length) return false;
  const waterY = wHits[0].point.y;
  let terrY = waterY - 1.5;
  if (terrainMeshes.length) {
    const tHits = downRay.intersectObjects(terrainMeshes, false);
    if (tHits.length) terrY = tHits[0].point.y;
  }
  return (waterY - terrY) > 0.52;
}

function resolveObstacles(pos, radius = 0.55) {
  // Circle vs Circle (trees, gate side pillars, river rocks)
  for (let i = 0; i < circleColliders.length; i++) {
    const c = circleColliders[i];
    const dx = pos.x - c.x;
    const dz = pos.z - c.z;
    const minDist = radius + c.r;
    const distSq = dx * dx + dz * dz;
    if (distSq < minDist * minDist) {
      const dist = Math.sqrt(distSq) || 0.001;
      const push = minDist - dist;
      pos.x += (dx / dist) * push;
      pos.z += (dz / dist) * push;
    }
  }
  // Circle vs AABB (Hermitage walls, Waterfall cliff)
  for (let i = 0; i < boxColliders.length; i++) {
    const b = boxColliders[i];
    const cx = THREE.MathUtils.clamp(pos.x, b.minX, b.maxX);
    const cz = THREE.MathUtils.clamp(pos.z, b.minZ, b.maxZ);
    const dx = pos.x - cx;
    const dz = pos.z - cz;
    const distSq = dx * dx + dz * dz;
    if (distSq < radius * radius) {
      if (distSq > 0.00001) {
        const dist = Math.sqrt(distSq);
        const push = radius - dist;
        pos.x += (dx / dist) * push;
        pos.z += (dz / dist) * push;
      } else {
        // Inside box center — push out along shallowest axis
        const penL = pos.x - b.minX;
        const penR = b.maxX - pos.x;
        const penB = pos.z - b.minZ;
        const penF = b.maxZ - pos.z;
        const m = Math.min(penL, penR, penB, penF);
        if (m === penL) pos.x = b.minX - radius;
        else if (m === penR) pos.x = b.maxX + radius;
        else if (m === penB) pos.z = b.minZ - radius;
        else pos.z = b.maxZ + radius;
      }
    }
  }
}

function addMoveSafe(pos, dx, dz, radius = 0.55) {
  const prevX = pos.x;
  const prevZ = pos.z;
  const nextX = THREE.MathUtils.clamp(prevX + dx, -110, 110);
  const nextZ = THREE.MathUtils.clamp(prevZ + dz, -120, 90);
  if (!isDeepWater(nextX, nextZ)) {
    pos.x = nextX;
    pos.z = nextZ;
  } else if (!isDeepWater(nextX, prevZ)) {
    pos.x = nextX;
  } else if (!isDeepWater(prevX, nextZ)) {
    pos.z = nextZ;
  }
  resolveObstacles(pos, radius);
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

function cloneEnemyMaterials(obj) {
  const cloned = [];
  obj.traverse((c) => {
    if (!c.isMesh || !c.material) return;
    if (Array.isArray(c.material)) {
      c.material = c.material.map((m) => {
        const cm = m.clone();
        cloned.push({
          mat: cm,
          baseEmissive: cm.emissive ? cm.emissive.clone() : new THREE.Color(0x000000),
          baseEmissiveInt: cm.emissiveIntensity ?? 0,
          baseOpacity: cm.opacity ?? 1,
        });
        return cm;
      });
    } else {
      const cm = c.material.clone();
      c.material = cm;
      cloned.push({
        mat: cm,
        baseEmissive: cm.emissive ? cm.emissive.clone() : new THREE.Color(0x000000),
        baseEmissiveInt: cm.emissiveIntensity ?? 0,
        baseOpacity: cm.opacity ?? 1,
      });
    }
  });
  return cloned;
}

function buildEnemyRecord(obj, id, nameKey, maxHp, speed, range, damage, windup) {
  const mats = cloneEnemyMaterials(obj);
  const telegraphMat = new THREE.MeshBasicMaterial({
    color: '#f5a623',
    side: THREE.DoubleSide,
    transparent: true,
    opacity: 0,
    depthWrite: false,
  });
  const telegraphRing = new THREE.Mesh(new THREE.RingGeometry(0.9, 1.32, 28), telegraphMat);
  telegraphRing.rotation.x = -Math.PI / 2;
  telegraphRing.visible = false;
  scene.add(telegraphRing);

  return {
    id, nameKey, obj,
    baseScale: obj.scale.clone(),
    mats,
    telegraphRing,
    telegraphMat,
    home: obj.position.clone(),
    hp: maxHp, maxHp,
    speed, range, damage, windup,
    state: 'idle', // idle | chase | windup | recover | dying | dead
    timer: 0,
    deathTimer: 0,
    walkPhase: Math.random() * Math.PI * 2,
    attackCd: 0.6 + Math.random() * 0.8,
    hitFlash: 0,
    knockVel: new THREE.Vector3(),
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
        root.updateMatrixWorld(true);

        let foundWaterfallShader = false;
        let waterfallBox = null;

        root.traverse((obj) => {
          const n = obj.name || '';
          if (obj.isMesh) {
            obj.castShadow = !n.includes('Terrain') && !n.includes('Water') && !n.includes('Path');
            obj.receiveShadow = true;
            if (obj.material) {
              const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
              mats.forEach((m, idx) => {
                if (m.name?.includes('Leaf') || m.name?.includes('Foliage') || m.name?.includes('Reed')) {
                  m.alphaTest = 0.35;
                  m.side = THREE.DoubleSide;
                }
                if (m.name?.includes('Waterfall') || m.name?.includes('Foam')) {
                  foundWaterfallShader = true;
                  if (Array.isArray(obj.material)) obj.material[idx] = waterfallShaderMat;
                  else obj.material = waterfallShaderMat;
                }
                if (m.map) m.map.colorSpace = THREE.SRGBColorSpace;
              });
            }
          }

          if (n === 'SM_Terrain_Panchavati') {
            obj.traverse((c) => {
              if (c.isMesh) { groundMeshes.push(c); terrainMeshes.push(c); }
            });
          }
          if (n === 'SM_Bridge_Godavari' || n === 'SM_Path_StoneSlabs') {
            obj.traverse((c) => {
              if (c.isMesh) { groundMeshes.push(c); bridgeMeshes.push(c); }
            });
          }
          if (n === 'SM_Water_Godavari') {
            riverMesh = obj;
            obj.traverse((c) => {
              if (c.isMesh) {
                c.material = riverShaderMat;
                waterMeshes.push(c);
              }
            });
          }

          // Build world-space solid colliders
          if (n === 'Hermitage_Panchavati') {
            const box = new THREE.Box3().setFromObject(obj);
            boxColliders.push({
              minX: box.min.x + 0.65, maxX: box.max.x - 0.65,
              minZ: box.min.z + 0.65, maxZ: box.max.z - 0.9,
            });
          } else if (n.startsWith('StoneGate_')) {
            const center = new THREE.Vector3();
            obj.getWorldPosition(center);
            const right = new THREE.Vector3(1, 0, 0).applyQuaternion(obj.getWorldQuaternion(new THREE.Quaternion()));
            const box = new THREE.Box3().setFromObject(obj);
            const size = box.getSize(new THREE.Vector3());
            const halfSpan = THREE.MathUtils.clamp(Math.max(size.x, size.z) * 0.36, 1.55, 2.75);
            // Twin side pillar colliders leave archway center cleanly walkable!
            circleColliders.push({ x: center.x + right.x * halfSpan, z: center.z + right.z * halfSpan, r: 0.85 });
            circleColliders.push({ x: center.x - right.x * halfSpan, z: center.z - right.z * halfSpan, r: 0.85 });
          } else if (n.startsWith('Tree_')) {
            swayingTrees.push({ obj, phase: Math.random() * Math.PI * 2 });
            const p = new THREE.Vector3();
            obj.getWorldPosition(p);
            circleColliders.push({ x: p.x, z: p.z, r: n.includes('Banyan') ? 0.92 : 0.65 });
          } else if (n.startsWith('RiverRock_')) {
            const box = new THREE.Box3().setFromObject(obj);
            const center = box.getCenter(new THREE.Vector3());
            const size = box.getSize(new THREE.Vector3());
            const r = THREE.MathUtils.clamp(Math.max(size.x, size.z) * 0.38, 0.45, 2.5);
            circleColliders.push({ x: center.x, z: center.z, r });
          } else if (n === 'WaterfallCliff_North') {
            waterfallBox = new THREE.Box3().setFromObject(obj);
            boxColliders.push({
              minX: waterfallBox.min.x + 1.0, maxX: waterfallBox.max.x - 1.0,
              minZ: waterfallBox.min.z + 1.0, maxZ: waterfallBox.max.z - 1.2,
            });
          }

          if (n === 'Char_Rama_Hero') {
            ramaObj = obj;
            ramaBaseScale.copy(obj.scale);
          }
          if (n === 'Char_Lakshmana_NPC') {
            lakshmanaObj = obj;
            lakshmanaBaseScale.copy(obj.scale);
          }
          if (n === 'Char_Enemy_Scout_01') enemies.push(buildEnemyRecord(obj, 'scout', 'char.enemy_scout', 60, 4.4, 2.6, 10, 0.72));
          if (n === 'Char_Enemy_Brute_01') enemies.push(buildEnemyRecord(obj, 'brute', 'char.enemy_brute', 120, 3.1, 3.2, 20, 1.05));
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

        // Fallback scrolling foam curtain if GLB waterfall mesh lacked a named waterfall material
        if (!foundWaterfallShader) {
          const wfPos = waterfallBox
            ? new THREE.Vector3(
                (waterfallBox.min.x + waterfallBox.max.x) * 0.5,
                (waterfallBox.min.y + waterfallBox.max.y) * 0.45,
                waterfallBox.max.z - 0.6
              )
            : new THREE.Vector3(10.67, 5.2, -108.5);
          const wfPlane = new THREE.Mesh(new THREE.PlaneGeometry(5.6, 12.5, 4, 8), waterfallShaderMat);
          wfPlane.position.copy(wfPos);
          scene.add(wfPlane);
        }

        // Camp diyas always warm-lit
        addDiyaLight(new THREE.Vector3(-1.4, 2.6, 20.6), '#ffae4d', 6, 12).lit = true;
        addDiyaLight(new THREE.Vector3(1.6, 2.6, 20.6), '#ffae4d', 6, 12).lit = true;
        addDiyaLight(WORLD_POINTS.hermitage.clone().add(new THREE.Vector3(0, 1.2, 2.5)), '#ffaa44', 4.5, 14).lit = true;

        // Ground Rama & Lakshmana properly
        if (ramaObj) {
          ramaObj.position.copy(WORLD_POINTS.ramaStart);
          resolveObstacles(ramaObj.position, 0.55);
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

// Projectiles (arrows from Rama, Lakshmana glowing golden arrows, or Archer)
function spawnArrow(origin, dir, fromPlayer, damage, isCompanion = false) {
  let mesh;
  if (arrowTemplate) {
    mesh = arrowTemplate.clone(true);
    mesh.scale.setScalar(1.32);
  } else {
    mesh = new THREE.Mesh(
      new THREE.CylinderGeometry(0.032, 0.032, 1.15, 6),
      new THREE.MeshBasicMaterial({ color: fromPlayer ? '#ffe28f' : '#ff6f52' })
    );
    mesh.rotation.x = Math.PI / 2;
  }
  const wrap = new THREE.Group();
  wrap.position.copy(origin);
  wrap.add(mesh);

  // Add golden glowing core/trail halo for Lakshmana assist arrows (and subtle gleam on player arrows)
  if (isCompanion || fromPlayer) {
    const glow = new THREE.Mesh(
      new THREE.CylinderGeometry(0.065, 0.015, isCompanion ? 1.55 : 0.9, 6),
      new THREE.MeshBasicMaterial({
        color: isCompanion ? '#ffe57a' : '#ffcf6e',
        transparent: true,
        opacity: isCompanion ? 0.72 : 0.38,
        depthWrite: false,
      })
    );
    glow.rotation.x = Math.PI / 2;
    glow.position.z = isCompanion ? -0.35 : -0.15;
    wrap.add(glow);
  }

  wrap.lookAt(origin.clone().add(dir));
  scene.add(wrap);
  const vel = dir.clone().normalize().multiplyScalar(fromPlayer ? (isCompanion ? 38 : 44) : 21);
  projectiles.push({ mesh: wrap, vel, fromPlayer, isCompanion, damage, life: 3.0 });
}

function getTargetWaypoint() {
  if (state.mainStep === 0 && lakshmanaObj) return lakshmanaObj.position;
  if (state.mainStep === 1) return WORLD_POINTS.clearingGate;
  if (state.mainStep === 2) {
    const alive = enemies.find((e) => e.state !== 'dead' && e.state !== 'dying');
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
    const aliveCount = enemies.filter((e) => e.state !== 'dead' && e.state !== 'dying').length;
    el('quest-dist').textContent = `${dist}m${state.mainStep === 2 ? ` • ${aliveCount}/3` : ''}`;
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

// Aim helpers (with gentle auto-assist lock-on)
function findAimAssistTarget() {
  if (!ramaObj) return null;
  let best = null;
  let bestScore = Infinity;
  const camFwd = new THREE.Vector3(0, 0, -1).applyQuaternion(camera.quaternion).setY(0).normalize();
  for (const e of enemies) {
    if (e.state === 'dead' || e.state === 'dying') continue;
    const toE = e.obj.position.clone().sub(ramaObj.position);
    const dist = toE.length();
    if (dist > 36) continue;
    const dot = toE.setY(0).normalize().dot(camFwd);
    if (dot < 0.25) continue;
    const score = dist * (2.0 - dot);
    if (score < bestScore) {
      bestScore = score;
      best = e;
    }
  }
  return best;
}

function setAimState(on) {
  state.aiming = Boolean(on);
  state.aimCharge = 0;
  el('btn-aim').classList.toggle('held', state.aiming);
  el('crosshair').classList.toggle('hidden', !state.aiming);
  el('btn-cancel-aim').classList.toggle('hidden', !state.aiming);

  if (state.aiming) {
    const assist = findAimAssistTarget();
    state.lockedEnemy = assist;
    el('crosshair').classList.toggle('locked', Boolean(assist));
    if (assist && ramaObj) {
      const toE = assist.obj.position.clone().sub(ramaObj.position);
      state.yaw = Math.atan2(-toE.x, -toE.z);
    }
  } else {
    state.lockedEnemy = null;
    el('crosshair').classList.remove('locked');
  }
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
  state.invulnTimer = 0.44;
  const mv = computeMoveVector();
  if (mv.lengthSq() > 0.01) state.dodgeDir.copy(mv.normalize());
  else if (ramaObj) state.dodgeDir.set(Math.sin(ramaObj.rotation.y), 0, Math.cos(ramaObj.rotation.y));
  sfx.swing();
  if (ramaObj) emitSparks(ramaObj.position.clone().add(new THREE.Vector3(0, 0.4, 0)), '#e8d2ab', 6, 4.5);
}

function doMeleeOrFire() {
  if (state.mode !== 'playing' || state.attackCooldown > 0) return;
  if (state.aiming) {
    if (state.arrows <= 0) {
      showToast(t('hud.arrows', 'Arrows') + ': 0');
      return;
    }
    state.arrows--;
    state.attackCooldown = 0.36;
    const chargedBonus = state.aimCharge >= 0.7 ? 10 : 0;
    const origin = ramaObj.position.clone().add(new THREE.Vector3(0, 1.55, 0));
    let dir = new THREE.Vector3(0, 0, -1).applyQuaternion(camera.quaternion).normalize();
    if (state.lockedEnemy && state.lockedEnemy.state !== 'dead' && state.lockedEnemy.state !== 'dying') {
      const targetPt = state.lockedEnemy.obj.position.clone().add(new THREE.Vector3(0, 1.25, 0));
      dir = targetPt.sub(origin).normalize();
    }
    spawnArrow(origin, dir, true, 34 + chargedBonus, false);
    state.aimCharge = 0;
    sfx.bow();
    if (!state.reducedMotion) state.shake = 0.08;
    return;
  }

  // Melee arc with lunge + glowing ribbon
  if (state.stamina < 12) return;
  state.stamina -= 12;
  state.attackCooldown = 0.42;
  slashTimer = 0.24;
  state.meleeLunge = 0.2;
  slashGroup.position.copy(ramaObj.position).add(new THREE.Vector3(0, 1.2, 0));
  slashGroup.rotation.y = ramaObj.rotation.y - Math.PI * 0.55;
  sfx.swing();

  const fwd = new THREE.Vector3(Math.sin(ramaObj.rotation.y), 0, Math.cos(ramaObj.rotation.y));
  addMoveSafe(ramaObj.position, fwd.x * 0.78, fwd.z * 0.78, 0.55);

  let hitAny = false;
  enemies.forEach((e) => {
    if (e.state === 'dead' || e.state === 'dying') return;
    const toE = e.obj.position.clone().sub(ramaObj.position);
    if (toE.length() < 4.3 && toE.normalize().dot(fwd) > 0.05) {
      damageEnemy(e, 26, 'melee', fwd);
      hitAny = true;
    }
  });
  if (hitAny && !state.reducedMotion) {
    state.hitstopTimer = 0.045;
  }
}

function setEnemyFlash(e, active) {
  e.mats.forEach(({ mat, baseEmissive, baseEmissiveInt }) => {
    if (!mat.emissive) return;
    if (active) {
      mat.emissive.setHex(0xffe0a8);
      mat.emissiveIntensity = 0.9;
    } else {
      mat.emissive.copy(baseEmissive);
      mat.emissiveIntensity = baseEmissiveInt;
    }
  });
}

function damageEnemy(e, amt, sourceKind = 'melee', hitDir = null) {
  if (e.state === 'dead' || e.state === 'dying') return;
  e.hp -= amt;
  e.hitFlash = 0.18;
  setEnemyFlash(e, true);
  if (e.state !== 'recover') e.state = 'chase';

  if (hitDir) {
    e.knockVel.set(hitDir.x * 6.5, 0, hitDir.z * 6.5);
  }
  const hitPos = e.obj.position.clone().add(new THREE.Vector3(0, 1.3, 0));
  emitSparks(hitPos, sourceKind === 'parry' ? '#8fffe0' : '#ffcf6b', sourceKind === 'parry' ? 14 : 9, 8.0);
  spawnDamagePopup(e.obj.position, sourceKind === 'parry' ? `PARRY! -${amt}` : `-${amt}`, sourceKind);
  sfx.hit();
  if (!state.reducedMotion) state.shake = Math.max(state.shake, sourceKind === 'parry' ? 0.2 : 0.13);

  if (e.hp <= 0) {
    e.hp = 0;
    e.state = 'dying';
    e.deathTimer = 0.95;
    e.telegraphRing.visible = false;
    e.mats.forEach(({ mat }) => {
      mat.transparent = true;
      mat.needsUpdate = true;
    });
    if (state.lockedEnemy === e) {
      state.lockedEnemy = null;
      el('crosshair').classList.remove('locked');
    }
    state.defeatedCount++;
    state.arrows = Math.min(30, state.arrows + 4);
    emitSparks(hitPos, '#f5c26b', 14, 6.0);
    showToast(`${t(e.nameKey)} defeated (+4 Arrows)`);
    if (state.mainStep === 2 && enemies.every((en) => en.state === 'dead' || en.state === 'dying')) {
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
  if (ramaObj) {
    emitSparks(ramaObj.position.clone().add(new THREE.Vector3(0, 1.0, 0)), '#8de6b2', 12, 5.2);
    spawnDamagePopup(ramaObj.position, '+45', 'heal');
  }
  showToast('+45 ' + t('hud.health', 'Prana'));
}

function damagePlayer(amt, fromEnemy) {
  if (state.invulnTimer > 0) return;
  if (state.guarding) {
    if (state.guardTimer < 0.45 && fromEnemy) {
      sfx.parry();
      if (!state.reducedMotion) state.hitstopTimer = 0.045;
      showToast(t('action.parry', 'Parry!'));
      fromEnemy.timer = 1.25;
      fromEnemy.state = 'recover';
      fromEnemy.telegraphRing.visible = false;
      const away = fromEnemy.obj.position.clone().sub(ramaObj.position).setY(0).normalize();
      damageEnemy(fromEnemy, 18, 'parry', away);
      if (!state.reducedMotion) state.shake = 0.2;
      return;
    }
    amt = Math.round(amt * 0.35);
    sfx.block();
    if (ramaObj) {
      emitSparks(ramaObj.position.clone().add(new THREE.Vector3(0, 1.25, 0)), '#ffd98a', 8, 6.0);
      spawnDamagePopup(ramaObj.position, 'BLOCKED', 'block');
    }
  } else {
    sfx.hit();
    state.hurtFlash = 0.30;
    state.ramaRecoil = 0.22;
    if (ramaObj) spawnDamagePopup(ramaObj.position, `-${amt}`, 'player');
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
    shrineDiyaLights.forEach((d) => {
      d.lit = true;
      d.light.intensity = 8.5;
      d.flame.visible = true;
      emitSparks(d.flame.position, '#ffbe55', 6, 4.0);
    });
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
    altarDiyaLights.forEach((d) => {
      d.lit = true;
      d.light.intensity = 10.5;
      d.flame.visible = true;
      emitSparks(d.flame.position, '#ffd98a', 8, 5.0);
    });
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
  if (e.code === 'KeyF') setAimState(!state.aiming);
  if (e.code === 'KeyG') { state.guarding = true; state.guardTimer = 0; }
  if (e.code === 'Escape') {
    if (state.aiming) setAimState(false);
    else openSettings();
  }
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
  if (e.button === 2) { setAimState(true); return; }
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
  if (e.button === 2) setAimState(false);
  mouseDragging = false;
});
canvas.addEventListener('contextmenu', (e) => e.preventDefault());

// HUD Buttons (including clear Cancel Aim pill!)
el('btn-attack').addEventListener('pointerdown', (e) => { e.preventDefault(); ensureAudio(); doMeleeOrFire(); });
el('btn-jump').addEventListener('pointerdown', (e) => { e.preventDefault(); ensureAudio(); doJump(); });
el('btn-dodge').addEventListener('pointerdown', (e) => { e.preventDefault(); ensureAudio(); doDodge(); });
el('btn-heal').addEventListener('pointerdown', (e) => { e.preventDefault(); ensureAudio(); doHeal(); });
el('btn-interact').addEventListener('pointerdown', (e) => { e.preventDefault(); ensureAudio(); doInteract(); });
el('btn-aim').addEventListener('pointerdown', (e) => {
  e.preventDefault();
  ensureAudio();
  if (state.aiming) doMeleeOrFire();
  else setAimState(true);
});
el('btn-cancel-aim').addEventListener('pointerdown', (e) => {
  e.preventDefault();
  setAimState(false);
});
el('btn-guard').addEventListener('pointerdown', (e) => {
  e.preventDefault();
  ensureAudio();
  state.guarding = true;
  state.guardTimer = 0;
  el('btn-guard').classList.add('held');
});
window.addEventListener('pointerup', () => {
  state.guarding = false;
  el('btn-guard').classList.remove('held');
});

// Portrait rotate tip dismiss
const btnDismissRotate = el('btn-dismiss-rotate');
if (btnDismissRotate) {
  btnDismissRotate.addEventListener('click', () => {
    el('portrait-tip')?.classList.add('dismissed');
  });
}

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
  updateAmbienceGain();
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
  updateAmbienceGain();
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
  setAimState(false);
  el('settings-modal').classList.add('hidden');
  el('hud').classList.add('hidden');
  el('menu-screen').classList.remove('hidden');
  el('menu-screen').classList.add('active');
  state.mode = 'menu';
  updateAmbienceGain();
});
el('opt-graphics').addEventListener('change', (e) => { applyGraphicsProfile(e.target.value); saveGame(false); });
el('opt-sensitivity').addEventListener('input', (e) => { state.sensitivity = Number(e.target.value); saveGame(false); });
el('opt-hud-scale').addEventListener('input', (e) => {
  state.hudScale = Number(e.target.value);
  document.documentElement.style.setProperty('--hud-scale', String(state.hudScale));
  saveGame(false);
});
el('opt-audio').addEventListener('change', (e) => {
  state.audioEnabled = e.target.checked;
  if (state.audioEnabled) ensureAudio();
  updateAmbienceGain();
  saveGame(false);
});
el('opt-reduced-motion').addEventListener('change', (e) => { state.reducedMotion = e.target.checked; saveGame(false); });

document.querySelectorAll('.pill[data-lang]').forEach((btn) => {
  btn.addEventListener('click', () => {
    state.lang = btn.dataset.lang;
    applyLocaleUI();
    saveGame(false);
  });
});

function resetEnemies() {
  enemies.forEach((e) => {
    e.hp = e.maxHp;
    e.state = 'idle';
    e.timer = 0;
    e.deathTimer = 0;
    e.hitFlash = 0;
    e.knockVel.set(0, 0, 0);
    e.obj.visible = true;
    e.obj.position.copy(e.home);
    e.obj.rotation.set(0, 0, 0);
    e.obj.scale.copy(e.baseScale);
    e.telegraphRing.visible = false;
    setEnemyFlash(e, false);
    e.mats.forEach(({ mat, baseOpacity }) => {
      mat.opacity = baseOpacity;
      mat.transparent = baseOpacity < 1;
      mat.needsUpdate = true;
    });
  });
}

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
  setAimState(false);
  shrineDiyaLights.forEach((d) => { d.lit = false; d.light.intensity = 0; d.flame.visible = false; });
  altarDiyaLights.forEach((d) => { d.lit = false; d.light.intensity = 0; d.flame.visible = false; });
  if (ramaObj) {
    ramaObj.position.copy(WORLD_POINTS.ramaStart);
    ramaObj.rotation.set(0, Math.PI, 0);
    ramaObj.scale.copy(ramaBaseScale);
  }
  if (lakshmanaObj) {
    lakshmanaObj.position.copy(WORLD_POINTS.lakshmanaStart);
    lakshmanaObj.rotation.set(0, Math.PI, 0);
    lakshmanaObj.scale.copy(lakshmanaBaseScale);
  }
  resetEnemies();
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
  if (state.mainStep >= 3) {
    enemies.forEach((e) => { e.state = 'dead'; e.obj.visible = false; e.telegraphRing.visible = false; });
  } else {
    resetEnemies();
  }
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
  updateAmbienceGain();
  showDialogue('char.lakshmana', 'dlg.lakshmana.intro_01', 5.0);
  updateQuestBanner();
}
el('btn-play').addEventListener('click', () => startNewGame(false));
el('btn-continue').addEventListener('click', continueSavedGame);
el('btn-skip-cinema').addEventListener('click', enterPlaying);
el('btn-explore-free').addEventListener('click', () => {
  el('complete-modal').classList.add('hidden');
  el('hud').classList.remove('hidden');
  state.mode = 'playing';
});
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
  enemies.forEach((e) => { if (e.state !== 'dead' && e.state !== 'dying') dot(e.obj.position, '#ff5945', 3.2); });
  const wp = getTargetWaypoint();
  if (wp) dot(wp, '#ffe073', 4.5);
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
  const rawDt = Math.min(0.05, (now - lastTime) / 1000);
  lastTime = now;
  const elapsed = now * 0.001;

  // Hitstop freeze pauses world simulation briefly for crisp combat punch
  let dt = rawDt;
  if (state.hitstopTimer > 0) {
    state.hitstopTimer -= rawDt;
    dt = rawDt * 0.12;
  }

  // Animated shader uniforms
  riverUniforms.uTime.value = elapsed;
  riverUniforms.uFogDensity.value = scene.fog.density;
  waterfallUniforms.uTime.value = elapsed;
  waterfallUniforms.uFogDensity.value = scene.fog.density;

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

  // Update pooled spark particles
  for (let i = 0; i < SPARK_POOL_SIZE; i++) {
    const s = sparkPool[i];
    if (!s.mesh.visible) continue;
    s.life -= rawDt;
    if (s.life <= 0) {
      s.mesh.visible = false;
      continue;
    }
    s.vel.y -= 16 * rawDt;
    s.mesh.position.addScaledVector(s.vel, rawDt);
    s.mesh.rotation.x += rawDt * 9;
    s.mesh.rotation.y += rawDt * 7;
    s.mat.opacity = s.life / s.maxLife;
  }

  // Waypoint beacon pulse
  const wp = getTargetWaypoint();
  if (wp && state.mode === 'playing') {
    beaconGroup.visible = true;
    beaconGroup.position.set(wp.x, getGroundY(wp.x, wp.z, wp.y), wp.z);
    beaconRing.scale.setScalar(1 + Math.sin(elapsed * 4) * 0.14);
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
    camera.position.set(
      THREE.MathUtils.lerp(42, -5.5, p),
      THREE.MathUtils.lerp(22, 6.2, p),
      THREE.MathUtils.lerp(-78, 34, p)
    );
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
  state.hurtFlash = Math.max(0, state.hurtFlash - rawDt);
  state.ramaRecoil = Math.max(0, state.ramaRecoil - rawDt);
  state.meleeLunge = Math.max(0, state.meleeLunge - rawDt);
  state.landSquash = Math.max(0, state.landSquash - rawDt * 4.5);
  state.shake = Math.max(0, state.shake - rawDt * 1.25);

  if (hurtVignette) {
    hurtVignette.style.opacity = state.reducedMotion ? '0' : String(Math.min(1, state.hurtFlash * 3.0));
  }

  if (state.guarding) state.guardTimer += dt;
  else state.stamina = Math.min(state.maxStamina, state.stamina + 20 * dt);

  if (state.aiming) {
    state.aimCharge = Math.min(1, state.aimCharge + dt * 1.35);
    const ring = el('aim-charge-ring');
    if (ring) {
      ring.style.transform = `scale(${1.28 - state.aimCharge * 0.42})`;
      ring.style.opacity = String(0.35 + state.aimCharge * 0.65);
      ring.style.borderColor = state.aimCharge >= 0.7 ? '#ffef9c' : 'rgba(255, 198, 92, 0.85)';
    }
  }

  if (state.dialogueTimer > 0) {
    state.dialogueTimer -= rawDt;
    if (state.dialogueTimer <= 0) el('dialogue-box').classList.add('hidden');
  }
  if (state.toastTimer > 0) {
    state.toastTimer -= rawDt;
    if (state.toastTimer <= 0) el('toast').classList.add('hidden');
  }

  if (slashTimer > 0) {
    slashTimer -= rawDt;
    const tNorm = Math.max(0, slashTimer / 0.24);
    slashOuter.material.opacity = tNorm * 0.92;
    slashInner.material.opacity = tNorm * 0.78;
    slashGroup.rotation.y += rawDt * 13.5;
  } else {
    slashOuter.material.opacity = 0;
    slashInner.material.opacity = 0;
  }

  if (ramaObj) {
    guardAura.position.set(ramaObj.position.x, ramaObj.position.y + 0.35, ramaObj.position.z);
    guardAura.material.opacity = state.guarding ? (state.guardTimer < 0.45 ? 0.9 : 0.55) : 0;
    guardAura.material.color.set(state.guardTimer < 0.45 ? '#8fffe0' : '#ffd98a');
  }

  // Player Movement + Solid Collision + Procedural Animation
  let moveSpeedNorm = 0;
  if (ramaObj && state.mode === 'playing') {
    if (state.dodgeTimer > 0) {
      state.dodgeTimer -= dt;
      addMoveSafe(ramaObj.position, state.dodgeDir.x * 15 * dt, state.dodgeDir.z * 15 * dt, 0.55);
      moveSpeedNorm = 1.0;
    } else {
      const mv = computeMoveVector();
      const speed = state.aiming ? 4.8 : 9.4;
      if (mv.lengthSq() > 0.001) {
        addMoveSafe(ramaObj.position, mv.x * speed * dt, mv.z * speed * dt, 0.55);
        const targetRot = Math.atan2(mv.x, mv.z);
        ramaObj.rotation.y += Math.atan2(Math.sin(targetRot - ramaObj.rotation.y), Math.cos(targetRot - ramaObj.rotation.y)) * Math.min(1, dt * 11);
        moveSpeedNorm = Math.min(1, mv.length());
      } else if (state.aiming) {
        ramaObj.rotation.y = state.yaw + Math.PI;
      }
    }

    const groundY = getGroundY(ramaObj.position.x, ramaObj.position.z, ramaObj.position.y);
    state.wasGrounded = state.grounded;
    state.vy -= 22 * dt;
    ramaObj.position.y += state.vy * dt;
    if (ramaObj.position.y <= groundY) {
      if (!state.wasGrounded) {
        state.landSquash = 1.0;
        if (state.audioEnabled) sfx.step();
      }
      ramaObj.position.y = groundY;
      state.vy = 0;
      state.grounded = true;
    }

    // Procedural character animation (bob, sway, lean, dodge spin, jump stretch, landing squash, recoil)
    if (state.grounded && moveSpeedNorm > 0.08 && state.dodgeTimer <= 0) {
      state.walkPhase += dt * (state.aiming ? 7.5 : 11.5) * moveSpeedNorm;
      const sinStep = Math.sin(state.walkPhase);
      if (sinStep * state.lastStepSign < 0) {
        state.lastStepSign = sinStep >= 0 ? 1 : -1;
        if (state.audioEnabled) sfx.step();
      }
      if (!state.reducedMotion) {
        const bob = Math.abs(sinStep) * (state.aiming ? 0.07 : 0.14) * moveSpeedNorm;
        ramaObj.position.y += bob;
        ramaObj.rotation.z = sinStep * 0.045 * moveSpeedNorm;
        ramaObj.rotation.x = 0.07 * moveSpeedNorm + (state.meleeLunge > 0 ? 0.22 : 0) - (state.ramaRecoil > 0 ? 0.18 : 0);
      }
    } else if (state.dodgeTimer > 0 && !state.reducedMotion) {
      const p = 1 - state.dodgeTimer / 0.36;
      ramaObj.rotation.x = p * Math.PI * 1.1;
      ramaObj.rotation.z = 0;
    } else if (!state.reducedMotion) {
      ramaObj.rotation.z = THREE.MathUtils.lerp(ramaObj.rotation.z, 0, Math.min(1, dt * 12));
      const targetX = (state.meleeLunge > 0 ? 0.26 : 0) - (state.ramaRecoil > 0 ? 0.2 : 0);
      ramaObj.rotation.x = THREE.MathUtils.lerp(ramaObj.rotation.x, targetX, Math.min(1, dt * 12));
    }

    let sy = 1.0;
    let sxz = 1.0;
    if (!state.grounded) {
      sy = 1.0 + THREE.MathUtils.clamp(state.vy * 0.012, -0.06, 0.09);
      sxz = 1.0 / Math.sqrt(sy);
    } else if (state.landSquash > 0) {
      sy = 1.0 - state.landSquash * 0.14;
      sxz = 1.0 + state.landSquash * 0.08;
    }
    ramaObj.scale.set(ramaBaseScale.x * sxz, ramaBaseScale.y * sy, ramaBaseScale.z * sxz);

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
    if (state.shake > 0 && !state.reducedMotion) {
      camera.position.x += (Math.random() - 0.5) * state.shake;
      camera.position.y += (Math.random() - 0.5) * state.shake;
    }
    const lookTarget = ramaObj.position.clone().add(new THREE.Vector3(0, 1.85, 0)).addScaledVector(rightVec, shoulderOffset * 0.9);
    if (state.aiming) {
      if (state.lockedEnemy && state.lockedEnemy.state !== 'dead' && state.lockedEnemy.state !== 'dying') {
        lookTarget.copy(state.lockedEnemy.obj.position).add(new THREE.Vector3(0, 1.35, 0));
      } else {
        lookTarget.x -= Math.sin(state.yaw) * 14;
        lookTarget.z -= Math.cos(state.yaw) * 14;
        lookTarget.y -= Math.sin(state.pitch - 0.34) * 10;
      }
    }
    camera.lookAt(lookTarget);
  }

  // Lakshmana Companion AI (with procedural stride bob + glowing golden assist arrows)
  if (lakshmanaObj && ramaObj) {
    const desiredComp = ramaObj.position.clone().add(new THREE.Vector3(2.8, 0, 1.8));
    const distRama = lakshmanaObj.position.distanceTo(desiredComp);
    if (distRama > 3.5) {
      const dir = desiredComp.sub(lakshmanaObj.position);
      dir.y = 0;
      const spd = distRama > 14 ? 11.5 : 7.2;
      const nDir = dir.normalize();
      addMoveSafe(lakshmanaObj.position, nDir.x * spd * dt, nDir.z * spd * dt, 0.5);
      const baseY = getGroundY(lakshmanaObj.position.x, lakshmanaObj.position.z, lakshmanaObj.position.y);
      lakshmanaWalkPhase += dt * 10.5;
      lakshmanaObj.position.y = baseY + (state.reducedMotion ? 0 : Math.abs(Math.sin(lakshmanaWalkPhase)) * 0.12);
      lakshmanaObj.rotation.y = Math.atan2(nDir.x, nDir.z);
      if (!state.reducedMotion) lakshmanaObj.rotation.z = Math.sin(lakshmanaWalkPhase) * 0.04;
    } else if (!state.reducedMotion) {
      lakshmanaObj.rotation.z = THREE.MathUtils.lerp(lakshmanaObj.rotation.z, 0, Math.min(1, dt * 10));
    }

    const nearest = enemies.find((e) => e.state !== 'dead' && e.state !== 'dying' && e.obj.position.distanceTo(lakshmanaObj.position) < 24);
    if (nearest && state.mainStep >= 2) {
      el('companion-pill').textContent = t('hud.companion_status_assist');
      lakshmanaArrowCd -= dt;
      if (lakshmanaArrowCd <= 0) {
        lakshmanaArrowCd = 2.3;
        const origin = lakshmanaObj.position.clone().add(new THREE.Vector3(0, 1.5, 0));
        const aimDir = nearest.obj.position.clone().add(new THREE.Vector3(0, 1.2, 0)).sub(origin);
        lakshmanaObj.rotation.y = Math.atan2(aimDir.x, aimDir.z);
        spawnArrow(origin, aimDir, true, 14, true);
        emitSparks(origin, '#ffe57a', 5, 3.8);
      }
    } else {
      el('companion-pill').textContent = t(distRama > 12 ? 'hud.companion_status_recover' : 'hud.companion_status_follow');
    }
  }

  // Enemy AI + Telegraph Ring + Cloned Hit Flash + Smooth Death Collapse/Fade
  let closestEnemy = null;
  let closestDist = 999;
  const amberCol = new THREE.Color('#f5a623');
  const crimsonCol = new THREE.Color('#ff2e22');

  enemies.forEach((e) => {
    if (e.state === 'dead' || !ramaObj) return;

    if (e.state === 'dying') {
      e.deathTimer -= rawDt;
      const p = 1 - Math.max(0, e.deathTimer / 0.95);
      e.obj.rotation.x = p * (Math.PI * 0.48);
      const baseY = getGroundY(e.obj.position.x, e.obj.position.z, e.home.y);
      e.obj.position.y = baseY - p * 0.25;
      e.mats.forEach(({ mat, baseOpacity }) => {
        mat.opacity = Math.max(0, baseOpacity * (1 - p));
      });
      if (e.deathTimer <= 0) {
        e.state = 'dead';
        e.obj.visible = false;
      }
      return;
    }

    // Apply decaying knockback
    if (e.knockVel.lengthSq() > 0.04) {
      addMoveSafe(e.obj.position, e.knockVel.x * dt, e.knockVel.z * dt, 0.55);
      e.knockVel.multiplyScalar(Math.pow(0.02, dt));
    }

    const toP = ramaObj.position.clone().sub(e.obj.position);
    const dist = Math.hypot(toP.x, toP.z);
    if (dist < closestDist && dist < 24) { closestDist = dist; closestEnemy = e; }
    e.attackCd = Math.max(0, e.attackCd - dt);

    if (e.state === 'idle' && dist < 22) e.state = 'chase';

    if (e.state === 'chase') {
      e.telegraphRing.visible = false;
      e.obj.rotation.y = Math.atan2(toP.x, toP.z);
      e.obj.rotation.x = THREE.MathUtils.lerp(e.obj.rotation.x, 0, Math.min(1, dt * 8));
      e.obj.scale.copy(e.baseScale);
      if (dist > e.range * 0.9) {
        const dir = new THREE.Vector3(toP.x, 0, toP.z).normalize();
        addMoveSafe(e.obj.position, dir.x * e.speed * dt, dir.z * e.speed * dt, 0.55);
        e.walkPhase += dt * (e.id === 'brute' ? 7.2 : 10.2);
        const by = getGroundY(e.obj.position.x, e.obj.position.z, e.home.y);
        e.obj.position.y = by + (state.reducedMotion ? 0 : Math.abs(Math.sin(e.walkPhase)) * 0.11);
        if (!state.reducedMotion) e.obj.rotation.z = Math.sin(e.walkPhase) * 0.05;
      } else if (e.attackCd <= 0) {
        e.state = 'windup';
        e.timer = e.windup;
        e.telegraphRing.visible = true;
      }
    } else if (e.state === 'windup') {
      e.timer -= dt;
      e.obj.rotation.y = Math.atan2(toP.x, toP.z);
      const p = THREE.MathUtils.clamp(1 - e.timer / e.windup, 0, 1);
      // Crisp ground parry telegraph ring grows & shifts amber -> crimson
      e.telegraphRing.visible = true;
      e.telegraphRing.position.set(e.obj.position.x, e.obj.position.y + 0.18, e.obj.position.z);
      e.telegraphRing.scale.setScalar(0.8 + p * 1.1);
      e.telegraphMat.color.lerpColors(amberCol, crimsonCol, p);
      e.telegraphMat.opacity = 0.45 + p * 0.5;
      if (!state.reducedMotion) {
        e.obj.rotation.x = -p * 0.22; // windup lean back
      }
      e.obj.scale.set(e.baseScale.x * (1 + p * 0.05), e.baseScale.y * (1 + p * 0.06), e.baseScale.z * (1 + p * 0.05));

      if (e.timer <= 0) {
        e.telegraphRing.visible = false;
        e.obj.scale.copy(e.baseScale);
        e.obj.rotation.x = 0.24; // follow-through lunge
        if (e.id === 'archer') {
          spawnArrow(e.obj.position.clone().add(new THREE.Vector3(0, 1.5, 0)), toP.add(new THREE.Vector3(0, 1.1, 0)), false, e.damage, false);
        } else if (dist < e.range + 1.25) {
          damagePlayer(e.damage, e);
        }
        e.attackCd = 1.45;
        e.state = 'recover';
        e.timer = 0.52;
      }
    } else if (e.state === 'recover') {
      e.telegraphRing.visible = false;
      e.timer -= dt;
      e.obj.rotation.x = THREE.MathUtils.lerp(e.obj.rotation.x, 0, Math.min(1, dt * 8));
      if (e.timer <= 0) e.state = 'chase';
    }

    if (e.hitFlash > 0) {
      e.hitFlash -= rawDt;
      if (e.hitFlash <= 0) setEnemyFlash(e, false);
      else if (!state.reducedMotion) e.obj.rotation.x = -0.18;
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
    p.vel.y -= (p.isCompanion ? 6.0 : 9.2) * dt;
    p.mesh.position.addScaledVector(p.vel, dt);
    p.mesh.lookAt(p.mesh.position.clone().add(p.vel));
    let hit = false;
    if (p.fromPlayer) {
      for (const e of enemies) {
        if (e.state === 'dead' || e.state === 'dying') continue;
        if (p.mesh.position.distanceTo(e.obj.position.clone().add(new THREE.Vector3(0, 1.15, 0))) < 1.6) {
          damageEnemy(e, p.damage, 'bow', p.vel.clone().setY(0).normalize());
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
  hudTick += rawDt;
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
  if ('serviceWorker' in navigator) {
    navigator.serviceWorker.register('./sw.js').catch(() => {});
  }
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
