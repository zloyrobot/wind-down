// node tools/build-site.mjs [dir=site] — the page for the website: everything in one folder, no node_modules.
// Code and three.js — one file app.js (esbuild), the Draco decoder — draco/, models and textures —
// web/assets/ as is (→ assets/), the tab icons (web/favicon.*, apple-touch-icon.png) — at the root. Search engines may index it (the canonical address and the link preview — in index.html).
import { build } from 'esbuild';
import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..'), WEB = path.join(ROOT, 'web');
const OUT = path.resolve(process.argv[2] ?? path.join(ROOT, 'site'));
const DRACO = '../node_modules/three/examples/jsm/libs/draco/';     // as the page has it: from web/ to the repo's node_modules

function swap(text, from, to, what) {                       // replace exactly one occurrence, otherwise throw
  const n = text.split(from).length - 1;
  if (n !== 1) throw new Error(`${what}: “${from}” occurs ${n} times, expected 1`);
  return text.replace(from, () => to);
}

await fs.rm(OUT, { recursive: true, force: true });
await fs.mkdir(path.join(OUT, 'draco'), { recursive: true });

const r = await build({ entryPoints: [path.join(WEB, 'src/main.js')], bundle: true, format: 'esm', minify: true, target: 'es2022', write: false });
await fs.writeFile(path.join(OUT, 'app.js'), swap(r.outputFiles[0].text, DRACO, './draco/', 'app.js'));

for (const f of ['draco_wasm_wrapper.js', 'draco_decoder.wasm', 'draco_decoder.js'])
  await fs.copyFile(path.join(WEB, DRACO, f), path.join(OUT, 'draco', f));
for (const f of ['favicon.ico', 'favicon.svg', 'apple-touch-icon.png']) await fs.copyFile(path.join(WEB, f), path.join(OUT, f));      // tab icons: at the root, browsers ask /favicon.ico
await fs.cp(path.join(WEB, 'assets'), path.join(OUT, 'assets'), { recursive: true, filter: (f) => !path.basename(f).startsWith('.') });

let html = await fs.readFile(path.join(WEB, 'index.html'), 'utf8');
html = html.replace(/<script type="importmap">[\s\S]*?<\/script>\s*/, '');
html = swap(html, 'src="./src/main.js"', 'src="./app.js"', 'index.html');
if (html.split(DRACO).length !== 3) throw new Error('index.html: expected 2 preloads of the Draco decoder');
html = html.replaceAll(DRACO, './draco/');
if (html.includes('node_modules')) throw new Error('index.html: references to node_modules remain');
await fs.writeFile(path.join(OUT, 'index.html'), html);

let n = 0, size = 0;
for (const f of await fs.readdir(OUT, { recursive: true, withFileTypes: true }))
  if (f.isFile()) { n++; size += (await fs.stat(path.join(f.parentPath, f.name))).size; }
console.log(`${path.relative(process.cwd(), OUT) || '.'}/: ${n} files, ${(size / 1048576).toFixed(1)} MB`);
