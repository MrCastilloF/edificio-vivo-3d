/* ==========================================================================
   EDIFICIO VIVO · Visor Three.js de la maqueta arquitectónica
   Escena GLB elaborada en Blender · narrativa e iluminación en el navegador
   ========================================================================== */
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';

const $ = (s, root = document) => root.querySelector(s);
const $$ = (s, root = document) => [...root.querySelectorAll(s)];
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const lerp = (a, b, t) => a + (b - a) * t;
const easeIO = t => t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

const W = 15.6, D = 9.6, FLOOR_H = 3.38, MAX_SPREAD = 1.07;
const CLOUD_BASE = new THREE.Vector3(10.9, 28.5, -1.15);

const FLOORS = [
  { name: 'Acceso y recepción', short: 'Acceso', meta: 'Planta baja · punto de entrada', tone: 'coral',
    text: 'Recibidor, sala de espera y sala técnica. El FortiGate-100F se representa en este nivel como nodo de borde que reúne el tránsito del edificio.',
    tags: ['Recepción', 'Sala técnica', 'FortiGate-100F'] },
  { name: 'Administración', short: 'Administración', meta: 'Equipos · reuniones · gestión', tone: 'cyan',
    text: 'Puestos de trabajo, mesa de reunión y mobiliario de archivo. Las pantallas y las luminarias cálidas dan vida a la capa colaborativa.',
    tags: ['Puestos de trabajo', 'Sala de reunión', 'Pantallas'] },
  { name: 'Consultorios', short: 'Consultorios', meta: 'Atención · acompañamiento', tone: 'coral',
    text: 'Cuatro consultorios con camillas, escritorios y divisiones de vidrio translúcido. La luz cálida frente al acento coral separa cada espacio.',
    tags: ['4 consultorios', 'Vidrio traslúcido', 'Atención'] },
  { name: 'Laboratorio clínico', short: 'Laboratorio', meta: 'Análisis · precisión', tone: 'cyan',
    text: 'Mesones, analizadores, gradillas y muestras. El turquesa distingue el flujo técnico y conecta visualmente con la capa de datos del edificio.',
    tags: ['Mesones', 'Analizadores', 'Muestras'] },
  { name: 'Educación y bienestar', short: 'Educación', meta: 'Auditorio · encuentros', tone: 'amber',
    text: 'Un auditorio con escenario, gran pantalla y zona de café. Un nivel para compartir conocimiento y encontrarse alrededor de una idea.',
    tags: ['Auditorio', 'Pantalla', 'Zona de café'] },
  { name: 'Centro de datos', short: 'Centro de datos', meta: 'NOC · racks · azotea', tone: 'cyan',
    text: 'Sala de racks, videowall de operaciones y mesa de diagnóstico. Arriba, la azotea suma pérgola, huerto, paneles solares y una antena.',
    tags: ['7 racks', 'NOC', 'Azotea verde'] }
];

const STAGES = [
  { id: 'edificio', label: 'Edificio', step: 'El edificio', stepSub: 'Arquitectura en una sola mirada', tourSub: 'Visión de conjunto',
    tag: 'VISIÓN GENERAL', title: 'El edificio completo', tone: 'cyan',
    text: 'Una torre de seis niveles contada en capas: arquitectura, interiores y tecnología. Arrastra la separación para abrirla como una maqueta viva y observa cómo se ilumina cada piso.',
    tags: ['6 niveles', 'Corte isométrico', 'Maqueta conceptual'], foot: 'Arrastra para orbitar · rueda para acercar',
    explode: .52, selected: null, camera: 'hero' },
  { id: 'capas', label: 'Niveles', step: 'Seis niveles', stepSub: 'Cada piso, una escena distinta', tourSub: 'Lectura en capas',
    tag: 'ARQUITECTURA EN CAPAS', title: 'Seis niveles, una lectura en capas', tone: 'cyan',
    text: 'La separación vertical convierte el edificio en una maqueta de explora: acceso, administración, consultorios, laboratorio, auditorio y centro de datos. Selecciona un nivel para aislarlo.',
    tags: ['Separación vertical', 'Interiores a la vista', 'Selección por piso'], foot: 'Elige un nivel en la lista o directamente sobre la escena',
    explode: .94, selected: null, camera: 'layers' },
  { id: 'nucleo', label: 'Núcleo', step: 'El núcleo', stepSub: 'FortiGate-100F · sala técnica', tourSub: 'El nodo de borde',
    tag: 'CAPA FORTINET', title: 'El núcleo: FortiGate-100F', tone: 'coral',
    text: 'En la sala técnica del nivel 01, el FortiGate-100F concentra el tránsito del edificio. La suscripción base está asociada a este equipo por doce meses y aporta un cupo de 1 GB/día.',
    tags: ['FortiGate-100F', 'Suscripción base', '12 meses'], foot: 'Clic en el núcleo para volver · el flujo es ilustrativo',
    explode: .55, selected: 0, camera: 'core' },
  { id: 'flujo', label: 'Flujo', step: 'El flujo', stepSub: 'De cada piso al borde de red', tourSub: 'El viaje de los eventos',
    tag: 'FLUJO DE INFORMACIÓN', title: 'Los eventos viajan por el edificio', tone: 'cyan',
    text: 'La animación representa cómo los eventos de los pisos convergen en el núcleo de red y ascienden hacia la nube. Es una visualización conceptual: no muestra métricas ni tráfico real.',
    tags: ['Flujos ilustrativos', 'FortiGate → Nube', 'Tiempo real simulado'], foot: 'Activa o pausa los flujos desde Exploración',
    explode: .78, selected: null, camera: 'flow' },
  { id: 'nube', label: 'Nube', step: 'La nube', stepSub: 'FortiAnalyzer Cloud · visibilidad centralizada', tourSub: 'FortiAnalyzer Cloud',
    tag: 'FORTIANALYZER CLOUD', title: 'Visibilidad centralizada en la nube', tone: 'cyan',
    text: 'FortiAnalyzer Cloud recibe los logs y los convierte en información consultable. Con la suscripción base y el add-on, el alcance suma 6 GB/día; la retención por defecto es de 3 meses para analítica y 12 meses para archivo.',
    tags: ['FortiAnalyzer Cloud', '6 GB/día', 'Retención 3 m / 12 m'], foot: 'El alcance técnico se detalla en el panel derecho',
    explode: .52, selected: null, camera: 'cloud' }
];
const DURATIONS = [6500, 7500, 9000, 9500, 10000];

const state = {
  stage: 0, selectedFloor: null, hoveredFloor: null,
  targetExplode: STAGES[0].explode, explode: STAGES[0].explode,
  flowsWanted: true, glassWanted: false,
  labelsVisible: true, playing: false, ready: false
};

let renderer, scene, camera, controls, composer, bloom;
let model, floorRoots = [], floorMaterials = [], fgtAnchor, fgtMesh;
let cloudGroup, glassShell, glassEdges, glassMat, glassLineMat;
let feederLines = [], feederCurves = [], feederPoints = null, feederPositions = null, logCurve, logLine, logBeam, logPoints = null, logPositions = null;
let groundRings = [], motes = null;
let cameraTween = null, tourStart = 0, lastFrame = performance.now(), frameCounter = 30, lastFpsTime = performance.now(), fps = 60;
let ripples = [];

const gl = { feederCount: 15, logCount: 26 };
const labelsLayer = $('#labels');
const floorListEl = $('#floorList');
const timelineEl = $('#timeline');
const floorButtons = [];
const floorPins = [];
const labelAnchors = [];
let cloudLabelEl, hotspotLabelEl;

// ---------------------------------------------------------------------------
// Texturas procedurales (sin peticiones externas)
// ---------------------------------------------------------------------------
function makeGlowTexture(size = 128) {
  const cv = document.createElement('canvas'); cv.width = cv.height = size;
  const ctx = cv.getContext('2d');
  const g = ctx.createRadialGradient(size / 2, size / 2, 0, size / 2, size / 2, size / 2);
  g.addColorStop(0, 'rgba(255,255,255,1)');
  g.addColorStop(.16, 'rgba(255,255,255,.95)');
  g.addColorStop(.38, 'rgba(255,255,255,.42)');
  g.addColorStop(.72, 'rgba(255,255,255,.08)');
  g.addColorStop(1, 'rgba(255,255,255,0)');
  ctx.fillStyle = g; ctx.fillRect(0, 0, size, size);
  const tex = new THREE.CanvasTexture(cv);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}
const glowTexture = makeGlowTexture();

function makeGlowSprite(color, size, opacity = .55) {
  const mat = new THREE.SpriteMaterial({ map: glowTexture, color, transparent: true, opacity,
    blending: THREE.AdditiveBlending, depthWrite: false, depthTest: true });
  const sp = new THREE.Sprite(mat); sp.scale.setScalar(size); sp.renderOrder = 2; return sp;
}

// ---------------------------------------------------------------------------
// DOM: pisos y recorrido
// ---------------------------------------------------------------------------
FLOORS.forEach((f, i) => {
  const b = document.createElement('button');
  b.type = 'button'; b.className = 'floor-btn'; b.dataset.floor = i; b.dataset.tone = f.tone;
  b.setAttribute('aria-pressed', 'false');
  b.innerHTML = `<span class="num">${String(i + 1).padStart(2, '0')}</span>
    <span class="name"><strong>${f.name}</strong><small>${f.meta}</small></span><span class="dot"></span>`;
  b.addEventListener('click', () => { stopPlayback(); selectFloor(i); });
  floorListEl.appendChild(b); floorButtons.push(b);
});
STAGES.forEach((s, i) => {
  const b = document.createElement('button');
  b.type = 'button'; b.className = 'timeline-item'; b.dataset.stage = i;
  b.setAttribute('aria-label', `Etapa ${i + 1}: ${s.label}`);
  b.innerHTML = `<span class="t-num">${String(i + 1).padStart(2, '0')}</span>
    <span class="t-copy"><strong>${s.label}</strong><small>${s.tourSub}</small></span>`;
  b.addEventListener('click', () => { stopPlayback(); goToStage(i); });
  timelineEl.appendChild(b);
});

// ---------------------------------------------------------------------------
// Escena Three.js
// ---------------------------------------------------------------------------
function initThree() {
  const viewport = $('#viewport');
  const canvas = $('#scene');
  renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance', alpha: false, stencil: false });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, window.innerWidth < 700 ? 1.35 : 1.8));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.0;
  // Las sombras dinámicas se omiten a propósito: el look se resuelve con luz
  // ambiental, material emisivo y bloom, y se gana fluidez en gráficos integrados.
  renderer.shadowMap.enabled = false;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.setClearColor(0x050c14, 1);

  scene = new THREE.Scene();
  scene.background = new THREE.Color(0x050c14);
  scene.fog = new THREE.FogExp2(0x06111a, 0.0052);

  camera = new THREE.PerspectiveCamera(35, 1, .1, 240);
  camera.position.set(30, 27, 40);

  controls = new OrbitControls(camera, canvas);
  controls.enableDamping = true; controls.dampingFactor = .07;
  controls.enablePan = false; controls.rotateSpeed = .58; controls.zoomSpeed = .72;
  controls.minDistance = 7; controls.maxDistance = 94;
  controls.minPolarAngle = .18; controls.maxPolarAngle = 1.49;
  controls.target.set(1.8, 12.0, 0);
  controls.addEventListener('start', () => { cameraTween = null; if (state.playing) stopPlayback(); });

  // Iluminación de estudio: clave fría, relleno coral y contra luz turquesa.
  scene.add(new THREE.HemisphereLight(0xa9dcff, 0x0a1820, .95));
  scene.add(new THREE.AmbientLight(0x6da8bc, .27));
  const key = new THREE.DirectionalLight(0xe9f4ff, 1.72);
  key.position.set(16, 27, 20); key.castShadow = false;
  key.shadow.mapSize.set(2048, 2048); key.shadow.camera.left = -22; key.shadow.camera.right = 22;
  key.shadow.camera.top = 28; key.shadow.camera.bottom = -10; key.shadow.camera.near = 1; key.shadow.camera.far = 80;
  key.shadow.bias = -.0005; key.shadow.normalBias = .035;
  scene.add(key);
  const fill = new THREE.DirectionalLight(0x4cdcff, .58); fill.position.set(22, 10, 18); scene.add(fill);
  const rim = new THREE.DirectionalLight(0xa982ff, .30); rim.position.set(-18, 19, -20); scene.add(rim);
  const top = new THREE.DirectionalLight(0xffd7a2, .27); top.position.set(-5, 28, -8); scene.add(top);

  // Base y halo atmosférico.
  const ground = new THREE.Mesh(
    new THREE.CircleGeometry(62, 96),
    new THREE.MeshStandardMaterial({ color: 0x06101a, roughness: .36, metalness: .52 })
  );
  ground.rotation.x = -Math.PI / 2; ground.position.y = -.392; ground.receiveShadow = true; scene.add(ground);
  const grid = new THREE.GridHelper(112, 70, 0x36b5d0, 0x15516a);
  grid.position.y = -.386; grid.material.transparent = true; grid.material.opacity = .16; grid.material.depthWrite = false; scene.add(grid);

  [16.6, 19.4, 23.0].forEach((r, i) => {
    const m = new THREE.Mesh(new THREE.RingGeometry(r - .035, r + .035, 160),
      new THREE.MeshBasicMaterial({ color: i === 1 ? 0xff5d70 : 0x37d8f7, transparent: true, opacity: i === 1 ? .20 : .25,
        blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide }));
    m.rotation.x = -Math.PI / 2; m.position.y = -.375; m.userData.r = r; m.userData.base = m.material.opacity; scene.add(m); groundRings.push(m);
  });

  // Postproceso: bloom contenido sobre luz emisiva, sin lavar la arquitectura.
  composer = new EffectComposer(renderer);
  composer.addPass(new RenderPass(scene, camera));
  bloom = new UnrealBloomPass(new THREE.Vector2(innerWidth, innerHeight), .24, .46, .84);
  composer.addPass(bloom);
  composer.addPass(new OutputPass());

  resize();
  new ResizeObserver(resize).observe(viewport);
  window.addEventListener('resize', resize);
}

function resize() {
  if (!renderer) return;
  const el = $('#viewport'); const w = Math.max(1, el.clientWidth), h = Math.max(1, el.clientHeight);
  renderer.setSize(w, h, false); composer.setSize(w, h);
  camera.aspect = w / h; camera.updateProjectionMatrix();
  if (bloom) bloom.resolution.set(w, h);
}

// ---------------------------------------------------------------------------
// Carga del GLB y construcción de capas web
// ---------------------------------------------------------------------------
function loadBuilding() {
  const loader = new GLTFLoader();
  loader.load('./assets/modelo/edificio.glb', gltf => {
    model = gltf.scene; scene.add(model); model.updateMatrixWorld(true);
    model.traverse(o => {
      if (!o.isMesh) return;
      if (Array.isArray(o.material)) o.material = o.material[0];
      o.material = o.material.clone();
      o.castShadow = !o.material.transparent; o.receiveShadow = true;
      const m = o.material;
      if (m.name === 'MAT_Vidrio_Aqua' || m.name === 'MAT_Pantalla' || m.name === 'MAT_Glow_Cian') {
        o.castShadow = false;
      }
      o.userData.baseColor = m.color ? m.color.clone() : null;
      o.userData.baseEmissive = m.emissive ? m.emissive.clone() : null;
      if (m.emissiveIntensity) m.emissiveIntensity *= .56;
      o.userData.baseEmissiveIntensity = m.emissiveIntensity || 0;
      o.userData.baseOpacity = m.opacity;
      o.userData.dim = 1; o.userData.dimTarget = 1;
      if (m.transparent) { m.depthWrite = false; m.side = THREE.DoubleSide; }
    });
    for (let i = 0; i < 6; i++) {
      const r = model.getObjectByName(`NIVEL_0${i + 1}`);
      if (!r) throw new Error(`No se encontró NIVEL_0${i + 1}`);
      r.userData.baseY = r.position.y; r.userData.index = i; floorRoots.push(r);
    }
    fgtAnchor = model.getObjectByName('N1_ANCLA_FORTIGATE');
    fgtMesh = model.getObjectByName('N1_FORTIGATE_100F');
    if (!fgtAnchor) throw new Error('No se encontró el ancla del FortiGate-100F');

    // Materiales clonados por malla para atenuar pisos de forma independiente.
    floorRoots.forEach((root, i) => {
      const mats = [];
      root.traverse(o => { if (o.isMesh) mats.push({ mesh: o, mat: o.material, baseColor: o.userData.baseColor, baseEI: o.userData.baseEmissiveIntensity, baseOpacity: o.userData.baseOpacity }); });
      floorMaterials.push(mats);
    });

    createGlassShell();
    createCloud();
    createFlowSystem();
    createAtmosphere();
    createLabels();

    state.ready = true;
    applyExplodeInstant(state.targetExplode, false);
    applyStage(0, { instant: true, keepPlayback: true });
    glideCloud(true);
    $('#floorCount').textContent = '06';
    $('#loaderBar').style.width = '100%'; $('#loaderPct').textContent = '100 %';
    setTimeout(() => { const loader = $('#loader'); loader.classList.add('is-done'); loader.style.display = 'none'; }, 420);
    window.__DEMO__.ready = true;
  }, ev => {
    if (ev && ev.total) {
      const p = Math.min(90, Math.round(ev.loaded / ev.total * 90));
      $('#loaderBar').style.width = p + '%'; $('#loaderPct').textContent = p + ' %';
    }
  }, err => {
    console.error(err); $('#loader').classList.add('is-done'); $('#loader').style.display = 'none'; $('#errorBox').hidden = false;
  });
}

function createGlassShell() {
  const b = new THREE.Box3();
  for (const r of floorRoots) b.expandByObject(r);
  const c = b.getCenter(new THREE.Vector3()); const s = b.getSize(new THREE.Vector3());
  const geo = new THREE.BoxGeometry(s.x + .42, s.y - .18, s.z + .42);
  glassMat = new THREE.MeshPhysicalMaterial({ color: 0x66d8f6, emissive: 0x1e9fc5, emissiveIntensity: .26,
    roughness: .12, metalness: .16, clearcoat: 1, clearcoatRoughness: .08, transparent: true, opacity: 0, depthWrite: false, side: THREE.DoubleSide });
  glassShell = new THREE.Mesh(geo, glassMat); glassShell.position.set(c.x, c.y + .02, c.z); glassShell.renderOrder = 1; scene.add(glassShell);
  const eg = new THREE.EdgesGeometry(geo, 15);
  glassLineMat = new THREE.LineBasicMaterial({ color: 0x84edff, transparent: true, opacity: 0, depthWrite: false });
  glassEdges = new THREE.LineSegments(eg, glassLineMat); glassEdges.position.copy(glassShell.position); scene.add(glassEdges);
  glassShell.visible = glassEdges.visible = false;
}

function createCloud() {
  cloudGroup = new THREE.Group(); cloudGroup.position.copy(CLOUD_BASE); scene.add(cloudGroup);
  const halo = makeGlowSprite(0x39d8ff, 8.8, .13); halo.position.set(0, 0.2, 0); cloudGroup.add(halo);
  const mat = new THREE.MeshPhysicalMaterial({ color: 0xb4e9ff, emissive: 0x209fc9, emissiveIntensity: .30, roughness: .26, metalness: .34,
    clearcoat: .65, clearcoatRoughness: .18, transparent: true, opacity: .96 });
  const lobes = [
    [-1.72, -.12, .05, 1.12], [1.66, -.1, .12, 1.18], [-.83, .46, -.12, 1.22],
    [.58, .54, .05, 1.36], [1.1, .02, .42, 1.0], [-.1, -.18, .45, 1.38], [-1.25, -.34, .35, 1.0]
  ];
  const geo = new THREE.SphereGeometry(1, 28, 18);
  for (const [x, y, z, r] of lobes) {
    const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); m.scale.set(r * 1.08, r * .83, r); m.castShadow = false; cloudGroup.add(m);
  }
  // Aro orbital y nodos: lectura de servicio en la nube, no de hardware.
  const ringMat = new THREE.MeshBasicMaterial({ color: 0x48ddff, transparent: true, opacity: .58, blending: THREE.AdditiveBlending, depthWrite: false });
  const ring1 = new THREE.Mesh(new THREE.TorusGeometry(3.95, .028, 8, 128), ringMat); ring1.rotation.set(Math.PI / 2.25, 0, .12); cloudGroup.add(ring1);
  const ring2 = new THREE.Mesh(new THREE.TorusGeometry(4.65, .018, 8, 128), ringMat.clone()); ring2.material.opacity = .28; ring2.material.color.set(0xff6a80); ring2.rotation.set(Math.PI / 1.9, .28, -.25); cloudGroup.add(ring2);
  cloudGroup.userData.ring1 = ring1; cloudGroup.userData.ring2 = ring2;
  const orbitMat = new THREE.PointsMaterial({ color: 0xbef6ff, size: .22, map: glowTexture, transparent: true, opacity: .95, depthWrite: false, blending: THREE.AdditiveBlending, sizeAttenuation: true });
  const positions = new Float32Array(26 * 3);
  for (let i = 0; i < 26; i++) {
    const a = i * 2.399963, rr = 3.3 + (i % 4) * .44;
    positions[i * 3] = Math.cos(a) * rr; positions[i * 3 + 1] = ((i % 5) - 2) * .25; positions[i * 3 + 2] = Math.sin(a) * rr * .62;
  }
  const og = new THREE.BufferGeometry(); og.setAttribute('position', new THREE.BufferAttribute(positions, 3));
  const orbitals = new THREE.Points(og, orbitMat); cloudGroup.add(orbitals); cloudGroup.userData.orbitals = orbitals;
  const light = new THREE.PointLight(0x38d9ff, 9, 22, 2); light.position.set(0, 1.0, 2); cloudGroup.add(light);
}

function createFlowSystem() {
  const core = fgtAnchor.getWorldPosition(new THREE.Vector3());
  // Líneas de convergencia de los pisos hacia el núcleo.
  for (let i = 0; i < 6; i++) {
    const g = new THREE.BufferGeometry();
    const m = new THREE.LineBasicMaterial({ color: 0x4ddfff, transparent: true, opacity: .19, blending: THREE.AdditiveBlending, depthWrite: false });
    const line = new THREE.Line(g, m); line.frustumCulled = false; scene.add(line); feederLines.push(line);
  }
  feederPositions = new Float32Array(6 * gl.feederCount * 3); feederPoints = makePoints(feederPositions, 0x8ef2ff, .50); scene.add(feederPoints);

  // Corriente coral: logs del FortiGate hacia FortiAnalyzer Cloud.
  const target = cloudGroup.position.clone().add(new THREE.Vector3(-2.1, -1.95, .15));
  logCurve = new THREE.CubicBezierCurve3(core.clone().add(new THREE.Vector3(.1, .2, 0)),
    core.clone().add(new THREE.Vector3(3.6, 2.8, 1.6)),
    target.clone().add(new THREE.Vector3(-4.1, -5.3, 2.0)), target);
  const lg = new THREE.BufferGeometry().setFromPoints(logCurve.getPoints(80));
  logLine = new THREE.Line(lg, new THREE.LineBasicMaterial({ color: 0xff6b84, transparent: true, opacity: .72, blending: THREE.AdditiveBlending, depthWrite: false }));
  logLine.frustumCulled = false; scene.add(logLine);
  logBeam = new THREE.Mesh(new THREE.TubeGeometry(logCurve, 100, .048, 7, false),
    new THREE.MeshBasicMaterial({ color: 0xff5a76, transparent: true, opacity: .34, blending: THREE.AdditiveBlending, depthWrite: false }));
  logBeam.frustumCulled = false; scene.add(logBeam);
  logPositions = new Float32Array(gl.logCount * 3); logPoints = makePoints(logPositions, 0xff91a4, .56); scene.add(logPoints);
  rebuildFeederCurves();
}

function makePoints(positions, color, size) {
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(positions, 3));
  const m = new THREE.PointsMaterial({ color, size, map: glowTexture, transparent: true, opacity: .96, alphaTest: .02, depthWrite: false, blending: THREE.AdditiveBlending, sizeAttenuation: true });
  const p = new THREE.Points(g, m); p.frustumCulled = false; return p;
}

function rebuildFeederCurves() {
  if (!floorRoots.length) return;
  const core = fgtAnchor.getWorldPosition(new THREE.Vector3());
  feederCurves = [];
  for (let i = 0; i < 6; i++) {
    const root = floorRoots[i];
    const start = root.position.clone().add(new THREE.Vector3(6.55, 1.25, 3.45 + (i % 2) * .35));
    const mid = start.clone().lerp(core, .52); mid.x += 2.7 + i * .11; mid.y += .55 + i * .09; mid.z += 1.15;
    const curve = new THREE.QuadraticBezierCurve3(start, mid, core.clone().add(new THREE.Vector3(0, .08, .05)));
    feederCurves.push(curve);
    feederLines[i].geometry.setFromPoints(curve.getPoints(46));
    feederLines[i].geometry.attributes.position.needsUpdate = true;
  }
}

function createAtmosphere() {
  // Polvo luminoso muy leve: da profundidad sin competir con el edificio.
  const N = 110, pos = new Float32Array(N * 3);
  let seed = 7319; const rnd = () => { seed = (seed * 16807) % 2147483647; return (seed - 1) / 2147483646; };
  for (let i = 0; i < N; i++) { pos[i * 3] = (rnd() - .5) * 58; pos[i * 3 + 1] = rnd() * 36 + 1; pos[i * 3 + 2] = (rnd() - .5) * 48; }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  motes = new THREE.Points(g, new THREE.PointsMaterial({ color: 0x74dff7, size: .095, map: glowTexture, transparent: true, opacity: .3, depthWrite: false, blending: THREE.AdditiveBlending }));
  scene.add(motes);
}

// ---------------------------------------------------------------------------
// Etiquetas proyectadas
// ---------------------------------------------------------------------------
function createLabels() {
  FLOORS.forEach((f, i) => {
    const el = document.createElement('button'); el.type = 'button'; el.className = 'world-label floor-pin'; el.dataset.floor = i;
    el.innerHTML = `<span class="pin-num">${String(i + 1).padStart(2, '0')}</span><span class="pin-name">${f.short}</span>`;
    el.addEventListener('click', e => { e.stopPropagation(); stopPlayback(); selectFloor(i); });
    labelsLayer.appendChild(el);
    const holder = document.createElement('div'); holder.className = 'world-label floor-anchor'; holder.style.display = 'none'; holder.appendChild(el); labelsLayer.appendChild(holder);
    floorPins.push({ holder, btn: el });
  });
  hotspotLabelEl = document.createElement('button'); hotspotLabelEl.type = 'button'; hotspotLabelEl.className = 'world-label hotspot-label';
  hotspotLabelEl.innerHTML = `<span class="hot-dot"></span><span class="hot-text">FortiGate-100F</span>`;
  hotspotLabelEl.addEventListener('click', e => { e.stopPropagation(); stopPlayback(); goToStage(2); });
  labelsLayer.appendChild(hotspotLabelEl);
  cloudLabelEl = document.createElement('button'); cloudLabelEl.type = 'button'; cloudLabelEl.className = 'world-label hotspot-label cloud-label';
  cloudLabelEl.innerHTML = `<span class="hot-dot"></span><span class="hot-text">FortiAnalyzer Cloud</span>`;
  cloudLabelEl.addEventListener('click', e => { e.stopPropagation(); stopPlayback(); goToStage(4); });
  labelsLayer.appendChild(cloudLabelEl);
}

const _v = new THREE.Vector3();
function placeLabel(el, world, w, h, show = true, marginX = 24) {
  if (!show) { el.style.display = 'none'; return; }
  _v.copy(world).project(camera);
  const x = (_v.x * .5 + .5) * w, y = (-_v.y * .5 + .5) * h;
  const inside = _v.z > -1 && _v.z < 1 && x > -80 && x < w + 80 && y > -40 && y < h + 40;
  el.style.display = inside ? '' : 'none';
  const cx = clamp(x, marginX, w - marginX);
  el.style.transform = `translate3d(${cx.toFixed(1)}px,${y.toFixed(1)}px,0) translate(-50%,-50%)`;
}

function updateLabels() {
  if (!state.ready || !labelsLayer) return;
  const w = $('#viewport').clientWidth, h = $('#viewport').clientHeight;
  labelsLayer.classList.toggle('is-hidden', !state.labelsVisible);
  placeLabel(hotspotLabelEl, _fgProj.copy(fgtAnchorWorld).add(new THREE.Vector3(.0, .42, .1)), w, h, state.labelsVisible && (state.selectedFloor === null || state.selectedFloor === 0), Math.min(92, w * .24));
  hotspotLabelEl.classList.toggle('is-soft', state.selectedFloor !== null && state.selectedFloor !== 0);
  placeLabel(cloudLabelEl, _clProj.copy(cloudGroup.position).add(new THREE.Vector3(-.2, 2.9, 0)), w, h, state.labelsVisible, Math.min(108, w * .28));
  for (let i = 0; i < 6; i++) {
    const p = floorRoots[i].position.clone().add(new THREE.Vector3(W / 2 + .45, 1.55 + i * .02, 1.7));
    const active = state.selectedFloor === i || state.hoveredFloor === i;
    floorPins[i].btn.classList.toggle('is-active', state.selectedFloor === i || state.hoveredFloor === i);
    floorPins[i].btn.classList.toggle('is-dim', state.selectedFloor !== null && state.selectedFloor !== i && state.hoveredFloor !== i);
    placeLabel(floorPins[i].holder, p, w, h, state.labelsVisible, 22);
  }
}
const fgtAnchorWorld = new THREE.Vector3(), _fgProj = new THREE.Vector3(), _clProj = new THREE.Vector3();

// ---------------------------------------------------------------------------
// Estado, UI y cámara
// ---------------------------------------------------------------------------
function updateUI() {
  const selected = state.selectedFloor;
  let tag, index, title, text, tags, foot, tone;
  if (selected !== null && state.stage < 0) {
    const f = FLOORS[selected];
    tag = `NIVEL ${String(selected + 1).padStart(2, '0')}`; index = `${String(selected + 1).padStart(2, '0')} / 06`;
    title = f.name; text = f.text; tags = f.tags; foot = 'Vista enfocada · pulsa Vista general para volver'; tone = f.tone;
    $('#captionStep').textContent = `NIVEL ${String(selected + 1).padStart(2, '0')} / 06`;
    $('#captionTitle').textContent = f.name; $('#captionSub').textContent = f.meta;
  } else {
    const s = STAGES[state.stage];
    tag = s.tag; index = `${String(state.stage + 1).padStart(2, '0')} / 05`; title = s.title; text = s.text; tags = s.tags; foot = s.foot; tone = s.tone;
    $('#captionStep').textContent = index; $('#captionTitle').textContent = s.step; $('#captionSub').textContent = s.stepSub;
  }
  $('#storyTag').textContent = tag; $('#storyTag').className = 'story-tag' + (tone === 'coral' ? ' is-coral' : tone === 'amber' ? ' is-amber' : '');
  $('#storyIndex').textContent = index; $('#storyTitle').textContent = title; $('#storyText').textContent = text;
  $('#storyTags').innerHTML = tags.map(t => `<span>${t}</span>`).join('');
  $('#storyFoot').textContent = foot;
  $('#scopePanel').classList.toggle('is-hot', state.stage === 4 || selected === 0);
  floorButtons.forEach((b, i) => { const a = state.selectedFloor === i; b.classList.toggle('is-active', a); b.setAttribute('aria-pressed', String(a)); });
  floorPins.forEach((p, i) => p.btn.setAttribute('aria-pressed', String(state.selectedFloor === i)));
  $$('.timeline-item', timelineEl).forEach((b, i) => {
    b.classList.toggle('is-active', state.stage === i);
    b.classList.toggle('is-done', state.stage >= 0 && i < state.stage);
  });
  $('#tourState').textContent = state.playing ? `Recorrido automático · ${state.stage + 1} de 5` : 'Explora libremente';
}

function posFromTarget(target, dist, azDeg, elevDeg) {
  const az = THREE.MathUtils.degToRad(azDeg), el = THREE.MathUtils.degToRad(elevDeg);
  return new THREE.Vector3(target.x + dist * Math.cos(el) * Math.sin(az), target.y + dist * Math.sin(el), target.z + dist * Math.cos(el) * Math.cos(az));
}

function cameraFor(stageId) {
  if (stageId === 'hero') {
    const t = new THREE.Vector3(2.8, 14.25, 0);
    return { target: t, pos: posFromTarget(t, 61.0, 30, 22.5) };
  }
  if (stageId === 'layers') {
    const t = new THREE.Vector3(2.0, 15.3, -.2);
    return { target: t, pos: posFromTarget(t, 60.0, 30, 23.0) };
  }
  if (stageId === 'core') {
    const t = fgtAnchorWorld.clone().add(new THREE.Vector3(0, .22, .05));
    return { target: t, pos: posFromTarget(t, 15.7, 37, 19.0) };
  }
  if (stageId === 'flow') {
    const t = new THREE.Vector3(1.6, 15.6, -.3);
    return { target: t, pos: posFromTarget(t, 57.5, 22, 20.0) };
  }
  // cloud
  const t = cloudGroup.position.clone().add(new THREE.Vector3(-.25, .0, .1));
  return { target: t, pos: posFromTarget(t, 24.0, 22, 11.5) };
}

function floorCamera(i) {
  const y = floorRoots[i].position.y + (i === 5 ? 2.05 : 1.65);
  const t = new THREE.Vector3(.55, y, -.25);
  return { target: t, pos: posFromTarget(t, i === 5 ? 29.0 : 26.0, 33, i === 5 ? 15 : 18) };
}

function glideCamera(preset, instant = false) {
  if (instant || reducedMotion) {
    camera.position.copy(preset.pos); controls.target.copy(preset.target); controls.update(); cameraTween = null; return;
  }
  cameraTween = { p0: camera.position.clone(), t0: controls.target.clone(), p1: preset.pos.clone(), t1: preset.target.clone(), start: performance.now(), dur: 1650 };
}

function applyStage(i, opts = {}) {
  state.stage = i; state.selectedFloor = STAGES[i].selected;
  if (state.selectedFloor === null && STAGES[i].camera !== 'core') state.selectedFloor = null;
  state.targetExplode = STAGES[i].explode;
  if (opts.instant) state.explode = state.targetExplode;
  $('#explode').value = Math.round(state.targetExplode * 100); updateRangeDisplay();
  const c = cameraFor(STAGES[i].camera); glideCamera(c, !!opts.instant);
  updateUI();
  if (!opts.keepPlayback) { /* la reproducción la controla el llamador */ }
}
function goToStage(i) {
  applyStage(i, {});
}

function selectFloor(i) {
  state.selectedFloor = i; state.stage = -1;
  state.targetExplode = Math.max(state.targetExplode, .55);
  $('#explode').value = Math.round(state.targetExplode * 100); updateRangeDisplay();
  glideCamera(floorCamera(i)); updateUI();
}

function updateRangeDisplay() {
  const pct = Math.round(state.targetExplode * 100);
  $('#explodeValue').textContent = `${pct} %`;
  $('#explode').style.setProperty('--pct', `${pct}%`);
}

function applyExplodeInstant(v, rebuild = true) {
  state.explode = v;
  floorRoots.forEach((r, i) => { r.position.y = r.userData.baseY + i * v * MAX_SPREAD; });
  if (rebuild) rebuildFeederCurves();
}

function startPlayback() {
  if (!state.ready) return;
  state.playing = true; tourStart = performance.now();
  if (state.stage < 0) goToStage(0);
  else applyStage(state.stage, {});
  $('#btnPlay').setAttribute('aria-pressed', 'true'); $('#btnPlayText').textContent = 'Pausar recorrido'; updateUI();
}
function stopPlayback() {
  if (!state.playing) return;
  state.playing = false; $('#btnPlay').setAttribute('aria-pressed', 'false'); $('#btnPlayText').textContent = 'Reproducir recorrido';
  $('#tourProgress').style.width = '0%'; updateUI();
}
function togglePlayback() { state.playing ? stopPlayback() : startPlayback(); }

function resetView() {
  stopPlayback(); state.glassWanted = false; state.flowsWanted = true; state.labelsVisible = true;
  $('#toggleGlass').classList.remove('is-on'); $('#toggleGlass').setAttribute('aria-checked', 'false');
  $('#toggleFlows').classList.add('is-on'); $('#toggleFlows').setAttribute('aria-checked', 'true');
  labelsLayer.classList.remove('is-hidden'); goToStage(0);
}

// ---------------------------------------------------------------------------
// Controles DOM
// ---------------------------------------------------------------------------
$('#explode').addEventListener('input', e => {
  stopPlayback(); state.targetExplode = clamp(+e.target.value / 100, 0, 1); state.explode = state.targetExplode;
  updateRangeDisplay(); applyExplodeInstant(state.explode); updateUI();
});
$('#toggleFlows').addEventListener('click', e => {
  state.flowsWanted = !state.flowsWanted; e.currentTarget.classList.toggle('is-on', state.flowsWanted); e.currentTarget.setAttribute('aria-checked', String(state.flowsWanted));
});
$('#toggleGlass').addEventListener('click', e => {
  state.glassWanted = !state.glassWanted; e.currentTarget.classList.toggle('is-on', state.glassWanted); e.currentTarget.setAttribute('aria-checked', String(state.glassWanted));
  if (state.glassWanted) { stopPlayback(); state.targetExplode = 0; state.selectedFloor = null; state.stage = 0; $('#explode').value = 0; updateRangeDisplay(); applyExplodeInstant(0); glideCamera(cameraFor('hero')); updateUI(); }
});
$('#btnPlay').addEventListener('click', togglePlayback);
$('#btnReset').addEventListener('click', resetView);
window.addEventListener('keydown', e => {
  if (e.target && ['INPUT', 'TEXTAREA'].includes(e.target.tagName)) return;
  if (e.code === 'Space') { e.preventDefault(); togglePlayback(); }
  else if (e.key === 'Escape') resetView();
  else if (/^[1-5]$/.test(e.key)) { stopPlayback(); goToStage(+e.key - 1); }
  else if (e.key === 'ArrowRight') { stopPlayback(); goToStage(Math.min(4, Math.max(0, (state.stage < 0 ? 0 : state.stage) + 1))); }
  else if (e.key === 'ArrowLeft') { stopPlayback(); goToStage(Math.max(0, (state.stage < 0 ? 0 : state.stage) - 1)); }
});

// ---------------------------------------------------------------------------
// Raycasting sobre pisos y hover
// ---------------------------------------------------------------------------
const raycaster = new THREE.Raycaster(), pointer = new THREE.Vector2();
function rootFromObject(o) { while (o) { if (o.userData && typeof o.userData.piso === 'number') return o; o = o.parent; } return null; }
function pickFloor(clientX, clientY) {
  if (!state.ready) return null;
  const rect = renderer.domElement.getBoundingClientRect();
  pointer.x = ((clientX - rect.left) / rect.width) * 2 - 1; pointer.y = -((clientY - rect.top) / rect.height) * 2 + 1;
  raycaster.setFromCamera(pointer, camera);
  const hits = raycaster.intersectObjects(floorRoots, true);
  for (const h of hits) { const r = rootFromObject(h.object); if (r) return r.userData.index; }
  return null;
}
let pointerDown = null;
renderer?.domElement.addEventListener('pointermove', e => { /* se asigna tras initThree */ });
function bindPointer() {
  const canvas = renderer.domElement;
  canvas.addEventListener('pointerdown', e => { pointerDown = { x: e.clientX, y: e.clientY }; });
  canvas.addEventListener('pointermove', e => {
    if (e.pointerType === 'touch') return;
    const f = pickFloor(e.clientX, e.clientY); state.hoveredFloor = f; canvas.style.cursor = f !== null ? 'pointer' : 'grab';
  });
  canvas.addEventListener('pointerleave', () => { state.hoveredFloor = null; });
  canvas.addEventListener('pointerup', e => {
    if (pointerDown && Math.hypot(e.clientX - pointerDown.x, e.clientY - pointerDown.y) < 6 && state.ready) {
      const f = pickFloor(e.clientX, e.clientY);
      if (f !== null) { stopPlayback(); selectFloor(f); }
    }
    pointerDown = null;
  });
}

// ---------------------------------------------------------------------------
// Animación
// ---------------------------------------------------------------------------
function animate(now) {
  requestAnimationFrame(animate);
  const dt = Math.min(.05, (now - lastFrame) / 1000); lastFrame = now;
  const t = now / 1000;
  if (!state.ready) { if (composer) { controls.update(); composer.render(); } return; }

  // Tour guiado: cada etapa tiene su propia duración, el final reinicia el ciclo.
  if (state.playing) {
    const elapsed = now - tourStart, dur = DURATIONS[state.stage] || 8000;
    const frac = clamp(elapsed / dur, 0, 1);
    $('#tourProgress').style.width = (frac * 100).toFixed(1) + '%';
    if (elapsed >= dur) { const next = (state.stage + 1) % STAGES.length; tourStart = now; applyStage(next, {}); }
  }

  // Separación vertical suavizada; las líneas se recalculan cuando se mueve.
  const prev = state.explode;
  state.explode += (state.targetExplode - state.explode) * (1 - Math.exp(-dt * (reducedMotion ? 40 : 5.6)));
  if (Math.abs(state.explode - state.targetExplode) < .0002) state.explode = state.targetExplode;
  if (Math.abs(state.explode - prev) > .00001) {
    floorRoots.forEach((r, i) => { r.position.y = r.userData.baseY + i * state.explode * MAX_SPREAD; });
    rebuildFeederCurves();
  }
  model.updateMatrixWorld(true);
  fgtAnchor.getWorldPosition(fgtAnchorWorld);

  // La nube flota levemente y sus anillos giran con parsimonia.
  glideCloud(false, t);
  if (cloudGroup.userData.ring1) { cloudGroup.userData.ring1.rotation.z = t * .055; cloudGroup.userData.ring2.rotation.z = -.045 - t * .04; cloudGroup.userData.orbitals.rotation.y = t * .055; }

  // Fachada de vidrio: visible al compactar el edificio; se desvanece al separar.
  const gf = state.glassWanted ? clamp(1 - state.explode / .16, 0, 1) : 0;
  glassShell.visible = glassEdges.visible = gf > .002;
  glassMat.opacity = .105 * gf; glassLineMat.opacity = .32 * gf;

  // Atenuar pisos no seleccionados / destacar el hover.
  floorMaterials.forEach((arr, fi) => {
    let target = 1;
    if (state.selectedFloor !== null) target = fi === state.selectedFloor ? 1.08 : .31;
    else if (state.hoveredFloor !== null) target = fi === state.hoveredFloor ? 1.07 : .62;
    for (const item of arr) {
      item.mesh.userData.dim += (target - item.mesh.userData.dim) * Math.min(1, dt * 9);
      const d = item.mesh.userData.dim, mat = item.mat;
      const eff = clamp(d, 0, 1.08);
      if (item.baseColor) mat.color.copy(item.baseColor).multiplyScalar(Math.min(1, eff));
      if (mat.emissive && item.baseEmissive) {
        mat.emissive.copy(item.baseEmissive);
        mat.emissiveIntensity = item.baseEI * Math.min(1, eff);
      }
      if (item.baseOpacity !== undefined && mat.transparent && mat.name === 'MAT_Vidrio_Aqua') mat.opacity = item.baseOpacity * Math.min(1, eff);
    }
  });

  // Flujos: activos según interruptor. El coral siempre va del FortiGate a la nube.
  const showFlows = state.flowsWanted;
  feederPoints.visible = logPoints.visible = logLine.visible = logBeam.visible = showFlows;
  feederLines.forEach(l => { l.visible = showFlows; });
  if (showFlows) {
    const speed = reducedMotion ? .001 : .00013;
    let idx = 0;
    for (let si = 0; si < feederCurves.length; si++) {
      const curve = feederCurves[si];
      const visibleStream = state.selectedFloor === null || state.selectedFloor === si;
      feederLines[si].material.opacity = state.selectedFloor === null ? .50 : (visibleStream ? .82 : .055);
      feederLines[si].material.color.set(state.selectedFloor === si ? 0xff6077 : 0x4ddfff);
      for (let j = 0; j < gl.feederCount; j++, idx++) {
        if (!visibleStream) { feederPositions[idx * 3] = 0; feederPositions[idx * 3 + 1] = -999; feederPositions[idx * 3 + 2] = 0; continue; }
        let u = (t * speed * (1 + si * .035) + j / gl.feederCount + si * .103) % 1;
        const p = curve.getPoint(u); feederPositions[idx * 3] = p.x; feederPositions[idx * 3 + 1] = p.y; feederPositions[idx * 3 + 2] = p.z;
      }
    }
    feederPoints.geometry.attributes.position.needsUpdate = true;
    for (let j = 0; j < gl.logCount; j++) {
      const u = (t * speed * 1.17 + j / gl.logCount) % 1; const p = logCurve.getPoint(u);
      logPositions[j * 3] = p.x; logPositions[j * 3 + 1] = p.y; logPositions[j * 3 + 2] = p.z;
    }
    logPoints.geometry.attributes.position.needsUpdate = true;
    logLine.material.opacity = .64 + Math.sin(t * 2.2) * .09;
    logBeam.material.opacity = .30 + Math.sin(t * 2.2) * .06;
    logPoints.material.size = .60 + Math.sin(t * 2.6) * .065;
  }

  // Anillos del suelo respirando.
  groundRings.forEach((r, i) => { r.material.opacity = r.userData.base * (.68 + .28 * Math.sin(t * .65 + i * 1.3)); r.rotation.z = t * (i === 1 ? -.015 : .01); });
  if (motes) motes.rotation.y = t * .006;

  // Transición de cámara.
  if (cameraTween) {
    const k = clamp((now - cameraTween.start) / cameraTween.dur, 0, 1), e = easeIO(k);
    camera.position.lerpVectors(cameraTween.p0, cameraTween.p1, e);
    controls.target.lerpVectors(cameraTween.t0, cameraTween.t1, e);
    if (k >= 1) cameraTween = null;
  }
  controls.update();
  updateLabels();
  composer.render();
  frameCounter++;
  if (now - lastFpsTime > 900) { fps = Math.round(frameCounter * 1000 / (now - lastFpsTime)); frameCounter = 0; lastFpsTime = now; }
  window.__DEMO__.fps = fps;
}

function glideCloud(instant = false, t = 0) {
  if (!cloudGroup) return;
  const base = CLOUD_BASE;
  const y = base.y + Math.sin(t * .65) * .16;
  cloudGroup.position.y = y;
}

// ---------------------------------------------------------------------------
// Arranque y API de diagnóstico
// ---------------------------------------------------------------------------
window.__DEMO__ = {
  ready: false, fps: 60, version: '1.0',
  get state() { return state; },
  get floors() { return floorRoots.map(f => ({ name: f.userData.nombre, baseY: f.userData.baseY, y: f.position.y, children: f.children.length })); },
  setStage(i) { stopPlayback(); goToStage(i); },
  selectFloor(i) { stopPlayback(); selectFloor(i); },
  reset() { resetView(); },
  getRenderInfo() { return { calls: renderer.info.render.calls, triangles: renderer.info.render.triangles, geometries: renderer.info.memory.geometries, textures: renderer.info.memory.textures }; },
  projectCloud() { _v.copy(cloudGroup.position).add(new THREE.Vector3(0, 2.9, 0)).project(camera); return { x: _v.x, y: _v.y, z: _v.z }; },
  inspect() { return { stage: state.stage, selectedFloor: state.selectedFloor, explode: state.explode, playing: state.playing, floors: floorRoots.length, canvas: [renderer.domElement.width, renderer.domElement.height] }; }
};

initThree();
bindPointer();
updateRangeDisplay();
updateUI();
requestAnimationFrame(animate);
loadBuilding();
