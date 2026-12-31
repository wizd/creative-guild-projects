import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const DIST = path.join(ROOT, 'dist');

fs.rmSync(DIST, { recursive: true, force: true });
fs.mkdirSync(DIST, { recursive: true });

const tsc = spawnSync('tsc', ['-p', path.join(ROOT, 'tsconfig.json')], {
  cwd: ROOT,
  encoding: 'utf8',
});
if (tsc.status !== 0) {
  console.error(tsc.stdout || tsc.stderr);
  process.exit(tsc.status ?? 1);
}

for (const asset of ['index.html', 'styles.css']) {
  const src = path.join(ROOT, asset);
  if (fs.existsSync(src)) {
    fs.copyFileSync(src, path.join(DIST, asset));
  }
}

console.log('Built mesh-config static bundle to', DIST);
