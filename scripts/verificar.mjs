#!/usr/bin/env node
// Verificación de integridad del sitio público. Sin dependencias externas.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const fails = [];
const checks = [];
const check = (ok, msg) => { (ok ? checks : fails).push((ok ? 'OK   ' : 'FAIL ') + msg); };
const exists = rel => fs.existsSync(path.join(ROOT, rel));
const read = rel => fs.readFileSync(path.join(ROOT, rel));
const text = rel => read(rel).toString('utf8');

const required = [
  'index.html', 'styles.css', 'app.js', 'serve.mjs', 'README.md', '.nojekyll',
  'vendor/three.module.js', 'vendor/LICENSE-three.txt',
  'vendor/jsm/loaders/GLTFLoader.js', 'vendor/jsm/controls/OrbitControls.js',
  'vendor/jsm/postprocessing/EffectComposer.js', 'vendor/jsm/postprocessing/UnrealBloomPass.js',
  'vendor/jsm/postprocessing/OutputPass.js',
  'assets/modelo/edificio.glb', 'assets/modelo/edificio.json',
  'assets/modelo/edificio_fuente.blend', 'source/build_edificio.py',
  'scripts/verificar.mjs'
];
for (const f of required) check(exists(f), `archivo requerido: ${f}`);

// Metadatos de la maqueta y estructura de sus seis niveles.
let meta = null;
try { meta = JSON.parse(text('assets/modelo/edificio.json')); } catch { /* se reporta abajo */ }
check(!!meta, 'assets/modelo/edificio.json es JSON válido');
check(meta?.niveles?.length === 6, 'seis niveles declarados en edificio.json');
check(meta?.geometria?.objetos_malla > 0 && meta?.geometria?.poligonos_aproximados > 0, 'métricas de geometría presentes');

// Cabecera GLB + nombres de nodos esperados por el visor.
let glb = null, jsonChunk = null;
try { glb = read('assets/modelo/edificio.glb'); } catch { /* se reporta abajo */ }
if (glb) {
  const magic = glb.subarray(0, 4).toString('ascii');
  const version = glb.readUInt32LE(4), length = glb.readUInt32LE(8);
  check(magic === 'glTF', 'GLB con cabecera mágica glTF');
  check(version === 2, 'GLB versión 2');
  check(length === glb.length, 'longitud declarada GLB coincide con el archivo');
  const chunkLen = glb.readUInt32LE(12), chunkType = glb.subarray(16, 20).toString('ascii');
  try { if (chunkType === 'JSON') jsonChunk = JSON.parse(glb.subarray(20, 20 + chunkLen).toString('utf8')); } catch { /* se reporta abajo */ }
  check(!!jsonChunk, 'chunk JSON del GLB legible');
  if (jsonChunk) {
    const names = (jsonChunk.nodes || []).map(n => n.name || '');
    for (let i = 1; i <= 6; i++) check(names.includes(`NIVEL_0${i}`), `nodo NIVEL_0${i} en GLB`);
    check(names.includes('N1_FORTIGATE_100F') && names.includes('N1_ANCLA_FORTIGATE'), 'anclas interactivas del FortiGate presentes en GLB');
  }
}

// Recursos remotos y rutas locales: solo se permite el namespace SVG en index.html.
const html = text('index.html'), css = text('styles.css'), app = text('app.js'), readme = text('README.md'), srv = text('serve.mjs');
check(!/<script[^>]+src=["']https?:/i.test(html), 'sin scripts externos en index.html');
check(!/@import\s+url|url\(\s*["']?https?:/i.test(css), 'sin recursos CSS remotos');
check(!/fetch\(\s*["']https?:|import\s*[^;]*from\s*["']https?:/i.test(app), 'app.js sin importaciones o fetch remotos');
check(!/[A-Za-z]:\\Users\\/i.test([html, css, app, readme, srv].join('\n')), 'sin rutas locales de usuario en los archivos públicos');
check(!/(github_pat_[A-Za-z0-9_]+|ghp_[A-Za-z0-9]{20,})/.test([html, css, app, readme, srv].join('\n')), 'sin tokens de acceso en los archivos públicos');
check(html.includes('importmap') && html.includes('./vendor/three.module.js'), 'importmap local de Three.js presente');
check(app.includes('./assets/modelo/edificio.glb'), 'ruta local del GLB usada por el visor');
check(readme.includes('https://mrcastillof.github.io/edificio-vivo-3d/'), 'URL pública documentada en README');
check(readme.includes('Settings → Pages') && readme.includes('rama `main`'), 'publicación desde main documentada');
check(exists('assets/capturas/01-hero.png') && read('assets/capturas/01-hero.png').length > 50000, 'captura principal disponible');

for (const line of checks) console.log(line);
for (const line of fails) console.log(line);
const hash = glb ? crypto.createHash('sha256').update(glb).digest('hex').slice(0, 16) : '—';
console.log(`\nGLB ${glb ? (glb.length / 1024 / 1024).toFixed(2) + ' MB' : 'ausente'} · sha256 ${hash}`);
console.log(`RESULTADO: ${checks.length} verificaciones OK, ${fails.length} fallos.`);
if (fails.length) process.exit(1);
